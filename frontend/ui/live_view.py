"""Podglad na zywo z kamery z naniesionymi strefami i detekcjami."""

from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QGroupBox
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QImage, QPixmap, QPainter, QPen, QBrush, QColor, QFont
import cv2
import numpy as np
from typing import Optional, List, Dict
import logging

logger = logging.getLogger(__name__)


class LiveViewWidget(QWidget):
    """
    Widget for displaying live camera feed with detections and zones.
    """

    snapshot_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)

        # Display settings
        self.current_frame: Optional[np.ndarray] = None
        self.show_zones = True
        self.show_detections = True
        self.show_fps = True

        # Data
        self.zones: List[Dict] = []
        self.detections: List[Dict] = []
        self.fps: float = 0.0

        self.init_ui()

    def init_ui(self):
        """Initialize UI."""
        layout = QVBoxLayout(self)

        # Video display
        self.video_label = QLabel()
        self.video_label.setMinimumSize(640, 480)
        self.video_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.video_label.setStyleSheet("QLabel { background-color: #2b2b2b; }")
        self.video_label.setText("No video feed")
        layout.addWidget(self.video_label)

        # Controls
        controls_group = QGroupBox("Display Options")
        controls_layout = QHBoxLayout()

        # Toggles
        self.btn_toggle_zones = QPushButton("Hide Zones")
        self.btn_toggle_zones.setCheckable(True)
        self.btn_toggle_zones.setChecked(False)
        self.btn_toggle_zones.clicked.connect(self.toggle_zones)
        controls_layout.addWidget(self.btn_toggle_zones)

        self.btn_toggle_detections = QPushButton("Hide Detections")
        self.btn_toggle_detections.setCheckable(True)
        self.btn_toggle_detections.setChecked(False)
        self.btn_toggle_detections.clicked.connect(self.toggle_detections)
        controls_layout.addWidget(self.btn_toggle_detections)

        self.btn_toggle_fps = QPushButton("Hide FPS")
        self.btn_toggle_fps.setCheckable(True)
        self.btn_toggle_fps.setChecked(False)
        self.btn_toggle_fps.clicked.connect(self.toggle_fps)
        controls_layout.addWidget(self.btn_toggle_fps)

        # Snapshot
        self.btn_snapshot = QPushButton("Snapshot")
        self.btn_snapshot.clicked.connect(self.snapshot_requested.emit)
        controls_layout.addWidget(self.btn_snapshot)

        controls_layout.addStretch()

        controls_group.setLayout(controls_layout)
        layout.addWidget(controls_group)

        # Info label
        self.info_label = QLabel("Status: Not connected")
        self.info_label.setStyleSheet("QLabel { color: #888; font-size: 10px; }")
        layout.addWidget(self.info_label)

    def set_frame(self, frame: np.ndarray):
        """Set and display a new frame."""
        self.current_frame = frame
        self.update_display()

    def set_zones(self, zones: List[Dict]):
        """Set zones to display."""
        self.zones = zones
        self.update_display()

    def set_detections(self, detections: List[Dict]):
        """Set detections to display."""
        self.detections = detections
        self.update_display()

    def set_fps(self, fps: float):
        """Set FPS value."""
        self.fps = fps
        self.update_display()

    def update_display(self):
        """Update the video display with current frame, zones, and detections."""
        if self.current_frame is None:
            return

        # Copy frame for drawing
        display_frame = self.current_frame.copy()

        # Draw zones
        if self.show_zones and self.zones:
            display_frame = self.draw_zones(display_frame, self.zones)

        # Draw detections
        if self.show_detections and self.detections:
            display_frame = self.draw_detections(display_frame, self.detections)

        # Draw FPS
        if self.show_fps:
            display_frame = self.draw_fps(display_frame, self.fps)

        # Convert to QImage and display
        self.display_cv_image(display_frame)

    def draw_zones(self, frame: np.ndarray, zones: List[Dict]) -> np.ndarray:
        """Draw zones on frame."""
        overlay = frame.copy()

        for zone in zones:
            if not zone.get("enabled", True):
                continue

            polygon = zone.get("polygon", [])
            if len(polygon) < 3:
                continue

            # Get color from zone type
            zone_type = zone.get("zone_type", "danger")
            color = self.get_zone_color(zone_type)

            # Convert to numpy array
            pts = np.array(polygon, dtype=np.int32)

            # Draw filled polygon
            cv2.fillPoly(overlay, [pts], color)

            # Draw outline
            outline_color = tuple(int(c * 1.5) if c * 1.5 < 255 else 255 for c in color)
            cv2.polylines(frame, [pts], True, outline_color, 2)

            # Draw label
            if len(polygon) > 0:
                cx = int(np.mean([p[0] for p in polygon]))
                cy = int(np.mean([p[1] for p in polygon]))

                label = f"{zone['name']} [{zone_type.upper()}]"
                cv2.putText(
                    frame,
                    label,
                    (cx - 60, cy),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    (255, 255, 255),
                    1
                )

        # Blend overlay
        cv2.addWeighted(overlay, 0.3, frame, 0.7, 0, frame)

        return frame

    def draw_detections(self, frame: np.ndarray, detections: List[Dict]) -> np.ndarray:
        """Draw detection bounding boxes on frame."""
        for det in detections:
            bbox = det.get("bbox", {})
            x1 = int(bbox.get("x1", 0))
            y1 = int(bbox.get("y1", 0))
            x2 = int(bbox.get("x2", 0))
            y2 = int(bbox.get("y2", 0))

            class_name = det.get("class_name", "unknown")
            confidence = det.get("confidence", 0.0)
            in_danger = det.get("in_danger_zone", False)

            # Color based on danger status
            if in_danger:
                color = (0, 0, 255)  # Red
            else:
                color = (0, 255, 0)  # Green

            # Draw bounding box
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)

            # Draw label
            label = f"{class_name} {confidence:.2f}"
            (text_width, text_height), baseline = cv2.getTextSize(
                label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1
            )

            # Background for text
            cv2.rectangle(
                frame,
                (x1, y1 - text_height - baseline - 5),
                (x1 + text_width, y1),
                color,
                -1
            )

            # Text
            cv2.putText(
                frame,
                label,
                (x1, y1 - 5),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (255, 255, 255),
                1
            )

        return frame

    def draw_fps(self, frame: np.ndarray, fps: float) -> np.ndarray:
        """Draw FPS counter on frame."""
        text = f"FPS: {fps:.1f}"

        # Background
        (text_width, text_height), baseline = cv2.getTextSize(
            text, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2
        )

        cv2.rectangle(
            frame,
            (10, 10),
            (20 + text_width, 20 + text_height),
            (0, 0, 0),
            -1
        )

        # Text
        cv2.putText(
            frame,
            text,
            (15, 15 + text_height),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2
        )

        return frame

    def display_cv_image(self, cv_image: np.ndarray):
        """Convert OpenCV image to QPixmap and display."""
        # Convert BGR to RGB
        rgb_image = cv2.cvtColor(cv_image, cv2.COLOR_BGR2RGB)

        h, w, ch = rgb_image.shape
        bytes_per_line = ch * w

        # Convert to QImage
        qt_image = QImage(rgb_image.data, w, h, bytes_per_line, QImage.Format.Format_RGB888)

        # Scale to widget size while maintaining aspect ratio
        scaled_pixmap = QPixmap.fromImage(qt_image).scaled(
            self.video_label.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )

        self.video_label.setPixmap(scaled_pixmap)

    @staticmethod
    def get_zone_color(zone_type: str) -> tuple:
        """Get BGR color for zone type."""
        colors = {
            "critical": (0, 0, 255),    # Red
            "danger": (0, 140, 255),    # Orange
            "warning": (0, 255, 255),   # Yellow
            "safe": (0, 255, 0),        # Green
        }
        return colors.get(zone_type, (128, 128, 128))

    def toggle_zones(self, checked: bool):
        """Toggle zone display."""
        self.show_zones = not checked
        self.btn_toggle_zones.setText("Show Zones" if checked else "Hide Zones")
        self.update_display()

    def toggle_detections(self, checked: bool):
        """Toggle detection display."""
        self.show_detections = not checked
        self.btn_toggle_detections.setText("Show Detections" if checked else "Hide Detections")
        self.update_display()

    def toggle_fps(self, checked: bool):
        """Toggle FPS display."""
        self.show_fps = not checked
        self.btn_toggle_fps.setText("Show FPS" if checked else "Hide FPS")
        self.update_display()

    def set_status(self, status: str):
        """Set status message."""
        self.info_label.setText(f"Status: {status}")

    def clear(self):
        """Clear the display."""
        self.current_frame = None
        self.video_label.clear()
        self.video_label.setText("No video feed")


# Test/Example usage
if __name__ == "__main__":
    from PyQt6.QtWidgets import QApplication
    import sys

    app = QApplication(sys.argv)

    widget = LiveViewWidget()
    widget.setWindowTitle("Live View Test")
    widget.resize(800, 600)

    # Create test frame
    test_frame = np.zeros((480, 640, 3), dtype=np.uint8)
    test_frame[:] = (50, 50, 50)

    # Add test zones
    test_zones = [
        {
            "name": "Zone_1",
            "polygon": [[100, 100], [300, 100], [300, 300], [100, 300]],
            "zone_type": "critical",
            "enabled": True
        }
    ]

    # Add test detections
    test_detections = [
        {
            "class_name": "person",
            "confidence": 0.95,
            "bbox": {"x1": 150, "y1": 150, "x2": 250, "y2": 350},
            "in_danger_zone": True
        }
    ]

    widget.set_frame(test_frame)
    widget.set_zones(test_zones)
    widget.set_detections(test_detections)
    widget.set_fps(30.0)

    widget.show()

    sys.exit(app.exec())
