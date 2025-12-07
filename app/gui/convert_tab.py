"""Conversion tab for the GUI"""

from pathlib import Path
from typing import List
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QListWidget,
    QListWidgetItem,
    QFileDialog,
    QComboBox,
    QLabel,
    QProgressBar,
    QTextEdit,
    QGroupBox,
    QMessageBox,
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal

from ..core.input_adapters.txt_input_adapter import TxtInputAdapter
from ..core.input_adapters.fb2_input_adapter import FB2InputAdapter
from ..core.input_adapters.docx_input_adapter import DocxInputAdapter
from ..core.input_adapters.epub_input_adapter import EpubInputAdapter
from ..core.epub_builder.epub_builder import EpubBuilder
from ..infra.filesystem import FileSystem
from ..infra.external_tools import ExternalToolsManager
from ..infra.config import ConfigManager
from ..infra.logging_utils import LogManager
from ..infra.history import HistoryManager, JobType, JobStatus
import time


class ConversionWorker(QThread):
    """Worker thread for file conversion"""

    progress = pyqtSignal(int, str)  # progress percentage, message
    finished = pyqtSignal(bool, str, Path, Path, str, str, float)  # success, message, input_path, output_path, format_from, format_to, duration

    def __init__(self, input_file: Path, output_format: str, output_dir: Path):
        super().__init__()
        self.input_file = input_file
        self.output_format = output_format
        self.output_dir = output_dir

    def run(self):
        """Run conversion"""
        start_time = time.time()
        output_path = None
        format_from = FileSystem.get_file_extension(self.input_file)
        format_to = "epub"

        try:
            self.progress.emit(10, f"Leyendo archivo: {self.input_file.name}")

            # Detect input format
            ext = FileSystem.get_file_extension(self.input_file)

            if ext == "txt":
                adapter = TxtInputAdapter()
                book, metadata = adapter.read(self.input_file)
            elif ext == "fb2":
                adapter = FB2InputAdapter()
                book, metadata = adapter.read(self.input_file)
            elif ext == "docx":
                adapter = DocxInputAdapter()
                book, metadata = adapter.read(self.input_file)
            elif ext == "epub":
                adapter = EpubInputAdapter()
                book, metadata = adapter.read(self.input_file)
            else:
                self.finished.emit(False, f"Formato no soportado: {ext}")
                return

            self.progress.emit(50, "Construyendo EPUB...")

            # Build EPUB
            epub_builder = EpubBuilder(kindle_optimized=True)
            output_filename = f"{self.input_file.stem}.epub"
            epub_path = FileSystem.safe_write_path(self.output_dir, output_filename)

            epub_builder.build(book, metadata, epub_path)

            self.progress.emit(80, "EPUB creado")
            output_path = epub_path

            # Convert to AZW3 if requested
            if self.output_format == "AZW3":
                self.progress.emit(85, "Convirtiendo a AZW3...")
                format_to = "azw3"

                tools = ExternalToolsManager()
                azw3_path = epub_path.with_suffix(".azw3")

                success, message = tools.convert_to_azw3(epub_path, azw3_path)

                if success:
                    output_path = azw3_path
                    self.progress.emit(100, f"Conversión completa: {azw3_path.name}")
                    duration = time.time() - start_time
                    self.finished.emit(True, f"Archivo creado: {azw3_path}", self.input_file, output_path, format_from, format_to, duration)
                else:
                    self.progress.emit(100, "EPUB creado (AZW3 falló)")
                    duration = time.time() - start_time
                    self.finished.emit(True, f"EPUB creado: {epub_path}\nAZW3 error: {message}", self.input_file, epub_path, format_from, "epub", duration)
            else:
                self.progress.emit(100, "Conversión completa")
                duration = time.time() - start_time
                self.finished.emit(True, f"Archivo creado: {epub_path}", self.input_file, output_path, format_from, format_to, duration)

        except Exception as e:
            duration = time.time() - start_time
            self.finished.emit(False, f"Error: {str(e)}", self.input_file, None, format_from, format_to, duration)


