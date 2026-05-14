"""Widget statystyk systemu - metryki wydajnosci i liczniki zdarzen."""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QGroupBox,
    QGridLayout, QPushButton
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont
from typing import Dict, Optional
import logging

logger = logging.getLogger(__name__)


class StatisticCard(QWidget):
    """
    Card widget for displaying a single statistic.
    """

    def __init__(self, title: str, value: str = "0", unit: str = "", parent=None):
        super().__init__(parent)
        self.init_ui(title, value, unit)

    def init_ui(self, title: str, value: str, unit: str):
        """Initialize UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)

        # Title
        title_label = QLabel(title)
        title_label.setStyleSheet("QLabel { color: #888; font-size: 11px; }")
        layout.addWidget(title_label)

        # Value
        self.value_label = QLabel(value)
        font = QFont()
        font.setPointSize(24)
        font.setBold(True)
        self.value_label.setFont(font)
        self.value_label.setStyleSheet("QLabel { color: #fff; }")
        layout.addWidget(self.value_label)

        # Unit
        if unit:
            unit_label = QLabel(unit)
            unit_label.setStyleSheet("QLabel { color: #aaa; font-size: 12px; }")
            layout.addWidget(unit_label)

        layout.addStretch()

        # Styling
        self.setStyleSheet("""
            StatisticCard {
                background-color: #2b2b2b;
                border-radius: 5px;
                border: 1px solid #444;
            }
        """)

    def set_value(self, value: str):
        """Update value."""
        self.value_label.setText(value)

    def set_color(self, color: str):
        """Set value color."""
        self.value_label.setStyleSheet(f"QLabel {{ color: {color}; }}")


class StatisticsWidget(QWidget):
    """
    Widget for displaying system statistics and metrics.
    """

    refresh_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()

    def init_ui(self):
        """Initialize UI."""
        layout = QVBoxLayout(self)

        # Header
        header_layout = QHBoxLayout()

        title = QLabel("System Statistics")
        font = QFont()
        font.setPointSize(14)
        font.setBold(True)
        title.setFont(font)
        header_layout.addWidget(title)

        header_layout.addStretch()

        self.btn_refresh = QPushButton("= Refresh")
        self.btn_refresh.clicked.connect(self.refresh_requested.emit)
        header_layout.addWidget(self.btn_refresh)

        layout.addLayout(header_layout)

        # Event Statistics
        events_group = QGroupBox("Event Statistics")
        events_layout = QGridLayout()

        self.card_total_events = StatisticCard("Total Events", "0")
        events_layout.addWidget(self.card_total_events, 0, 0)

        self.card_critical_events = StatisticCard("Critical Events", "0")
        events_layout.addWidget(self.card_critical_events, 0, 1)

        self.card_person_events = StatisticCard("Person Detections", "0")
        events_layout.addWidget(self.card_person_events, 0, 2)

        self.card_component_events = StatisticCard("Component Detections", "0")
        events_layout.addWidget(self.card_component_events, 0, 3)

        events_group.setLayout(events_layout)
        layout.addWidget(events_group)

        # System Performance
        perf_group = QGroupBox("System Performance")
        perf_layout = QGridLayout()

        self.card_fps = StatisticCard("Camera FPS", "0", "fps")
        perf_layout.addWidget(self.card_fps, 0, 0)

        self.card_detection_time = StatisticCard("Detection Time", "0", "ms")
        perf_layout.addWidget(self.card_detection_time, 0, 1)

        self.card_cpu = StatisticCard("CPU Usage", "0", "%")
        perf_layout.addWidget(self.card_cpu, 0, 2)

        self.card_memory = StatisticCard("Memory", "0", "MB")
        perf_layout.addWidget(self.card_memory, 0, 3)

        perf_group.setLayout(perf_layout)
        layout.addWidget(perf_group)

        # Zone Statistics
        zones_group = QGroupBox("Zone Statistics")
        zones_layout = QGridLayout()

        self.card_total_zones = StatisticCard("Total Zones", "0")
        zones_layout.addWidget(self.card_total_zones, 0, 0)

        self.card_enabled_zones = StatisticCard("Enabled Zones", "0")
        zones_layout.addWidget(self.card_enabled_zones, 0, 1)

        self.card_critical_zones = StatisticCard("Critical Zones", "0")
        zones_layout.addWidget(self.card_critical_zones, 0, 2)

        self.card_violations_today = StatisticCard("Violations Today", "0")
        zones_layout.addWidget(self.card_violations_today, 0, 3)

        zones_group.setLayout(zones_layout)
        layout.addWidget(zones_group)

        # Actions
        actions_group = QGroupBox("System Actions")
        actions_layout = QGridLayout()

        self.card_relay_triggers = StatisticCard("Relay Activations", "0")
        actions_layout.addWidget(self.card_relay_triggers, 0, 0)

        self.card_alarms = StatisticCard("Alarms Triggered", "0")
        actions_layout.addWidget(self.card_alarms, 0, 1)

        self.card_uptime = StatisticCard("Uptime", "0:00:00", "h:m:s")
        actions_layout.addWidget(self.card_uptime, 0, 2)

        self.card_status = StatisticCard("System Status", "OK")
        actions_layout.addWidget(self.card_status, 0, 3)

        actions_group.setLayout(actions_layout)
        layout.addWidget(actions_group)

        layout.addStretch()

    def update_statistics(self, stats: Dict):
        """Update statistics display."""
        # Event statistics
        self.card_total_events.set_value(str(stats.get("total_events", 0)))
        self.card_critical_events.set_value(str(stats.get("critical_events", 0)))
        self.card_person_events.set_value(str(stats.get("person_events", 0)))
        self.card_component_events.set_value(str(stats.get("component_events", 0)))

        # Color code critical events
        critical = stats.get("critical_events", 0)
        if critical > 0:
            self.card_critical_events.set_color("#ff4444")
        else:
            self.card_critical_events.set_color("#44ff44")

        # Relay triggers
        relay_count = stats.get("relay_triggered_count", 0)
        self.card_relay_triggers.set_value(str(relay_count))

    def update_performance(self, perf: Dict):
        """Update performance metrics."""
        self.card_fps.set_value(f"{perf.get('fps', 0):.1f}")
        self.card_detection_time.set_value(f"{perf.get('detection_time_ms', 0):.1f}")
        self.card_cpu.set_value(f"{perf.get('cpu_usage_percent', 0):.1f}")
        self.card_memory.set_value(f"{perf.get('memory_usage_mb', 0):.0f}")

        # Color code FPS
        fps = perf.get('fps', 0)
        if fps >= 20:
            self.card_fps.set_color("#44ff44")
        elif fps >= 10:
            self.card_fps.set_color("#ffaa44")
        else:
            self.card_fps.set_color("#ff4444")

    def update_zones(self, zones_data: Dict):
        """Update zone statistics."""
        self.card_total_zones.set_value(str(zones_data.get("total_zones", 0)))
        self.card_enabled_zones.set_value(str(zones_data.get("enabled_zones", 0)))

        zone_types = zones_data.get("zone_types_count", {})
        self.card_critical_zones.set_value(str(zone_types.get("critical", 0)))

    def update_system_status(self, status: str, color: str = "#44ff44"):
        """Update system status."""
        self.card_status.set_value(status)
        self.card_status.set_color(color)


# Test/Example usage
if __name__ == "__main__":
    from PyQt6.QtWidgets import QApplication
    import sys

    app = QApplication(sys.argv)

    widget = StatisticsWidget()
    widget.setWindowTitle("Statistics Test")
    widget.resize(1000, 700)

    # Test data
    test_stats = {
        "total_events": 125,
        "critical_events": 5,
        "person_events": 100,
        "component_events": 25,
        "relay_triggered_count": 5
    }

    test_perf = {
        "fps": 25.5,
        "detection_time_ms": 45.2,
        "cpu_usage_percent": 65.3,
        "memory_usage_mb": 512
    }

    test_zones = {
        "total_zones": 8,
        "enabled_zones": 6,
        "zone_types_count": {
            "critical": 2,
            "danger": 3,
            "warning": 2,
            "safe": 1
        }
    }

    widget.update_statistics(test_stats)
    widget.update_performance(test_perf)
    widget.update_zones(test_zones)
    widget.update_system_status("RUNNING", "#44ff44")

    widget.show()

    sys.exit(app.exec())
