"""Glowne okno aplikacji - 4 zakladki: podglad, strefy, dziennik, statystyki."""

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QTabWidget,
    QMenuBar, QMenu, QStatusBar, QPushButton, QLabel, QLineEdit,
    QDialog, QDialogButtonBox, QMessageBox, QFileDialog, QToolBar
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QAction, QIcon
import logging
import sys
from pathlib import Path

# Import custom widgets
from frontend.ui.live_view import LiveViewWidget
from frontend.ui.zone_config import ZoneConfigWidget
from frontend.ui.event_log import EventLogWidget
from frontend.ui.statistics import StatisticsWidget
from frontend.api_client.client import BackendAPIClient, StatusMonitor

logger = logging.getLogger(__name__)


class ConnectionDialog(QDialog):
    """Dialog for configuring backend connection."""

    def __init__(self, current_url: str = "http://localhost:8000", parent=None):
        super().__init__(parent)
        self.setWindowTitle("Backend Connection")
        self.init_ui(current_url)

    def init_ui(self, current_url: str):
        """Initialize UI."""
        layout = QVBoxLayout(self)

        # URL input
        layout.addWidget(QLabel("Backend URL:"))
        self.url_input = QLineEdit(current_url)
        self.url_input.setPlaceholderText("http://raspberry-pi-ip:8000")
        layout.addWidget(self.url_input)

        # Examples
        examples = QLabel(
            "<small>Examples:<br>"
            "- http://localhost:8000 (local testing)<br>"
            "- http://192.168.1.100:8000 (Raspberry Pi)<br>"
            "- http://raspberrypi.local:8000 (mDNS)</small>"
        )
        examples.setStyleSheet("QLabel { color: #888; }")
        layout.addWidget(examples)

        # Buttons
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_url(self) -> str:
        """Get entered URL."""
        return self.url_input.text().strip()