class ConvertTab(QWidget):
    """Tab for file conversion"""

    def __init__(self, config_manager: ConfigManager, log_manager: LogManager):
        super().__init__()
        self.config_manager = config_manager
        self.log_manager = log_manager
        self.logger = log_manager.get_logger()
        self.history_manager = HistoryManager()

        self.init_ui()

    def init_ui(self):
        """Initialize UI"""
        layout = QVBoxLayout(self)

        # File list section
        file_group = QGroupBox("Archivos a convertir")
        file_layout = QVBoxLayout()

        self.file_list = QListWidget()
        self.file_list.setAcceptDrops(True)
        file_layout.addWidget(self.file_list)

        # Buttons for file management
        button_layout = QHBoxLayout()
        self.add_button = QPushButton("Añadir archivos")
        self.add_button.clicked.connect(self.add_files)
        self.remove_button = QPushButton("Quitar seleccionados")
        self.remove_button.clicked.connect(self.remove_selected)
        self.clear_button = QPushButton("Limpiar lista")
        self.clear_button.clicked.connect(self.clear_list)

        button_layout.addWidget(self.add_button)
        button_layout.addWidget(self.remove_button)
        button_layout.addWidget(self.clear_button)
        button_layout.addStretch()

        file_layout.addLayout(button_layout)
        file_group.setLayout(file_layout)
        layout.addWidget(file_group)

        # Output format section
        format_group = QGroupBox("Formato de salida")
        format_layout = QHBoxLayout()

        format_layout.addWidget(QLabel("Formato:"))
        self.format_combo = QComboBox()
        self.format_combo.addItems(["EPUB optimizado para Kindle", "AZW3"])
        format_layout.addWidget(self.format_combo)
        format_layout.addStretch()

        format_group.setLayout(format_layout)
        layout.addWidget(format_group)

        # Progress section
        progress_group = QGroupBox("Progreso")
        progress_layout = QVBoxLayout()

        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        progress_layout.addWidget(self.progress_bar)

        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumHeight(100)
        progress_layout.addWidget(self.log_text)

        progress_group.setLayout(progress_layout)
        layout.addWidget(progress_group)

        # Convert button
        convert_layout = QHBoxLayout()
        self.convert_button = QPushButton("Convertir")
        self.convert_button.clicked.connect(self.start_conversion)
        self.convert_button.setMinimumHeight(40)
        convert_layout.addStretch()
        convert_layout.addWidget(self.convert_button)
        convert_layout.addStretch()

        layout.addLayout(convert_layout)

    def add_files(self):
        """Add files to conversion list"""
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Seleccionar archivos",
            "",
            "Archivos soportados (*.txt *.docx *.fb2 *.epub);;Todos los archivos (*.*)",
        )

        for file_path in files:
            # Check if file is already in list
            items = [self.file_list.item(i).text() for i in range(self.file_list.count())]
            if file_path not in items:
                self.file_list.addItem(file_path)
                self.log_text.append(f"Añadido: {Path(file_path).name}")

    def remove_selected(self):
        """Remove selected files from list"""
        for item in self.file_list.selectedItems():
            self.file_list.takeItem(self.file_list.row(item))

    def clear_list(self):
        """Clear file list"""
        self.file_list.clear()
        self.log_text.clear()

    def start_conversion(self):
        """Start conversion process"""
        if self.file_list.count() == 0:
            QMessageBox.warning(self, "Sin archivos", "Por favor, añade archivos para convertir.")
            return

        # Get output format
        output_format = "AZW3" if self.format_combo.currentIndex() == 1 else "EPUB"

        # Get output directory
        output_dir = self.config_manager.config.get_output_dir()
        output_dir.mkdir(parents=True, exist_ok=True)

        # Get first file for now (batch processing to be implemented)
        input_file = Path(self.file_list.item(0).text())

        self.log_text.append(f"\n=== Iniciando conversión ===")
        self.log_text.append(f"Archivo: {input_file.name}")
        self.log_text.append(f"Formato: {output_format}")

        # Disable UI during conversion
        self.convert_button.setEnabled(False)
        self.add_button.setEnabled(False)

        # Start worker thread
        self.worker = ConversionWorker(input_file, output_format, output_dir)
        self.worker.progress.connect(self.on_progress)
        self.worker.finished.connect(self.on_finished)
        self.worker.start()

    def on_progress(self, percentage: int, message: str):
        """Handle progress updates"""
        self.progress_bar.setValue(percentage)
        self.log_text.append(message)

    def on_finished(self, success: bool, message: str, input_path: Path, output_path: Path, format_from: str, format_to: str, duration: float):
        """Handle conversion completion"""
        self.log_text.append(message)

        # Add to history
        entry = HistoryManager.create_entry(
            job_type=JobType.CONVERSION,
            input_file=input_path,
            output_file=output_path,
            format_from=format_from,
            format_to=format_to,
            status=JobStatus.SUCCESS if success else JobStatus.FAILED,
            error_message=None if success else message,
            duration_seconds=duration,
        )
        self.history_manager.add_entry(entry)

        if success:
            self.log_text.append("✓ Conversión completada")
            QMessageBox.information(self, "Éxito", message)
        else:
            self.log_text.append("✗ Conversión fallida")
            QMessageBox.critical(self, "Error", message)

        # Re-enable UI
        self.convert_button.setEnabled(True)
        self.add_button.setEnabled(True)
        self.progress_bar.setValue(0)
