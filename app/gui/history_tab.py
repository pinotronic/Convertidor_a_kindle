"""History tab for viewing conversion and repair history"""

import os
import subprocess
from pathlib import Path
from datetime import datetime, timedelta
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QGroupBox,
    QComboBox,
    QLineEdit,
    QLabel,
    QHeaderView,
    QMessageBox,
    QFileDialog,
    QAbstractItemView,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor

from ..infra.history import HistoryManager, JobType, JobStatus
from ..infra.config import ConfigManager
from ..infra.logging_utils import LogManager


class HistoryTab(QWidget):
    """Tab for viewing and managing history"""

    def __init__(self, config_manager: ConfigManager, log_manager: LogManager):
        super().__init__()
        self.config_manager = config_manager
        self.log_manager = log_manager
        self.logger = log_manager.get_logger()
        self.history_manager = HistoryManager()

        self.init_ui()
        self.load_history()

    def init_ui(self):
        """Initialize UI"""
        layout = QVBoxLayout(self)

        # Filters section
        filters_group = QGroupBox("Filtros")
        filters_layout = QHBoxLayout()

        # Search
        filters_layout.addWidget(QLabel("Buscar:"))
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Buscar por nombre de archivo...")
        self.search_edit.textChanged.connect(self.apply_filters)
        filters_layout.addWidget(self.search_edit)

        # Type filter
        filters_layout.addWidget(QLabel("Tipo:"))
        self.type_filter = QComboBox()
        self.type_filter.addItems(["Todos", "Conversión", "Reparación"])
        self.type_filter.currentIndexChanged.connect(self.apply_filters)
        filters_layout.addWidget(self.type_filter)

        # Status filter
        filters_layout.addWidget(QLabel("Estado:"))
        self.status_filter = QComboBox()
        self.status_filter.addItems(["Todos", "Exitoso", "Fallido"])
        self.status_filter.currentIndexChanged.connect(self.apply_filters)
        filters_layout.addWidget(self.status_filter)

        # Date filter
        filters_layout.addWidget(QLabel("Período:"))
        self.date_filter = QComboBox()
        self.date_filter.addItems([
            "Todos",
            "Hoy",
            "Última semana",
            "Último mes",
            "Último año"
        ])
        self.date_filter.currentIndexChanged.connect(self.apply_filters)
        filters_layout.addWidget(self.date_filter)

        # Refresh button
        self.refresh_button = QPushButton("🔄 Actualizar")
        self.refresh_button.clicked.connect(self.load_history)
        filters_layout.addWidget(self.refresh_button)

        filters_group.setLayout(filters_layout)
        layout.addWidget(filters_group)

        # Statistics section
        stats_group = QGroupBox("Estadísticas")
        stats_layout = QHBoxLayout()
        self.stats_label = QLabel()
        stats_layout.addWidget(self.stats_label)
        stats_group.setLayout(stats_layout)
        layout.addWidget(stats_group)

        # History table
        table_group = QGroupBox("Historial")
        table_layout = QVBoxLayout()

        self.history_table = QTableWidget()
        self.history_table.setColumnCount(7)
        self.history_table.setHorizontalHeaderLabels([
            "Fecha/Hora",
            "Tipo",
            "Estado",
            "Archivo Entrada",
            "Archivo Salida",
            "Formato",
            "Duración"
        ])

        # Configure table
        self.history_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.history_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.history_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.history_table.horizontalHeader().setStretchLastSection(False)
        self.history_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.history_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.history_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.history_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.history_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        self.history_table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        self.history_table.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeMode.ResizeToContents)

        table_layout.addWidget(self.history_table)
        table_group.setLayout(table_layout)
        layout.addWidget(table_group)

        # Action buttons
        actions_layout = QHBoxLayout()

        self.open_input_button = QPushButton("Abrir Archivo de Entrada")
        self.open_input_button.clicked.connect(self.open_input_file)
        self.open_input_button.setEnabled(False)
        actions_layout.addWidget(self.open_input_button)

        self.open_output_button = QPushButton("Abrir Archivo de Salida")
        self.open_output_button.clicked.connect(self.open_output_file)
        self.open_output_button.setEnabled(False)
        actions_layout.addWidget(self.open_output_button)

        self.open_folder_button = QPushButton("Abrir Carpeta")
        self.open_folder_button.clicked.connect(self.open_output_folder)
        self.open_folder_button.setEnabled(False)
        actions_layout.addWidget(self.open_folder_button)

        actions_layout.addStretch()

        self.clear_button = QPushButton("Limpiar Historial")
        self.clear_button.clicked.connect(self.clear_history)
        actions_layout.addWidget(self.clear_button)

        layout.addLayout(actions_layout)

        # Connect selection change
        self.history_table.itemSelectionChanged.connect(self.on_selection_changed)

    def load_history(self):
        """Load history entries"""
        self.history_manager.load()
        self.apply_filters()
        self.update_statistics()

    def apply_filters(self):
        """Apply filters to history"""
        # Get all entries
        entries = self.history_manager.get_all()

        # Apply search filter
        search_text = self.search_edit.text().lower()
        if search_text:
            entries = [e for e in entries if search_text in e.input_file.lower() or
                      (e.output_file and search_text in e.output_file.lower())]

        # Apply type filter
        type_index = self.type_filter.currentIndex()
        if type_index == 1:  # Conversión
            entries = [e for e in entries if e.job_type == JobType.CONVERSION.value]
        elif type_index == 2:  # Reparación
            entries = [e for e in entries if e.job_type == JobType.REPAIR.value]

        # Apply status filter
        status_index = self.status_filter.currentIndex()
        if status_index == 1:  # Exitoso
            entries = [e for e in entries if e.status == JobStatus.SUCCESS.value]
        elif status_index == 2:  # Fallido
            entries = [e for e in entries if e.status == JobStatus.FAILED.value]

        # Apply date filter
        date_index = self.date_filter.currentIndex()
        if date_index > 0:
            now = datetime.now()
            if date_index == 1:  # Hoy
                start_date = now.replace(hour=0, minute=0, second=0, microsecond=0)
            elif date_index == 2:  # Última semana
                start_date = now - timedelta(days=7)
            elif date_index == 3:  # Último mes
                start_date = now - timedelta(days=30)
            elif date_index == 4:  # Último año
                start_date = now - timedelta(days=365)
            else:
                start_date = None

            if start_date:
                entries = [e for e in entries
                          if datetime.fromisoformat(e.timestamp) >= start_date]

        # Update table
        self.update_table(entries)

    def update_table(self, entries):
        """Update history table with entries"""
        self.history_table.setRowCount(len(entries))

        for row, entry in enumerate(entries):
            # Date/Time
            try:
                dt = datetime.fromisoformat(entry.timestamp)
                date_str = dt.strftime("%Y-%m-%d %H:%M:%S")
            except Exception:
                date_str = entry.timestamp

            self.history_table.setItem(row, 0, QTableWidgetItem(date_str))

            # Type
            type_str = "Conversión" if entry.job_type == JobType.CONVERSION.value else "Reparación"
            self.history_table.setItem(row, 1, QTableWidgetItem(type_str))

            # Status
            status_item = QTableWidgetItem()
            if entry.status == JobStatus.SUCCESS.value:
                status_item.setText("✓ Exitoso")
                status_item.setBackground(QColor(200, 255, 200))
            else:
                status_item.setText("✗ Fallido")
                status_item.setBackground(QColor(255, 200, 200))
            self.history_table.setItem(row, 2, status_item)

            # Input file
            input_name = Path(entry.input_file).name
            self.history_table.setItem(row, 3, QTableWidgetItem(input_name))

            # Output file
            output_name = Path(entry.output_file).name if entry.output_file else "-"
            self.history_table.setItem(row, 4, QTableWidgetItem(output_name))

            # Format
            if entry.format_from and entry.format_to:
                format_str = f"{entry.format_from.upper()} → {entry.format_to.upper()}"
            else:
                format_str = "-"
            self.history_table.setItem(row, 5, QTableWidgetItem(format_str))

            # Duration
            if entry.duration_seconds:
                duration_str = f"{entry.duration_seconds:.1f}s"
            else:
                duration_str = "-"
            self.history_table.setItem(row, 6, QTableWidgetItem(duration_str))

            # Store entry data in first item
            self.history_table.item(row, 0).setData(Qt.ItemDataRole.UserRole, entry)

    def update_statistics(self):
        """Update statistics display"""
        stats = self.history_manager.get_statistics()

        stats_text = (
            f"Total: {stats['total']} | "
            f"Conversiones: {stats['conversions']} | "
            f"Reparaciones: {stats['repairs']} | "
            f"Exitosos: {stats['successes']} | "
            f"Fallidos: {stats['failures']} | "
            f"Tasa de éxito: {stats['success_rate']:.1f}%"
        )

        self.stats_label.setText(stats_text)

    def on_selection_changed(self):
        """Handle selection change in table"""
        has_selection = len(self.history_table.selectedItems()) > 0
        self.open_input_button.setEnabled(has_selection)
        self.open_output_button.setEnabled(has_selection)
        self.open_folder_button.setEnabled(has_selection)

    def get_selected_entry(self):
        """Get currently selected entry"""
        selected_rows = self.history_table.selectionModel().selectedRows()
        if not selected_rows:
            return None

        row = selected_rows[0].row()
        item = self.history_table.item(row, 0)
        return item.data(Qt.ItemDataRole.UserRole)

    def open_input_file(self):
        """Open input file location"""
        entry = self.get_selected_entry()
        if not entry:
            return

        file_path = Path(entry.input_file)
        if file_path.exists():
            self._open_file_location(file_path)
        else:
            QMessageBox.warning(
                self,
                "Archivo no encontrado",
                f"El archivo no existe:\n{file_path}"
            )

    def open_output_file(self):
        """Open output file location"""
        entry = self.get_selected_entry()
        if not entry or not entry.output_file:
            return

        file_path = Path(entry.output_file)
        if file_path.exists():
            self._open_file_location(file_path)
        else:
            QMessageBox.warning(
                self,
                "Archivo no encontrado",
                f"El archivo no existe:\n{file_path}"
            )

    def open_output_folder(self):
        """Open output folder"""
        entry = self.get_selected_entry()
        if not entry:
            return

        # Try output file first
        if entry.output_file:
            folder_path = Path(entry.output_file).parent
        else:
            folder_path = Path(entry.input_file).parent

        if folder_path.exists():
            self._open_folder(folder_path)
        else:
            QMessageBox.warning(
                self,
                "Carpeta no encontrada",
                f"La carpeta no existe:\n{folder_path}"
            )

    def _open_file_location(self, file_path: Path):
        """Open file location in system file explorer"""
        try:
            if os.name == 'nt':  # Windows
                subprocess.run(['explorer', '/select,', str(file_path)])
            elif os.name == 'posix':  # Linux/Mac
                subprocess.run(['xdg-open', str(file_path.parent)])
            else:
                self._open_folder(file_path.parent)
        except Exception as e:
            QMessageBox.warning(self, "Error", f"No se pudo abrir la ubicación:\n{str(e)}")

    def _open_folder(self, folder_path: Path):
        """Open folder in system file explorer"""
        try:
            if os.name == 'nt':  # Windows
                os.startfile(str(folder_path))
            elif os.name == 'posix':  # Linux/Mac
                subprocess.run(['xdg-open', str(folder_path)])
        except Exception as e:
            QMessageBox.warning(self, "Error", f"No se pudo abrir la carpeta:\n{str(e)}")

    def clear_history(self):
        """Clear all history"""
        reply = QMessageBox.question(
            self,
            "Limpiar Historial",
            "¿Estás seguro de que quieres eliminar todo el historial?\n\n"
            "Esta acción no se puede deshacer.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            self.history_manager.clear_all()
            self.load_history()
            QMessageBox.information(
                self,
                "Historial Limpiado",
                "Se ha eliminado todo el historial."
            )
            self.logger.info("History cleared")
