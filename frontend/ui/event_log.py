"""Widget dziennika zdarzen - lista naruszen stref."""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QPushButton, QLabel, QComboBox, QLineEdit, QGroupBox, QHeaderView,
    QAbstractItemView
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QColor, QBrush
from typing import List, Dict, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class EventLogWidget(QWidget):
    """
    Widget for displaying event log with filtering and refresh capabilities.
    """

    refresh_requested = pyqtSignal()
    event_selected = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)

        self.events: List[Dict] = []
        self.auto_refresh = False
        self.refresh_interval = 5000  # ms

        self.init_ui()

        # Auto-refresh timer
        self.refresh_timer = QTimer()
        self.refresh_timer.timeout.connect(self.refresh_requested.emit)

    def init_ui(self):
        """Initialize UI."""
        layout = QVBoxLayout(self)

        # Controls
        controls_group = QGroupBox("Filters & Controls")
        controls_layout = QHBoxLayout()

        # Zone filter
        controls_layout.addWidget(QLabel("Zone:"))
        self.combo_zone_filter = QComboBox()
        self.combo_zone_filter.addItem("All Zones", None)
        self.combo_zone_filter.currentIndexChanged.connect(self.on_filter_changed)
        controls_layout.addWidget(self.combo_zone_filter)

        # Event type filter
        controls_layout.addWidget(QLabel("Type:"))
        self.combo_type_filter = QComboBox()
        self.combo_type_filter.addItem("All Types", None)
        self.combo_type_filter.addItem("Person in Zone", "person_in_zone")
        self.combo_type_filter.addItem("Component in Zone", "component_in_zone")
        self.combo_type_filter.currentIndexChanged.connect(self.on_filter_changed)
        controls_layout.addWidget(self.combo_type_filter)

        # Limit
        controls_layout.addWidget(QLabel("Limit:"))
        self.combo_limit = QComboBox()
        for limit in [50, 100, 200, 500]:
            self.combo_limit.addItem(str(limit), limit)
        self.combo_limit.setCurrentIndex(0)
        self.combo_limit.currentIndexChanged.connect(self.on_filter_changed)
        controls_layout.addWidget(self.combo_limit)

        controls_layout.addStretch()

        # Auto-refresh toggle
        self.btn_auto_refresh = QPushButton("Auto-Refresh: OFF")
        self.btn_auto_refresh.setCheckable(True)
        self.btn_auto_refresh.clicked.connect(self.toggle_auto_refresh)
        controls_layout.addWidget(self.btn_auto_refresh)

        # Manual refresh
        self.btn_refresh = QPushButton("= Refresh")
        self.btn_refresh.clicked.connect(self.refresh_requested.emit)
        controls_layout.addWidget(self.btn_refresh)

        # Clear
        self.btn_clear = QPushButton("Clear")
        self.btn_clear.clicked.connect(self.clear)
        controls_layout.addWidget(self.btn_clear)

        controls_group.setLayout(controls_layout)
        layout.addWidget(controls_group)

        # Event table
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels([
            "Timestamp", "Zone", "Type", "Severity", "Persons", "Components", "Actions"
        ])

        # Table settings
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setAlternatingRowColors(True)
        self.table.itemSelectionChanged.connect(self.on_selection_changed)

        # Resize columns
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)  # Timestamp
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)            # Zone
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)  # Type
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)  # Severity
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)  # Persons
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)  # Components
        header.setSectionResizeMode(6, QHeaderView.ResizeMode.Stretch)            # Actions

        layout.addWidget(self.table)

        # Status
        self.status_label = QLabel("No events loaded")
        self.status_label.setStyleSheet("QLabel { color: #888; font-size: 10px; }")
        layout.addWidget(self.status_label)

    def set_events(self, events: List[Dict]):
        """Set and display events."""
        self.events = events
        self.populate_table()
        self.update_status()

    def populate_table(self):
        """Populate table with events."""
        self.table.setRowCount(0)

        for event in self.events:
            self.add_event_row(event)

    def add_event_row(self, event: Dict):
        """Add a single event row to table."""
        row = self.table.rowCount()
        self.table.insertRow(row)

        # Timestamp
        timestamp = event.get("timestamp", "")
        if timestamp:
            try:
                dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                timestamp_str = dt.strftime("%Y-%m-%d %H:%M:%S")
            except:
                timestamp_str = timestamp
        else:
            timestamp_str = "N/A"
        self.table.setItem(row, 0, QTableWidgetItem(timestamp_str))

        # Zone
        zone_name = event.get("zone_name", "Unknown")
        self.table.setItem(row, 1, QTableWidgetItem(zone_name))

        # Event type
        event_type = event.get("event_type", "unknown")
        event_type_display = event_type.replace("_", " ").title()
        self.table.setItem(row, 2, QTableWidgetItem(event_type_display))

        # Severity
        severity = event.get("severity", "medium")
        severity_item = QTableWidgetItem(severity.upper())

        # Color code severity
        if severity == "critical":
            severity_item.setBackground(QBrush(QColor(255, 0, 0, 100)))
        elif severity == "high":
            severity_item.setBackground(QBrush(QColor(255, 140, 0, 100)))
        elif severity == "medium":
            severity_item.setBackground(QBrush(QColor(255, 255, 0, 100)))

        self.table.setItem(row, 3, severity_item)

        # Persons
        num_persons = event.get("num_persons", 0)
        self.table.setItem(row, 4, QTableWidgetItem(str(num_persons)))

        # Components
        num_components = event.get("num_components", 0)
        self.table.setItem(row, 5, QTableWidgetItem(str(num_components)))

        # Actions
        actions = []
        if event.get("relay_triggered", False):
            actions.append("RELAY")
        if event.get("buzzer_triggered", False):
            actions.append("BUZZER")
        if event.get("notification_sent", False):
            actions.append("NOTIFY")

        actions_str = ", ".join(actions) if actions else "None"
        self.table.setItem(row, 6, QTableWidgetItem(actions_str))

    def on_selection_changed(self):
        """Handle selection change."""
        selected = self.table.selectedItems()
        if selected:
            row = selected[0].row()
            if 0 <= row < len(self.events):
                self.event_selected.emit(self.events[row])

    def on_filter_changed(self):
        """Handle filter change."""
        # Emit refresh request with filters
        self.refresh_requested.emit()

    def get_filters(self) -> Dict:
        """Get current filter settings."""
        return {
            "zone_name": self.combo_zone_filter.currentData(),
            "event_type": self.combo_type_filter.currentData(),
            "limit": self.combo_limit.currentData()
        }

    def update_zone_filter(self, zones: List[str]):
        """Update zone filter dropdown."""
        current = self.combo_zone_filter.currentData()

        self.combo_zone_filter.clear()
        self.combo_zone_filter.addItem("All Zones", None)

        for zone in zones:
            self.combo_zone_filter.addItem(zone, zone)

        # Restore selection
        if current:
            index = self.combo_zone_filter.findData(current)
            if index >= 0:
                self.combo_zone_filter.setCurrentIndex(index)

    def toggle_auto_refresh(self, checked: bool):
        """Toggle auto-refresh."""
        self.auto_refresh = checked

        if checked:
            self.btn_auto_refresh.setText(f"Auto-Refresh: ON ({self.refresh_interval/1000:.0f}s)")
            self.refresh_timer.start(self.refresh_interval)
        else:
            self.btn_auto_refresh.setText("Auto-Refresh: OFF")
            self.refresh_timer.stop()

    def set_refresh_interval(self, interval_ms: int):
        """Set auto-refresh interval in milliseconds."""
        self.refresh_interval = interval_ms

        if self.auto_refresh:
            self.refresh_timer.setInterval(interval_ms)
            self.btn_auto_refresh.setText(f"Auto-Refresh: ON ({interval_ms/1000:.0f}s)")

    def update_status(self):
        """Update status label."""
        count = len(self.events)
        if count == 0:
            self.status_label.setText("No events to display")
        else:
            filters = self.get_filters()
            filter_text = []
            if filters["zone_name"]:
                filter_text.append(f"zone={filters['zone_name']}")
            if filters["event_type"]:
                filter_text.append(f"type={filters['event_type']}")

            filter_str = f" (filtered: {', '.join(filter_text)})" if filter_text else ""
            self.status_label.setText(f"Showing {count} events{filter_str}")

    def clear(self):
        """Clear event list."""
        self.events = []
        self.table.setRowCount(0)
        self.update_status()

    def export_to_csv(self, filepath: str) -> bool:
        """Export events to CSV file."""
        try:
            import csv

            with open(filepath, 'w', newline='') as f:
                writer = csv.writer(f)

                # Header
                writer.writerow([
                    "Timestamp", "Zone", "Event Type", "Severity",
                    "Persons", "Components", "Relay", "Buzzer", "Notification",
                    "Description"
                ])

                # Data
                for event in self.events:
                    writer.writerow([
                        event.get("timestamp", ""),
                        event.get("zone_name", ""),
                        event.get("event_type", ""),
                        event.get("severity", ""),
                        event.get("num_persons", 0),
                        event.get("num_components", 0),
                        event.get("relay_triggered", False),
                        event.get("buzzer_triggered", False),
                        event.get("notification_sent", False),
                        event.get("description", "")
                    ])

            logger.info(f"Exported {len(self.events)} events to {filepath}")
            return True

        except Exception as e:
            logger.error(f"Failed to export events: {e}")
            return False


# Test/Example usage
if __name__ == "__main__":
    from PyQt6.QtWidgets import QApplication
    import sys

    app = QApplication(sys.argv)

    widget = EventLogWidget()
    widget.setWindowTitle("Event Log Test")
    widget.resize(1000, 600)

    # Add test events
    test_events = [
        {
            "timestamp": "2025-01-23T10:30:15",
            "zone_name": "Zone_1",
            "event_type": "person_in_danger_zone",
            "severity": "critical",
            "num_persons": 1,
            "num_components": 0,
            "relay_triggered": True,
            "buzzer_triggered": True,
            "notification_sent": False,
            "description": "Person detected in critical zone"
        },
        {
            "timestamp": "2025-01-23T10:28:42",
            "zone_name": "Zone_2",
            "event_type": "person_in_danger_zone",
            "severity": "high",
            "num_persons": 1,
            "num_components": 0,
            "relay_triggered": False,
            "buzzer_triggered": True,
            "notification_sent": True,
            "description": "Person detected in danger zone"
        }
    ]

    widget.set_events(test_events)
    widget.show()

    sys.exit(app.exec())
