"""Widget edytora stref - rysowanie i konfiguracja wielokatow."""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QComboBox, QLineEdit, QTextEdit, QListWidget, QGroupBox,
    QMessageBox, QFileDialog, QCheckBox, QSplitter
)
from PyQt6.QtCore import Qt, QPoint, pyqtSignal
from PyQt6.QtGui import (
    QPainter, QPen, QBrush, QColor, QImage, QPixmap,
    QMouseEvent, QPaintEvent
)
from typing import List, Tuple, Optional, Dict
import json
import logging

logger = logging.getLogger(__name__)


# Zone type definitions (matching backend)
class ZoneType:
    CRITICAL = "critical"
    DANGER = "danger"
    WARNING = "warning"
    SAFE = "safe"

    @staticmethod
    def get_color(zone_type: str) -> QColor:
        """Get Qt color for zone type."""
        colors = {
            ZoneType.CRITICAL: QColor(255, 0, 0, 100),      # Red with alpha
            ZoneType.DANGER: QColor(255, 140, 0, 100),      # Orange
            ZoneType.WARNING: QColor(255, 255, 0, 100),     # Yellow
            ZoneType.SAFE: QColor(0, 255, 0, 100),          # Green
        }
        return colors.get(zone_type, QColor(128, 128, 128, 100))

    @staticmethod
    def get_all_types() -> List[str]:
        return [ZoneType.CRITICAL, ZoneType.DANGER, ZoneType.WARNING, ZoneType.SAFE]


class Zone:
    """Represents a zone with polygon and properties."""

    def __init__(
        self,
        name: str,
        polygon: List[Tuple[int, int]],
        zone_type: str = ZoneType.DANGER,
        enabled: bool = True,
        description: str = ""
    ):
        self.name = name
        self.polygon = polygon
        self.zone_type = zone_type
        self.enabled = enabled
        self.description = description

    @property
    def color(self) -> QColor:
        return ZoneType.get_color(self.zone_type)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "polygon": self.polygon,
            "zone_type": self.zone_type,
            "enabled": self.enabled,
            "description": self.description
        }

    @classmethod
    def from_dict(cls, data: dict):
        return cls(
            name=data["name"],
            polygon=[tuple(p) if isinstance(p, list) else p for p in data["polygon"]],
            zone_type=data.get("zone_type", ZoneType.DANGER),
            enabled=data.get("enabled", True),
            description=data.get("description", "")
        )


