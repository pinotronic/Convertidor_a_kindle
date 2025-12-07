"""Repair tab for EPUB repair functionality"""

from pathlib import Path
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QFileDialog,
    QLabel,
    QGroupBox,
    QCheckBox,
    QTextEdit,
    QLineEdit,
    QProgressBar,
    QMessageBox,
    QFormLayout,
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal

from ..core.repair.epub_loader import EpubLoader
from ..core.repair.epub_repairer import EpubRepairer, RepairOptions
from ..infra.filesystem import FileSystem
from ..infra.config import ConfigManager
from ..infra.logging_utils import LogManager
from ..infra.history import HistoryManager, JobType, JobStatus
import time


class AnalysisWorker(QThread):
    """Worker thread for EPUB analysis"""

    finished = pyqtSignal(bool, dict, str)  # success, summary, error_message

    def __init__(self, epub_path: Path):
        super().__init__()
        self.epub_path = epub_path

    def run(self):
        """Run analysis"""
        try:
            loader = EpubLoader(self.epub_path)
            structure = loader.load()
            summary = loader.get_summary()
            self.finished.emit(True, summary, "")
        except Exception as e:
            self.finished.emit(False, {}, str(e))


class RepairWorker(QThread):
    """Worker thread for EPUB repair"""

    progress = pyqtSignal(str)  # progress message
    finished = pyqtSignal(bool, dict, str, Path, Path, float)  # success, results, error_message, input_path, output_path, duration

    def __init__(
        self,
        epub_path: Path,
        output_path: Path,
        options: RepairOptions,
        custom_metadata: dict = None,
    ):
        super().__init__()
        self.epub_path = epub_path
        self.output_path = output_path
        self.options = options
        self.custom_metadata = custom_metadata

    def run(self):
        """Run repair"""
        start_time = time.time()
        try:
            self.progress.emit("Analizando EPUB...")

            repairer = EpubRepairer(self.epub_path)
            repairer.analyze()

            self.progress.emit("Aplicando reparaciones...")

            results = repairer.repair(
                self.output_path,
                self.options,
                self.custom_metadata,
            )

            duration = time.time() - start_time

            if results["success"]:
                self.finished.emit(True, results, "", self.epub_path, self.output_path, duration)
            else:
                error_msg = "; ".join(results.get("errors", ["Unknown error"]))
                self.finished.emit(False, results, error_msg, self.epub_path, self.output_path, duration)

        except Exception as e:
            duration = time.time() - start_time
            self.finished.emit(False, {}, str(e), self.epub_path, None, duration)


