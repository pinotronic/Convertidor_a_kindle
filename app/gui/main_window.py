"""Main application window"""

import sys
from pathlib import Path
from PyQt6.QtWidgets import (
    QApplication,
    QMainWindow,
    QTabWidget,
    QVBoxLayout,
    QWidget,
    QStatusBar,
    QMessageBox,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon

from .convert_tab import ConvertTab
from .repair_tab import RepairTab
from .history_tab import HistoryTab
from .settings_tab import SettingsTab
from .help_tab import HelpTab
from ..infra.config import ConfigManager
from ..infra.logging_utils import LogManager


class MainWindow(QMainWindow):
    """Main application window"""

    def __init__(self):
        super().__init__()

        # Initialize configuration and logging
        self.config_manager = ConfigManager()
        self.log_manager = LogManager()
        self.logger = self.log_manager.get_logger()

        self.setWindowTitle("Convertidor de eBooks para Kindle")
        self.resize(
            self.config_manager.config.window_width,
            self.config_manager.config.window_height,
        )

        # Create central widget and layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)

        # Create tab widget
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        # Add tabs
        self.convert_tab = ConvertTab(self.config_manager, self.log_manager)
        self.tabs.addTab(self.convert_tab, "Convertir")

        self.repair_tab = RepairTab(self.config_manager, self.log_manager)
        self.tabs.addTab(self.repair_tab, "Reparar")

        self.history_tab = HistoryTab(self.config_manager, self.log_manager)
        self.tabs.addTab(self.history_tab, "Historial")

        self.settings_tab = SettingsTab(self.config_manager, self.log_manager)
        self.tabs.addTab(self.settings_tab, "Configuración")

        self.help_tab = HelpTab(self.config_manager, self.log_manager)
        self.tabs.addTab(self.help_tab, "Ayuda")

        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Listo")

        self.logger.info("Application started")

    def closeEvent(self, event):
        """Handle window close event"""
        # Save configuration
        self.config_manager.save()
        self.logger.info("Application closed")
        event.accept()


def main():
    """Main entry point"""
    app = QApplication(sys.argv)
    app.setApplicationName("Kindle Converter")
    app.setOrganizationName("KindleTools")

    window = MainWindow()
    window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