class MainWindow(QMainWindow):
    """
    Main application window integrating all components.
    """

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Vision System")
        self.resize(1400, 900)

        # API Client
        self.api_client = BackendAPIClient()
        self.api_client.connected.connect(self.on_connected)
        self.api_client.disconnected.connect(self.on_disconnected)
        self.api_client.error.connect(self.on_api_error)

        # Status monitor
        self.status_monitor = StatusMonitor(self.api_client, interval=2)
        self.status_monitor.status_updated.connect(self.on_status_updated)
        self.status_monitor.connection_lost.connect(self.on_connection_lost)

        # UI setup
        self.init_ui()
        self.create_menu_bar()
        self.create_toolbar()
        self.create_status_bar()

        # Auto-connect on startup
        self.show_connection_dialog()

    def init_ui(self):
        """Initialize main UI."""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(0, 0, 0, 0)

        # Tab widget for different views
        self.tabs = QTabWidget()

        # Tab 1: Live View & Monitoring
        self.live_view = LiveViewWidget()
        self.live_view.snapshot_requested.connect(self.on_snapshot_requested)
        self.tabs.addTab(self.live_view, "Live View")

        # Tab 2: Zone Configuration
        self.zone_editor = ZoneConfigWidget()
        self.zone_editor.zones_updated.connect(self.on_zones_updated)
        self.tabs.addTab(self.zone_editor, "Zone Configuration")

        # Tab 3: Event Log
        self.event_log = EventLogWidget()
        self.event_log.refresh_requested.connect(self.refresh_events)
        self.event_log.event_selected.connect(self.on_event_selected)
        self.tabs.addTab(self.event_log, "Event Log")

        # Tab 4: Statistics
        self.statistics = StatisticsWidget()
        self.statistics.refresh_requested.connect(self.refresh_statistics)
        self.tabs.addTab(self.statistics, "Statistics")

        layout.addWidget(self.tabs)

        # Auto-refresh timers
        self.live_view_timer = QTimer()
        self.live_view_timer.timeout.connect(self.refresh_live_view)

        self.stats_timer = QTimer()
        self.stats_timer.timeout.connect(self.refresh_statistics)

    def create_menu_bar(self):
        """Create menu bar."""
        menubar = self.menuBar()

        # File menu
        file_menu = menubar.addMenu("&File")

        connect_action = QAction("&Connect to Backend...", self)
        connect_action.setShortcut("Ctrl+O")
        connect_action.triggered.connect(self.show_connection_dialog)
        file_menu.addAction(connect_action)

        file_menu.addSeparator()

        export_events_action = QAction("Export Events to CSV...", self)
        export_events_action.triggered.connect(self.export_events)
        file_menu.addAction(export_events_action)

        file_menu.addSeparator()

        exit_action = QAction("E&xit", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # Zones menu
        zones_menu = menubar.addMenu("&Zones")

        load_zones_action = QAction("&Load Zones...", self)
        load_zones_action.triggered.connect(self.load_zones_from_file)
        zones_menu.addAction(load_zones_action)

        save_zones_action = QAction("&Save Zones...", self)
        save_zones_action.triggered.connect(self.save_zones_to_file)
        zones_menu.addAction(save_zones_action)

        zones_menu.addSeparator()

        sync_to_backend_action = QAction("Sync to Backend", self)
        sync_to_backend_action.triggered.connect(self.sync_zones_to_backend)
        zones_menu.addAction(sync_to_backend_action)

        sync_from_backend_action = QAction("Sync from Backend", self)
        sync_from_backend_action.triggered.connect(self.sync_zones_from_backend)
        zones_menu.addAction(sync_from_backend_action)

        # View menu
        view_menu = menubar.addMenu("&View")

        refresh_action = QAction("&Refresh All", self)
        refresh_action.setShortcut("F5")
        refresh_action.triggered.connect(self.refresh_all)
        view_menu.addAction(refresh_action)

        # Help menu
        help_menu = menubar.addMenu("&Help")

        about_action = QAction("&About", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)

        docs_action = QAction("&Documentation", self)
        docs_action.triggered.connect(self.show_documentation)
        help_menu.addAction(docs_action)

    def create_toolbar(self):
        """Create toolbar."""
        toolbar = QToolBar("Main Toolbar")
        self.addToolBar(toolbar)

        # Connection status indicator
        self.connection_status = QLabel("Disconnected")
        self.connection_status.setStyleSheet("QLabel { padding: 5px; color: #ff4444; }")
        toolbar.addWidget(self.connection_status)

        toolbar.addSeparator()

        # Quick actions
        refresh_btn = QPushButton("= Refresh")
        refresh_btn.clicked.connect(self.refresh_all)
        toolbar.addWidget(refresh_btn)

        # Emergency stop
        toolbar.addSeparator()
        emergency_stop_btn = QPushButton("EMERGENCY STOP")
        emergency_stop_btn.setStyleSheet("""
            QPushButton {
                background-color: #cc0000;
                color: white;
                font-weight: bold;
                padding: 5px 15px;
            }
            QPushButton:hover {
                background-color: #ff0000;
            }
        """)
        emergency_stop_btn.clicked.connect(self.emergency_stop)
        toolbar.addWidget(emergency_stop_btn)

        # Resume button
        resume_btn = QPushButton("Resume")
        resume_btn.setStyleSheet("""
            QPushButton {
                background-color: #00cc00;
                color: white;
                font-weight: bold;
                padding: 5px 15px;
            }
            QPushButton:hover {
                background-color: #00ff00;
            }
        """)
        resume_btn.clicked.connect(self.resume_production)
        toolbar.addWidget(resume_btn)

    def create_status_bar(self):
        """Create status bar."""
        self.status_bar = self.statusBar()
        self.status_bar.showMessage("Ready")

    # ==========================================
    # Connection Management
    # ==========================================

    def show_connection_dialog(self):
        """Show connection dialog."""
        dialog = ConnectionDialog(self.api_client.base_url, self)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            url = dialog.get_url()
            if url:
                self.connect_to_backend(url)

    def connect_to_backend(self, url: str):
        """Connect to backend server."""
        self.api_client.set_base_url(url)
        self.status_bar.showMessage(f"Connecting to {url}...")

        if self.api_client.test_connection():
            self.status_bar.showMessage(f"Connected to {url}", 5000)
            self.start_monitoring()
            self.refresh_all()
        else:
            self.status_bar.showMessage(f"Failed to connect to {url}", 5000)
            QMessageBox.warning(
                self,
                "Connection Failed",
                f"Could not connect to backend at {url}\n\n"
                "Please check:\n"
                "- Backend is running\n"
                "- URL is correct\n"
                "- Network connectivity"
            )

    def start_monitoring(self):
        """Start background monitoring."""
        if not self.status_monitor.isRunning():
            self.status_monitor.start()

        # Start refresh timers
        self.live_view_timer.start(100)  # 10 FPS for live view
        self.stats_timer.start(5000)     # 5 seconds for stats

    def stop_monitoring(self):
        """Stop background monitoring."""
        self.status_monitor.stop()
        self.live_view_timer.stop()
        self.stats_timer.stop()

    def on_connected(self):
        """Handle connection established."""
        self.connection_status.setText("Connected")
        self.connection_status.setStyleSheet("QLabel { padding: 5px; color: #44ff44; }")
        logger.info("Connected to backend")

    def on_disconnected(self):
        """Handle disconnection."""
        self.connection_status.setText("Disconnected")
        self.connection_status.setStyleSheet("QLabel { padding: 5px; color: #ff4444; }")
        logger.warning("Disconnected from backend")

    def on_connection_lost(self):
        """Handle connection lost."""
        self.connection_status.setText("Connection Lost")
        self.connection_status.setStyleSheet("QLabel { padding: 5px; color: #ff4444; }")

        QMessageBox.warning(
            self,
            "Connection Lost",
            "Connection to backend was lost.\n\nPlease check backend status."
        )

        self.stop_monitoring()

    def on_api_error(self, error_msg: str):
        """Handle API error."""
        self.status_bar.showMessage(f"Error: {error_msg}", 5000)

    # ==========================================
    # Data Refresh
    # ==========================================

    def refresh_all(self):
        """Refresh all data from backend."""
        self.refresh_live_view()
        self.refresh_zones()
        self.refresh_events()
        self.refresh_statistics()
        self.status_bar.showMessage("All data refreshed", 3000)

    def refresh_live_view(self):
        """Refresh live camera view."""
        # TODO: Implement WebSocket or polling for live frames
        # For now, just update status
        status = self.api_client.get_status()
        if status:
            camera_status = status.get("camera", {})
            fps = camera_status.get("fps", 0)
            self.live_view.set_fps(fps)

    def refresh_zones(self):
        """Refresh zones from backend."""
        zones_data = self.api_client.get_zones()
        if zones_data:
            zones = zones_data.get("zones", [])
            self.zone_editor.set_zones(zones)
            self.live_view.set_zones(zones)

            # Update event log filter
            zone_names = [z["name"] for z in zones]
            self.event_log.update_zone_filter(zone_names)

    def refresh_events(self):
        """Refresh event log."""
        filters = self.event_log.get_filters()

        events_data = self.api_client.get_events(
            limit=filters["limit"],
            event_type=filters["event_type"],
            zone_name=filters["zone_name"]
        )

        if events_data:
            events = events_data.get("events", [])
            self.event_log.set_events(events)

    def refresh_statistics(self):
        """Refresh statistics."""
        # Get statistics
        stats = self.api_client.get_statistics()
        if stats:
            self.statistics.update_statistics(stats)

        # Get status for performance data
        status = self.api_client.get_status()
        if status:
            camera = status.get("camera", {})
            perf_data = {
                "fps": camera.get("fps", 0),
                "detection_time_ms": 0,  # TODO: Get from status
                "cpu_usage_percent": 0,
                "memory_usage_mb": 0
            }
            self.statistics.update_performance(perf_data)

        # Get zones statistics
        zones_data = self.api_client.get_zones()
        if zones_data:
            self.statistics.update_zones(zones_data)

    def on_status_updated(self, status: Dict):
        """Handle status update from monitor."""
        # Update status bar
        camera = status.get("camera", {})
        running = camera.get("running", False)
        fps = camera.get("fps", 0)

        if running:
            self.live_view.set_status(f"Running - {fps:.1f} FPS")
        else:
            self.live_view.set_status("Camera not running")

    # ==========================================
    # Zone Management
    # ==========================================

    def on_zones_updated(self, zones: List):
        """Handle zones updated in editor."""
        # Zones changed locally, update live view
        self.live_view.set_zones([z.to_dict() if hasattr(z, 'to_dict') else z for z in zones])

    def sync_zones_to_backend(self):
        """Synchronize local zones to backend."""
        zones = self.zone_editor.get_zones()

        if self.api_client.sync_zones_to_backend(zones):
            QMessageBox.information(
                self,
                "Success",
                f"Synchronized {len(zones)} zones to backend"
            )
            self.refresh_zones()
        else:
            QMessageBox.warning(
                self,
                "Failed",
                "Failed to synchronize zones to backend"
            )

    def sync_zones_from_backend(self):
        """Synchronize zones from backend to local."""
        zones = self.api_client.sync_zones_from_backend()

        if zones:
            self.zone_editor.set_zones(zones)
            QMessageBox.information(
                self,
                "Success",
                f"Synchronized {len(zones)} zones from backend"
            )
        else:
            QMessageBox.warning(
                self,
                "Failed",
                "Failed to synchronize zones from backend"
            )

    def load_zones_from_file(self):
        """Load zones from JSON file."""
        filepath, _ = QFileDialog.getOpenFileName(
            self,
            "Load Zones Configuration",
            "",
            "JSON Files (*.json)"
        )

        if filepath:
            # Let zone editor handle the loading
            self.zone_editor.load_zones_from_file()

    def save_zones_to_file(self):
        """Save zones to JSON file."""
        # Let zone editor handle the saving
        self.zone_editor.save_zones_to_file()

    # ==========================================
    # Event Handling
    # ==========================================

    def on_event_selected(self, event: Dict):
        """Handle event selection."""
        # Could show event details, frame image, etc.
        logger.info(f"Event selected: {event.get('id')}")

    def on_snapshot_requested(self):
        """Handle snapshot request."""
        # TODO: Request snapshot from backend
        logger.info("Snapshot requested")

    # ==========================================
    # Emergency Controls
    # ==========================================

    def emergency_stop(self):
        """Trigger emergency stop."""
        reply = QMessageBox.warning(
            self,
            "Emergency Stop",
            "Are you sure you want to STOP the production line?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            if self.api_client.activate_relay():
                self.status_bar.showMessage("EMERGENCY STOP ACTIVATED", 10000)
                QMessageBox.information(self, "Emergency Stop", "Production line stopped!")
            else:
                QMessageBox.critical(self, "Error", "Failed to activate emergency stop!")

    def resume_production(self):
        """Resume production."""
        reply = QMessageBox.question(
            self,
            "Resume Production",
            "Resume production line?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            if self.api_client.deactivate_relay():
                self.status_bar.showMessage("Production resumed", 5000)
            else:
                QMessageBox.critical(self, "Error", "Failed to resume production!")

    # ==========================================
    # Utilities
    # ==========================================

    def export_events(self):
        """Export events to CSV."""
        filepath, _ = QFileDialog.getSaveFileName(
            self,
            "Export Events",
            "",
            "CSV Files (*.csv)"
        )

        if filepath:
            if self.event_log.export_to_csv(filepath):
                QMessageBox.information(self, "Success", f"Events exported to {filepath}")
            else:
                QMessageBox.warning(self, "Failed", "Failed to export events")

    def show_about(self):
        """Show about dialog."""
        QMessageBox.about(
            self,
            "O programie",
            "<h3>Vision System</h3>"
            "<p>Version 1.0.0</p>"
            "<p>Real-time object detection and zone monitoring for production lines.</p>"
            "<p><b>Features:</b></p>"
            "<ul>"
            "<li>Person detection in danger zones</li>"
            "<li>Component recognition</li>"
            "<li>Automated safety responses</li>"
            "<li>Event logging and statistics</li>"
            "</ul>"
            "<p><small>Developed with PyQt6, OpenCV, and YOLOv8</small></p>"
        )

    def show_documentation(self):
        """Show documentation."""
        QMessageBox.information(
            self,
            "Documentation",
            "Documentation is available in the docs/ directory:\n\n"
            "- installation.md - Installation guide\n"
            "- zone_editor_guide.md - Zone editor manual\n"
            "- README.md - Project overview\n\n"
            "Online documentation: http://<backend-ip>:8000/docs"
        )

    def closeEvent(self, event):
        """Handle window close event."""
        self.stop_monitoring()
        event.accept()


# For testing
if __name__ == "__main__":
    from PyQt6.QtWidgets import QApplication

    app = QApplication(sys.argv)

    # Set dark theme
    app.setStyle("Fusion")

    window = MainWindow()
    window.show()

    sys.exit(app.exec())
