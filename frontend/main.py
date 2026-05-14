"""Aplikacja desktopowa PyQt6 - punkt wejscia."""

import sys
import logging
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QPalette, QColor
from PyQt6.QtCore import Qt

from frontend.ui.main_window import MainWindow


def setup_logging():
    """Configure logging for the application."""
    # Create logs directory
    log_dir = Path(__file__).parent / "logs"
    log_dir.mkdir(exist_ok=True)

    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_dir / "frontend.log"),
            logging.StreamHandler(sys.stdout)
        ]
    )

    logger = logging.getLogger(__name__)
    logger.info("Uruchamianie aplikacji desktopowej...")


def setup_dark_theme(app: QApplication):
    """Configure dark theme for the application."""
    app.setStyle("Fusion")

    # Dark palette
    dark_palette = QPalette()

    # Base colors
    dark_palette.setColor(QPalette.ColorRole.Window, QColor(53, 53, 53))
    dark_palette.setColor(QPalette.ColorRole.WindowText, Qt.GlobalColor.white)
    dark_palette.setColor(QPalette.ColorRole.Base, QColor(35, 35, 35))
    dark_palette.setColor(QPalette.ColorRole.AlternateBase, QColor(53, 53, 53))
    dark_palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(25, 25, 25))
    dark_palette.setColor(QPalette.ColorRole.ToolTipText, Qt.GlobalColor.white)
    dark_palette.setColor(QPalette.ColorRole.Text, Qt.GlobalColor.white)
    dark_palette.setColor(QPalette.ColorRole.Button, QColor(53, 53, 53))
    dark_palette.setColor(QPalette.ColorRole.ButtonText, Qt.GlobalColor.white)
    dark_palette.setColor(QPalette.ColorRole.BrightText, Qt.GlobalColor.red)
    dark_palette.setColor(QPalette.ColorRole.Link, QColor(42, 130, 218))
    dark_palette.setColor(QPalette.ColorRole.Highlight, QColor(42, 130, 218))
    dark_palette.setColor(QPalette.ColorRole.HighlightedText, QColor(35, 35, 35))

    # Disabled colors
    dark_palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, QColor(127, 127, 127))
    dark_palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text, QColor(127, 127, 127))
    dark_palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText, QColor(127, 127, 127))
    dark_palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Highlight, QColor(80, 80, 80))
    dark_palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.HighlightedText, QColor(127, 127, 127))

    app.setPalette(dark_palette)

    # Additional stylesheet for fine-tuning
    app.setStyleSheet("""
        QToolTip {
            color: #ffffff;
            background-color: #2b2b2b;
            border: 1px solid #767676;
            padding: 5px;
        }

        QGroupBox {
            border: 1px solid #555555;
            border-radius: 5px;
            margin-top: 10px;
            padding-top: 10px;
        }

        QGroupBox::title {
            subcontrol-origin: margin;
            left: 10px;
            padding: 0 5px;
        }

        QTabWidget::pane {
            border: 1px solid #555555;
            top: -1px;
        }

        QTabBar::tab {
            background: #353535;
            border: 1px solid #555555;
            padding: 8px 16px;
            margin-right: 2px;
        }

        QTabBar::tab:selected {
            background: #2a82da;
        }

        QTabBar::tab:hover {
            background: #454545;
        }

        QPushButton {
            padding: 5px 15px;
            border: 1px solid #555555;
            border-radius: 3px;
        }

        QPushButton:hover {
            background-color: #454545;
        }

        QPushButton:pressed {
            background-color: #2a82da;
        }

        QTableWidget {
            gridline-color: #555555;
        }

        QHeaderView::section {
            background-color: #454545;
            padding: 5px;
            border: 1px solid #555555;
        }
    """)


def main():
    """Main entry point."""
    # Setup logging
    setup_logging()
    logger = logging.getLogger(__name__)

    # Create application
    app = QApplication(sys.argv)
    app.setApplicationName("Vision System")
    app.setOrganizationName("Industrial Automation")
    app.setApplicationVersion("1.0.0")

    # Setup theme
    setup_dark_theme(app)

    # Create and show main window
    try:
        window = MainWindow()
        window.show()

        logger.info("Application started successfully")

        # Run application
        exit_code = app.exec()

        logger.info(f"Application exiting with code: {exit_code}")
        return exit_code

    except Exception as e:
        logger.critical(f"Fatal error: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