class ZoneDrawingCanvas(QWidget):
    """
    Interactive canvas for drawing and editing zones on camera feed.
    """

    zone_selected = pyqtSignal(str)  # Emits zone name when selected
    zones_changed = pyqtSignal()     # Emits when zones are modified

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(640, 480)
        self.setMouseTracking(True)

        # Background image (camera frame)
        self.background_image: Optional[QImage] = None

        # Zones data
        self.zones: List[Zone] = []

        # Drawing state
        self.drawing_mode = False
        self.current_polygon: List[Tuple[int, int]] = []
        self.selected_zone: Optional[Zone] = None
        self.dragging_point_index: Optional[int] = None
        self.hover_point_index: Optional[int] = None

        # Drawing settings
        self.point_radius = 5
        self.line_width = 2

    def set_background_image(self, image: QImage):
        """Set background image (camera frame)."""
        self.background_image = image
        self.update()

    def set_zones(self, zones: List[Zone]):
        """Set zones to display."""
        self.zones = zones
        self.update()

    def start_drawing(self):
        """Start drawing a new zone."""
        self.drawing_mode = True
        self.current_polygon = []
        self.selected_zone = None
        self.update()

    def finish_drawing(self) -> Optional[List[Tuple[int, int]]]:
        """Finish drawing and return polygon."""
        self.drawing_mode = False

        if len(self.current_polygon) >= 3:
            polygon = self.current_polygon.copy()
            self.current_polygon = []
            self.update()
            return polygon
        else:
            self.current_polygon = []
            self.update()
            return None

    def cancel_drawing(self):
        """Cancel current drawing."""
        self.drawing_mode = False
        self.current_polygon = []
        self.update()

    def select_zone(self, zone_name: str):
        """Select a zone for editing."""
        for zone in self.zones:
            if zone.name == zone_name:
                self.selected_zone = zone
                self.update()
                return
        self.selected_zone = None
        self.update()

    def delete_selected_zone(self):
        """Delete currently selected zone."""
        if self.selected_zone:
            self.zones.remove(self.selected_zone)
            self.selected_zone = None
            self.zones_changed.emit()
            self.update()

    def paintEvent(self, event: QPaintEvent):
        """Paint the canvas."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Draw background image
        if self.background_image:
            scaled_image = self.background_image.scaled(
                self.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            x = (self.width() - scaled_image.width()) // 2
            y = (self.height() - scaled_image.height()) // 2
            painter.drawImage(x, y, scaled_image)
        else:
            # Draw placeholder
            painter.fillRect(self.rect(), QColor(50, 50, 50))
            painter.setPen(QColor(150, 150, 150))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "No camera feed")

        # Draw existing zones
        for zone in self.zones:
            self._draw_zone(painter, zone, zone == self.selected_zone)

        # Draw current drawing polygon
        if self.drawing_mode and len(self.current_polygon) > 0:
            self._draw_current_polygon(painter)

    def _draw_zone(self, painter: QPainter, zone: Zone, is_selected: bool):
        """Draw a zone polygon."""
        if len(zone.polygon) < 3:
            return

        # Set colors based on zone type
        fill_color = zone.color
        line_color = QColor(fill_color)
        line_color.setAlpha(255)

        # Highlight selected zone
        if is_selected:
            line_color = QColor(255, 255, 255)
            line_width = 3
        else:
            line_width = self.line_width

        # Draw filled polygon
        painter.setBrush(QBrush(fill_color))
        painter.setPen(Qt.PenStyle.NoPen)
        points = [QPoint(x, y) for x, y in zone.polygon]
        painter.drawPolygon(points)

        # Draw outline
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(line_color, line_width))
        painter.drawPolygon(points)

        # Draw vertices (if selected)
        if is_selected:
            for i, (x, y) in enumerate(zone.polygon):
                # Highlight hovered point
                if i == self.hover_point_index:
                    painter.setBrush(QBrush(QColor(255, 255, 0)))
                else:
                    painter.setBrush(QBrush(QColor(255, 255, 255)))

                painter.setPen(QPen(QColor(0, 0, 0), 1))
                painter.drawEllipse(QPoint(x, y), self.point_radius, self.point_radius)

        # Draw label
        if len(zone.polygon) > 0:
            # Calculate centroid
            cx = sum(p[0] for p in zone.polygon) // len(zone.polygon)
            cy = sum(p[1] for p in zone.polygon) // len(zone.polygon)

            # Draw label
            label = f"{zone.name} [{zone.zone_type.upper()}]"
            if not zone.enabled:
                label += " (DISABLED)"

            painter.setPen(QColor(255, 255, 255))
            painter.drawText(QPoint(cx - 50, cy), label)

    def _draw_current_polygon(self, painter: QPainter):
        """Draw the polygon being drawn."""
        color = QColor(255, 255, 255, 150)

        # Draw lines between points
        if len(self.current_polygon) > 1:
            painter.setPen(QPen(color, 2, Qt.PenStyle.DashLine))
            for i in range(len(self.current_polygon) - 1):
                p1 = QPoint(*self.current_polygon[i])
                p2 = QPoint(*self.current_polygon[i + 1])
                painter.drawLine(p1, p2)

        # Draw vertices
        painter.setBrush(QBrush(color))
        painter.setPen(QPen(QColor(0, 0, 0), 1))
        for x, y in self.current_polygon:
            painter.drawEllipse(QPoint(x, y), self.point_radius, self.point_radius)

    def mousePressEvent(self, event: QMouseEvent):
        """Handle mouse press."""
        pos = (event.pos().x(), event.pos().y())

        if self.drawing_mode:
            # Add point to current polygon
            self.current_polygon.append(pos)
            self.update()

        elif self.selected_zone:
            # Check if clicking on a vertex to drag
            for i, (x, y) in enumerate(self.selected_zone.polygon):
                dist = ((pos[0] - x) ** 2 + (pos[1] - y) ** 2) ** 0.5
                if dist <= self.point_radius + 2:
                    self.dragging_point_index = i
                    return

    def mouseMoveEvent(self, event: QMouseEvent):
        """Handle mouse move."""
        pos = (event.pos().x(), event.pos().y())

        if self.dragging_point_index is not None and self.selected_zone:
            # Update dragged point position
            self.selected_zone.polygon[self.dragging_point_index] = pos
            self.zones_changed.emit()
            self.update()

        elif self.selected_zone:
            # Check if hovering over a vertex
            self.hover_point_index = None
            for i, (x, y) in enumerate(self.selected_zone.polygon):
                dist = ((pos[0] - x) ** 2 + (pos[1] - y) ** 2) ** 0.5
                if dist <= self.point_radius + 2:
                    self.hover_point_index = i
                    break
            self.update()

    def mouseReleaseEvent(self, event: QMouseEvent):
        """Handle mouse release."""
        self.dragging_point_index = None


class ZoneConfigWidget(QWidget):
    """
    Complete zone configuration widget with drawing canvas and controls.
    """

    zones_updated = pyqtSignal(list)  # Emits updated zones list

    def __init__(self, parent=None):
        super().__init__(parent)
        self.zones: List[Zone] = []
        self.zone_counter = 1

        self.init_ui()

    def init_ui(self):
        """Initialize UI."""
        layout = QVBoxLayout(self)

        # Split: Canvas | Controls
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left: Drawing canvas
        self.canvas = ZoneDrawingCanvas()
        self.canvas.zones_changed.connect(self.on_zones_changed)
        self.canvas.zone_selected.connect(self.on_zone_selected)
        splitter.addWidget(self.canvas)

        # Right: Controls
        controls_widget = self._create_controls()
        splitter.addWidget(controls_widget)

        splitter.setStretchFactor(0, 3)  # Canvas gets more space
        splitter.setStretchFactor(1, 1)

        layout.addWidget(splitter)

    def _create_controls(self) -> QWidget:
        """Create control panel."""
        widget = QWidget()
        layout = QVBoxLayout(widget)

        # Drawing controls
        draw_group = QGroupBox("Drawing")
        draw_layout = QVBoxLayout()

        self.btn_new_zone = QPushButton("Draw New Zone")
        self.btn_new_zone.clicked.connect(self.start_drawing_zone)
        draw_layout.addWidget(self.btn_new_zone)

        self.btn_finish_zone = QPushButton("Finish Drawing")
        self.btn_finish_zone.clicked.connect(self.finish_drawing_zone)
        self.btn_finish_zone.setEnabled(False)
        draw_layout.addWidget(self.btn_finish_zone)

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.clicked.connect(self.cancel_drawing)
        self.btn_cancel.setEnabled(False)
        draw_layout.addWidget(self.btn_cancel)

        draw_group.setLayout(draw_layout)
        layout.addWidget(draw_group)

        # Zone properties
        props_group = QGroupBox("Zone Properties")
        props_layout = QVBoxLayout()

        # Name
        props_layout.addWidget(QLabel("Name:"))
        self.input_name = QLineEdit()
        self.input_name.setText(f"Zone_{self.zone_counter}")
        props_layout.addWidget(self.input_name)

        # Type
        props_layout.addWidget(QLabel("Type:"))
        self.combo_type = QComboBox()
        for zone_type in ZoneType.get_all_types():
            self.combo_type.addItem(zone_type.capitalize(), zone_type)
        self.combo_type.setCurrentIndex(1)  # Default to DANGER
        props_layout.addWidget(self.combo_type)

        # Enabled
        self.check_enabled = QCheckBox("Enabled")
        self.check_enabled.setChecked(True)
        props_layout.addWidget(self.check_enabled)

        # Description
        props_layout.addWidget(QLabel("Description:"))
        self.input_description = QTextEdit()
        self.input_description.setMaximumHeight(60)
        props_layout.addWidget(self.input_description)

        props_group.setLayout(props_layout)
        layout.addWidget(props_group)

        # Zone list
        list_group = QGroupBox("Zones")
        list_layout = QVBoxLayout()

        self.zone_list = QListWidget()
        self.zone_list.itemClicked.connect(self.on_list_item_clicked)
        list_layout.addWidget(self.zone_list)

        # Zone actions
        btn_layout = QHBoxLayout()
        self.btn_delete = QPushButton("Delete")
        self.btn_delete.clicked.connect(self.delete_selected_zone)
        btn_layout.addWidget(self.btn_delete)

        self.btn_update = QPushButton("Update")
        self.btn_update.clicked.connect(self.update_selected_zone)
        btn_layout.addWidget(self.btn_update)

        list_layout.addLayout(btn_layout)
        list_group.setLayout(list_layout)
        layout.addWidget(list_group)

        # File operations
        file_group = QGroupBox("File")
        file_layout = QVBoxLayout()

        self.btn_save = QPushButton("Save Zones")
        self.btn_save.clicked.connect(self.save_zones_to_file)
        file_layout.addWidget(self.btn_save)

        self.btn_load = QPushButton("Load Zones")
        self.btn_load.clicked.connect(self.load_zones_from_file)
        file_layout.addWidget(self.btn_load)

        file_group.setLayout(file_layout)
        layout.addWidget(file_group)

        layout.addStretch()

        return widget

    def start_drawing_zone(self):
        """Start drawing a new zone."""
        self.canvas.start_drawing()
        self.btn_new_zone.setEnabled(False)
        self.btn_finish_zone.setEnabled(True)
        self.btn_cancel.setEnabled(True)

        # Generate new name
        self.input_name.setText(f"Zone_{self.zone_counter}")

    def finish_drawing_zone(self):
        """Finish drawing and create zone."""
        polygon = self.canvas.finish_drawing()

        if polygon and len(polygon) >= 3:
            # Create new zone
            new_zone = Zone(
                name=self.input_name.text() or f"Zone_{self.zone_counter}",
                polygon=polygon,
                zone_type=self.combo_type.currentData(),
                enabled=self.check_enabled.isChecked(),
                description=self.input_description.toPlainText()
            )

            self.zones.append(new_zone)
            self.zone_counter += 1

            # Update UI
            self.canvas.set_zones(self.zones)
            self.refresh_zone_list()
            self.zones_updated.emit(self.zones)

            # Reset for next zone
            self.input_name.setText(f"Zone_{self.zone_counter}")
            self.input_description.clear()
        else:
            QMessageBox.warning(self, "Invalid Polygon", "Please draw at least 3 points")

        self.btn_new_zone.setEnabled(True)
        self.btn_finish_zone.setEnabled(False)
        self.btn_cancel.setEnabled(False)

    def cancel_drawing(self):
        """Cancel drawing."""
        self.canvas.cancel_drawing()
        self.btn_new_zone.setEnabled(True)
        self.btn_finish_zone.setEnabled(False)
        self.btn_cancel.setEnabled(False)

    def on_list_item_clicked(self, item):
        """Handle zone list item click."""
        zone_name = item.text().split()[0]  # Get zone name (first word)
        self.canvas.select_zone(zone_name)

        # Load zone properties to inputs
        for zone in self.zones:
            if zone.name == zone_name:
                self.input_name.setText(zone.name)
                index = self.combo_type.findData(zone.zone_type)
                self.combo_type.setCurrentIndex(index)
                self.check_enabled.setChecked(zone.enabled)
                self.input_description.setPlainText(zone.description)
                break

    def delete_selected_zone(self):
        """Delete selected zone."""
        if self.canvas.selected_zone:
            reply = QMessageBox.question(
                self, "Delete Zone",
                f"Delete zone '{self.canvas.selected_zone.name}'?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )

            if reply == QMessageBox.StandardButton.Yes:
                self.zones.remove(self.canvas.selected_zone)
                self.canvas.selected_zone = None
                self.canvas.set_zones(self.zones)
                self.refresh_zone_list()
                self.zones_updated.emit(self.zones)

    def update_selected_zone(self):
        """Update selected zone properties."""
        if self.canvas.selected_zone:
            self.canvas.selected_zone.name = self.input_name.text()
            self.canvas.selected_zone.zone_type = self.combo_type.currentData()
            self.canvas.selected_zone.enabled = self.check_enabled.isChecked()
            self.canvas.selected_zone.description = self.input_description.toPlainText()

            self.canvas.update()
            self.refresh_zone_list()
            self.zones_updated.emit(self.zones)

    def on_zones_changed(self):
        """Handle zones changed (e.g., from dragging)."""
        self.zones_updated.emit(self.zones)

    def on_zone_selected(self, zone_name: str):
        """Handle zone selected."""
        pass

    def refresh_zone_list(self):
        """Refresh zone list widget."""
        self.zone_list.clear()
        for zone in self.zones:
            status = "" if zone.enabled else ""
            self.zone_list.addItem(f"{zone.name} [{zone.zone_type}] {status}")

    def save_zones_to_file(self):
        """Save zones to JSON file."""
        filepath, _ = QFileDialog.getSaveFileName(
            self, "Save Zones", "", "JSON Files (*.json)"
        )

        if filepath:
            try:
                zones_data = [z.to_dict() for z in self.zones]
                with open(filepath, 'w') as f:
                    json.dump(zones_data, f, indent=2)
                QMessageBox.information(self, "Success", f"Zones saved to {filepath}")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to save: {e}")

    def load_zones_from_file(self):
        """Load zones from JSON file."""
        filepath, _ = QFileDialog.getOpenFileName(
            self, "Load Zones", "", "JSON Files (*.json)"
        )

        if filepath:
            try:
                with open(filepath, 'r') as f:
                    zones_data = json.load(f)

                self.zones = [Zone.from_dict(z) for z in zones_data]
                self.canvas.set_zones(self.zones)
                self.refresh_zone_list()
                self.zones_updated.emit(self.zones)

                QMessageBox.information(self, "Success", f"Loaded {len(self.zones)} zones")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to load: {e}")

    def set_background_image(self, image: QImage):
        """Set background image for canvas."""
        self.canvas.set_background_image(image)

    def get_zones(self) -> List[Dict]:
        """Get zones as dictionary list."""
        return [z.to_dict() for z in self.zones]

    def set_zones(self, zones_data: List[Dict]):
        """Set zones from dictionary list."""
        self.zones = [Zone.from_dict(z) for z in zones_data]
        self.canvas.set_zones(self.zones)
        self.refresh_zone_list()


# Test/Example usage
if __name__ == "__main__":
    from PyQt6.QtWidgets import QApplication
    import sys

    app = QApplication(sys.argv)

    widget = ZoneConfigWidget()
    widget.setWindowTitle("Zone Configuration Editor")
    widget.resize(1200, 700)
    widget.show()

    sys.exit(app.exec())