class RepairTab(QWidget):
    """Tab for EPUB repair"""

    def __init__(self, config_manager: ConfigManager, log_manager: LogManager):
        super().__init__()
        self.config_manager = config_manager
        self.log_manager = log_manager
        self.logger = log_manager.get_logger()
        self.history_manager = HistoryManager()

        self.current_epub_path = None
        self.epub_summary = None

        self.init_ui()

    def init_ui(self):
        """Initialize UI"""
        layout = QVBoxLayout(self)

        # File selection section
        file_group = QGroupBox("Archivo EPUB")
        file_layout = QHBoxLayout()

        self.file_label = QLabel("Ningún archivo seleccionado")
        file_layout.addWidget(self.file_label)

        self.select_button = QPushButton("Seleccionar EPUB")
        self.select_button.clicked.connect(self.select_epub)
        file_layout.addWidget(self.select_button)

        self.analyze_button = QPushButton("Analizar")
        self.analyze_button.clicked.connect(self.analyze_epub)
        self.analyze_button.setEnabled(False)
        file_layout.addWidget(self.analyze_button)

        file_group.setLayout(file_layout)
        layout.addWidget(file_group)

        # Analysis results section
        analysis_group = QGroupBox("Análisis del EPUB")
        analysis_layout = QVBoxLayout()

        self.analysis_text = QTextEdit()
        self.analysis_text.setReadOnly(True)
        self.analysis_text.setMaximumHeight(150)
        analysis_layout.addWidget(self.analysis_text)

        analysis_group.setLayout(analysis_layout)
        layout.addWidget(analysis_group)

        # Metadata editing section
        metadata_group = QGroupBox("Editar Metadatos (opcional)")
        metadata_layout = QFormLayout()

        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText("Dejar vacío para mantener original")
        metadata_layout.addRow("Título:", self.title_edit)

        self.author_edit = QLineEdit()
        self.author_edit.setPlaceholderText("Separar autores con coma")
        metadata_layout.addRow("Autor(es):", self.author_edit)

        self.language_edit = QLineEdit()
        self.language_edit.setPlaceholderText("ej. es, en, fr")
        metadata_layout.addRow("Idioma:", self.language_edit)

        metadata_group.setLayout(metadata_layout)
        layout.addWidget(metadata_group)

        # Repair options section
        options_group = QGroupBox("Opciones de Reparación")
        options_layout = QVBoxLayout()

        self.normalize_metadata_check = QCheckBox("Normalizar metadatos")
        self.normalize_metadata_check.setChecked(True)
        self.normalize_metadata_check.setToolTip(
            "Corregir metadatos faltantes o mal formateados"
        )
        options_layout.addWidget(self.normalize_metadata_check)

        self.clean_css_check = QCheckBox("Limpiar CSS")
        self.clean_css_check.setChecked(True)
        self.clean_css_check.setToolTip(
            "Eliminar estilos CSS problemáticos"
        )
        options_layout.addWidget(self.clean_css_check)

        self.remove_inline_check = QCheckBox("Eliminar estilos inline")
        self.remove_inline_check.setChecked(True)
        self.remove_inline_check.setToolTip(
            "Eliminar atributos style= de elementos HTML"
        )
        options_layout.addWidget(self.remove_inline_check)

        self.optimize_kindle_check = QCheckBox("Optimizar para Kindle")
        self.optimize_kindle_check.setChecked(True)
        self.optimize_kindle_check.setToolTip(
            "Aplicar estilos específicos para dispositivos Kindle"
        )
        options_layout.addWidget(self.optimize_kindle_check)

        self.rebuild_toc_check = QCheckBox("Reconstruir tabla de contenidos")
        self.rebuild_toc_check.setChecked(False)
        self.rebuild_toc_check.setToolTip(
            "Recrear la tabla de contenidos (experimental)"
        )
        options_layout.addWidget(self.rebuild_toc_check)

        options_group.setLayout(options_layout)
        layout.addWidget(options_group)

        # Progress section
        progress_group = QGroupBox("Progreso")
        progress_layout = QVBoxLayout()

        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(False)
        progress_layout.addWidget(self.progress_bar)

        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumHeight(100)
        progress_layout.addWidget(self.log_text)

        progress_group.setLayout(progress_layout)
        layout.addWidget(progress_group)

        # Repair button
        repair_layout = QHBoxLayout()
        self.repair_button = QPushButton("Reparar EPUB")
        self.repair_button.clicked.connect(self.start_repair)
        self.repair_button.setEnabled(False)
        self.repair_button.setMinimumHeight(40)
        repair_layout.addStretch()
        repair_layout.addWidget(self.repair_button)
        repair_layout.addStretch()

        layout.addLayout(repair_layout)

    def select_epub(self):
        """Select EPUB file to repair"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar archivo EPUB",
            "",
            "Archivos EPUB (*.epub);;Todos los archivos (*.*)",
        )

        if file_path:
            self.current_epub_path = Path(file_path)
            self.file_label.setText(self.current_epub_path.name)
            self.analyze_button.setEnabled(True)
            self.repair_button.setEnabled(False)
            self.analysis_text.clear()
            self.log_text.clear()
            self.log_text.append(f"Archivo seleccionado: {self.current_epub_path.name}")

    def analyze_epub(self):
        """Analyze selected EPUB"""
        if not self.current_epub_path:
            return

        self.log_text.append("\n=== Analizando EPUB ===")
        self.analyze_button.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)  # Indeterminate

        # Start analysis worker
        self.analysis_worker = AnalysisWorker(self.current_epub_path)
        self.analysis_worker.finished.connect(self.on_analysis_finished)
        self.analysis_worker.start()

    def on_analysis_finished(self, success: bool, summary: dict, error_msg: str):
        """Handle analysis completion"""
        self.progress_bar.setVisible(False)
        self.analyze_button.setEnabled(True)

        if success:
            self.epub_summary = summary
            self.display_analysis_results(summary)
            self.repair_button.setEnabled(True)
            self.log_text.append("✓ Análisis completado")
        else:
            self.analysis_text.setText(f"Error: {error_msg}")
            self.log_text.append(f"✗ Error en análisis: {error_msg}")
            QMessageBox.critical(self, "Error", f"Error al analizar EPUB:\n{error_msg}")

    def display_analysis_results(self, summary: dict):
        """Display analysis results"""
        text_parts = []

        text_parts.append(f"📖 Título: {summary.get('title', 'N/A')}")

        authors = summary.get('authors', [])
        if authors:
            text_parts.append(f"✍️  Autor(es): {', '.join(authors)}")
        else:
            text_parts.append("✍️  Autor(es): N/A")

        text_parts.append(f"🌐 Idioma: {summary.get('language', 'N/A')}")
        text_parts.append(f"📑 Capítulos: {summary.get('chapters_count', 0)}")
        text_parts.append(f"🖼️  Recursos: {summary.get('resources_count', 0)}")
        text_parts.append(f"📋 Tabla de contenidos: {'Sí' if summary.get('has_toc') else 'No'}")
        text_parts.append(f"🖼️  Portada: {'Sí' if summary.get('has_cover') else 'No detectada'}")

        text_parts.append(f"\n⚠️  Problemas detectados ({summary.get('issues_count', 0)}):")
        issues = summary.get('issues', [])
        for issue in issues[:10]:  # Show first 10 issues
            text_parts.append(f"  • {issue}")

        if len(issues) > 10:
            text_parts.append(f"  ... y {len(issues) - 10} más")

        self.analysis_text.setText("\n".join(text_parts))

    def start_repair(self):
        """Start EPUB repair"""
        if not self.current_epub_path:
            return

        # Get output path
        output_dir = self.config_manager.config.get_output_dir()
        output_dir.mkdir(parents=True, exist_ok=True)

        output_filename = f"{self.current_epub_path.stem}_repaired.epub"
        output_path = FileSystem.safe_write_path(output_dir, output_filename)

        # Prepare repair options
        options = RepairOptions(
            normalize_metadata=self.normalize_metadata_check.isChecked(),
            clean_css=self.clean_css_check.isChecked(),
            remove_inline_styles=self.remove_inline_check.isChecked(),
            optimize_for_kindle=self.optimize_kindle_check.isChecked(),
            rebuild_toc=self.rebuild_toc_check.isChecked(),
        )

        # Prepare custom metadata
        custom_metadata = {}
        if self.title_edit.text().strip():
            custom_metadata["title"] = self.title_edit.text().strip()
        if self.author_edit.text().strip():
            authors = [a.strip() for a in self.author_edit.text().split(",")]
            custom_metadata["authors"] = authors
        if self.language_edit.text().strip():
            custom_metadata["language"] = self.language_edit.text().strip()

        self.log_text.append("\n=== Iniciando reparación ===")
        self.log_text.append(f"Archivo de salida: {output_path.name}")

        # Disable UI
        self.repair_button.setEnabled(False)
        self.select_button.setEnabled(False)
        self.analyze_button.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)

        # Start repair worker
        self.repair_worker = RepairWorker(
            self.current_epub_path,
            output_path,
            options,
            custom_metadata if custom_metadata else None,
        )
        self.repair_worker.progress.connect(self.on_repair_progress)
        self.repair_worker.finished.connect(self.on_repair_finished)
        self.repair_worker.start()

    def on_repair_progress(self, message: str):
        """Handle repair progress updates"""
        self.log_text.append(message)

    def on_repair_finished(self, success: bool, results: dict, error_msg: str, input_path: Path, output_path: Path, duration: float):
        """Handle repair completion"""
        self.progress_bar.setVisible(False)
        self.repair_button.setEnabled(True)
        self.select_button.setEnabled(True)
        self.analyze_button.setEnabled(True)

        # Add to history
        entry = HistoryManager.create_entry(
            job_type=JobType.REPAIR,
            input_file=input_path,
            output_file=output_path,
            status=JobStatus.SUCCESS if success else JobStatus.FAILED,
            error_message=None if success else error_msg,
            duration_seconds=duration,
        )
        self.history_manager.add_entry(entry)

        if success:
            actions = results.get("actions_taken", [])
            self.log_text.append("\n✓ Reparación completada")
            self.log_text.append("\nAcciones realizadas:")
            for action in actions:
                self.log_text.append(f"  • {action}")

            output_path_str = results.get("output_path", "")
            QMessageBox.information(
                self,
                "Éxito",
                f"EPUB reparado exitosamente:\n{output_path_str}"
            )
        else:
            self.log_text.append(f"\n✗ Error: {error_msg}")
            QMessageBox.critical(
                self,
                "Error",
                f"Error al reparar EPUB:\n{error_msg}"
            )
