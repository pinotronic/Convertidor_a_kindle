"""Settings tab for application configuration"""

from pathlib import Path
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QLabel,
    QGroupBox,
    QLineEdit,
    QFileDialog,
    QComboBox,
    QSpinBox,
    QMessageBox,
    QFormLayout,
    QCheckBox,
)
from PyQt6.QtCore import Qt

from ..infra.config import ConfigManager
from ..infra.external_tools import ExternalToolsManager
from ..infra.logging_utils import LogManager


class SettingsTab(QWidget):
    """Tab for application settings"""

    def __init__(self, config_manager: ConfigManager, log_manager: LogManager):
        super().__init__()
        self.config_manager = config_manager
        self.log_manager = log_manager
        self.logger = log_manager.get_logger()

        self.init_ui()
        self.load_settings()

    def init_ui(self):
        """Initialize UI"""
        layout = QVBoxLayout(self)

        # Paths section
        paths_group = QGroupBox("Rutas y Directorios")
        paths_layout = QFormLayout()

        # Output directory
        output_layout = QHBoxLayout()
        self.output_dir_edit = QLineEdit()
        output_layout.addWidget(self.output_dir_edit)
        self.output_dir_button = QPushButton("Examinar...")
        self.output_dir_button.clicked.connect(self.browse_output_dir)
        output_layout.addWidget(self.output_dir_button)
        paths_layout.addRow("Carpeta de salida:", output_layout)

        # Calibre path
        calibre_layout = QHBoxLayout()
        self.calibre_path_edit = QLineEdit()
        self.calibre_path_edit.setPlaceholderText("Detección automática")
        calibre_layout.addWidget(self.calibre_path_edit)
        self.calibre_path_button = QPushButton("Examinar...")
        self.calibre_path_button.clicked.connect(self.browse_calibre_path)
        calibre_layout.addWidget(self.calibre_path_button)
        self.detect_calibre_button = QPushButton("Detectar")
        self.detect_calibre_button.clicked.connect(self.detect_calibre)
        calibre_layout.addWidget(self.detect_calibre_button)
        paths_layout.addRow("Calibre (ebook-convert):", calibre_layout)

        # EPUBCheck path
        epubcheck_layout = QHBoxLayout()
        self.epubcheck_path_edit = QLineEdit()
        self.epubcheck_path_edit.setPlaceholderText("Detección automática (opcional)")
        epubcheck_layout.addWidget(self.epubcheck_path_edit)
        self.epubcheck_path_button = QPushButton("Examinar...")
        self.epubcheck_path_button.clicked.connect(self.browse_epubcheck_path)
        epubcheck_layout.addWidget(self.epubcheck_path_button)
        self.detect_epubcheck_button = QPushButton("Detectar")
        self.detect_epubcheck_button.clicked.connect(self.detect_epubcheck)
        epubcheck_layout.addWidget(self.detect_epubcheck_button)
        paths_layout.addRow("EPUBCheck (validador):", epubcheck_layout)

        paths_group.setLayout(paths_layout)
        layout.addWidget(paths_group)

        # Conversion defaults section
        defaults_group = QGroupBox("Valores Predeterminados de Conversión")
        defaults_layout = QFormLayout()

        # Default language
        self.language_combo = QComboBox()
        self.language_combo.addItems([
            "es - Español",
            "en - English",
            "fr - Français",
            "de - Deutsch",
            "it - Italiano",
            "pt - Português",
        ])
        defaults_layout.addRow("Idioma predeterminado:", self.language_combo)

        # Default font size
        self.font_size_edit = QLineEdit()
        self.font_size_edit.setPlaceholderText("ej. 1em, 12pt, 100%")
        defaults_layout.addRow("Tamaño de fuente base:", self.font_size_edit)

        # Default margins
        self.margins_edit = QLineEdit()
        self.margins_edit.setPlaceholderText("ej. 1em, 10px")
        defaults_layout.addRow("Márgenes predeterminados:", self.margins_edit)

        defaults_group.setLayout(defaults_layout)
        layout.addWidget(defaults_group)

        # UI preferences section
        ui_group = QGroupBox("Preferencias de Interfaz")
        ui_layout = QFormLayout()

        # Window size
        window_size_layout = QHBoxLayout()
        self.window_width_spin = QSpinBox()
        self.window_width_spin.setRange(800, 2560)
        self.window_width_spin.setSingleStep(100)
        window_size_layout.addWidget(QLabel("Ancho:"))
        window_size_layout.addWidget(self.window_width_spin)
        window_size_layout.addWidget(QLabel("Alto:"))
        self.window_height_spin = QSpinBox()
        self.window_height_spin.setRange(600, 1440)
        self.window_height_spin.setSingleStep(100)
        window_size_layout.addWidget(self.window_height_spin)
        window_size_layout.addStretch()
        ui_layout.addRow("Tamaño de ventana:", window_size_layout)

        # Theme
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["light", "dark"])
        ui_layout.addRow("Tema:", self.theme_combo)

        ui_group.setLayout(ui_layout)
        layout.addWidget(ui_group)

        # Advanced options section
        advanced_group = QGroupBox("Opciones Avanzadas")
        advanced_layout = QVBoxLayout()

        self.validate_epub_check = QCheckBox(
            "Validar EPUB después de la creación (requiere EPUBCheck)"
        )
        advanced_layout.addWidget(self.validate_epub_check)

        self.keep_temp_files_check = QCheckBox(
            "Conservar archivos temporales (para depuración)"
        )
        advanced_layout.addWidget(self.keep_temp_files_check)

        self.auto_open_output_check = QCheckBox(
            "Abrir carpeta de salida automáticamente después de conversión"
        )
        advanced_layout.addWidget(self.auto_open_output_check)

        advanced_group.setLayout(advanced_layout)
        layout.addWidget(advanced_group)

        # Status section
        status_group = QGroupBox("Estado de Herramientas Externas")
        status_layout = QVBoxLayout()

        self.status_label = QLabel("Haz clic en 'Verificar Herramientas' para comprobar el estado")
        self.status_label.setWordWrap(True)
        status_layout.addWidget(self.status_label)

        self.verify_tools_button = QPushButton("Verificar Herramientas")
        self.verify_tools_button.clicked.connect(self.verify_external_tools)
        status_layout.addWidget(self.verify_tools_button)

        status_group.setLayout(status_layout)
        layout.addWidget(status_group)

        # Buttons
        buttons_layout = QHBoxLayout()

        self.reset_button = QPushButton("Restaurar Valores Predeterminados")
        self.reset_button.clicked.connect(self.reset_to_defaults)
        buttons_layout.addWidget(self.reset_button)

        buttons_layout.addStretch()

        self.save_button = QPushButton("Guardar Configuración")
        self.save_button.clicked.connect(self.save_settings)
        self.save_button.setMinimumHeight(40)
        buttons_layout.addWidget(self.save_button)

        layout.addLayout(buttons_layout)

        # Add stretch to push everything to the top
        layout.addStretch()

    def load_settings(self):
        """Load current settings into UI"""
        config = self.config_manager.config

        # Paths
        self.output_dir_edit.setText(config.default_output_dir)
        if config.calibre_path:
            self.calibre_path_edit.setText(config.calibre_path)
        if config.epubcheck_path:
            self.epubcheck_path_edit.setText(config.epubcheck_path)

        # Defaults
        lang_index = {
            "es": 0,
            "en": 1,
            "fr": 2,
            "de": 3,
            "it": 4,
            "pt": 5,
        }.get(config.default_language, 0)
        self.language_combo.setCurrentIndex(lang_index)

        self.font_size_edit.setText(config.default_font_size)
        self.margins_edit.setText(config.default_margins)

        # UI
        self.window_width_spin.setValue(config.window_width)
        self.window_height_spin.setValue(config.window_height)
        self.theme_combo.setCurrentText(config.theme)

        self.logger.info("Settings loaded")

    def save_settings(self):
        """Save settings from UI"""
        config = self.config_manager.config

        # Paths
        config.default_output_dir = self.output_dir_edit.text()
        config.calibre_path = self.calibre_path_edit.text() or None
        config.epubcheck_path = self.epubcheck_path_edit.text() or None

        # Defaults
        lang_codes = ["es", "en", "fr", "de", "it", "pt"]
        config.default_language = lang_codes[self.language_combo.currentIndex()]
        config.default_font_size = self.font_size_edit.text()
        config.default_margins = self.margins_edit.text()

        # UI
        config.window_width = self.window_width_spin.value()
        config.window_height = self.window_height_spin.value()
        config.theme = self.theme_combo.currentText()

        # Save to file
        self.config_manager.save()

        self.logger.info("Settings saved")
        QMessageBox.information(
            self,
            "Configuración Guardada",
            "La configuración se ha guardado correctamente.\n\n"
            "Algunos cambios pueden requerir reiniciar la aplicación."
        )

    def browse_output_dir(self):
        """Browse for output directory"""
        directory = QFileDialog.getExistingDirectory(
            self,
            "Seleccionar Carpeta de Salida",
            self.output_dir_edit.text() or str(Path.home()),
        )
        if directory:
            self.output_dir_edit.setText(directory)

    def browse_calibre_path(self):
        """Browse for Calibre executable"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar ebook-convert de Calibre",
            "",
            "Ejecutables (*.exe);;Todos los archivos (*.*)",
        )
        if file_path:
            self.calibre_path_edit.setText(file_path)

    def browse_epubcheck_path(self):
        """Browse for EPUBCheck"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar EPUBCheck",
            "",
            "Ejecutables (*.exe *.jar);;Todos los archivos (*.*)",
        )
        if file_path:
            self.epubcheck_path_edit.setText(file_path)

    def detect_calibre(self):
        """Auto-detect Calibre path"""
        tools_manager = ExternalToolsManager()
        calibre_path = tools_manager.find_calibre()

        if calibre_path:
            self.calibre_path_edit.setText(str(calibre_path))
            QMessageBox.information(
                self,
                "Calibre Detectado",
                f"Calibre encontrado en:\n{calibre_path}"
            )
        else:
            QMessageBox.warning(
                self,
                "Calibre No Encontrado",
                "No se pudo detectar automáticamente Calibre.\n\n"
                "Por favor, especifica la ruta manualmente o instala Calibre desde:\n"
                "https://calibre-ebook.com/download"
            )

    def detect_epubcheck(self):
        """Auto-detect EPUBCheck path"""
        tools_manager = ExternalToolsManager()
        epubcheck_path = tools_manager.find_epubcheck()

        if epubcheck_path:
            self.epubcheck_path_edit.setText(str(epubcheck_path))
            QMessageBox.information(
                self,
                "EPUBCheck Detectado",
                f"EPUBCheck encontrado en:\n{epubcheck_path}"
            )
        else:
            QMessageBox.information(
                self,
                "EPUBCheck No Encontrado",
                "No se pudo detectar automáticamente EPUBCheck.\n\n"
                "EPUBCheck es opcional y se usa para validar EPUBs.\n"
                "Puedes especificar la ruta manualmente si lo tienes instalado."
            )

    def verify_external_tools(self):
        """Verify status of external tools"""
        tools_manager = ExternalToolsManager(
            calibre_path=self.calibre_path_edit.text() or None,
            epubcheck_path=self.epubcheck_path_edit.text() or None,
        )

        status_parts = []

        # Check Calibre
        calibre_path = tools_manager.find_calibre()
        if calibre_path:
            status_parts.append(f"✅ Calibre: Encontrado\n   Ruta: {calibre_path}")
        else:
            status_parts.append("❌ Calibre: No encontrado\n   (Necesario para conversión a AZW3)")

        # Check EPUBCheck
        epubcheck_path = tools_manager.find_epubcheck()
        if epubcheck_path:
            status_parts.append(f"✅ EPUBCheck: Encontrado\n   Ruta: {epubcheck_path}")
        else:
            status_parts.append("ℹ️  EPUBCheck: No encontrado\n   (Opcional - para validación de EPUB)")

        status_text = "\n\n".join(status_parts)
        self.status_label.setText(status_text)

        self.logger.info("External tools verification completed")

    def reset_to_defaults(self):
        """Reset all settings to defaults"""
        reply = QMessageBox.question(
            self,
            "Restaurar Valores Predeterminados",
            "¿Estás seguro de que quieres restaurar todos los valores predeterminados?\n\n"
            "Esta acción no se puede deshacer.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            # Reset config to defaults
            from ..infra.config import AppConfig
            self.config_manager.config = AppConfig()
            self.config_manager.save()

            # Reload UI
            self.load_settings()

            QMessageBox.information(
                self,
                "Valores Restaurados",
                "Se han restaurado todos los valores predeterminados."
            )
            self.logger.info("Settings reset to defaults")
