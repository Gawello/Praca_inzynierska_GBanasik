"""Analiza stref niebezpiecznych - punkt-w-wielokacie (ray casting)."""

import cv2
import numpy as np
import time
import logging
from typing import List, Tuple, Dict, Any, Optional
from dataclasses import dataclass

from backend.config import config, DangerZone, ZoneType
from backend.detection.yolo_detector import Detection

logger = logging.getLogger(__name__)


@dataclass
class ZoneViolation:
    """Represents a zone violation event."""

    zone: DangerZone
    detection: Detection
    timestamp: float
    violation_type: str = "person_in_zone"  # or "component_in_zone"

    @property
    def zone_name(self) -> str:
        """Get zone name."""
        return self.zone.name

    @property
    def should_trigger_relay(self) -> bool:
        """Check if this violation should trigger relay."""
        return self.zone.should_trigger_relay()

    @property
    def should_trigger_alarm(self) -> bool:
        """Check if this violation should trigger alarm."""
        return self.zone.should_trigger_alarm()

    @property
    def should_log(self) -> bool:
        """Check if this violation should be logged."""
        return self.zone.should_log_event()

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "zone_name": self.zone_name,
            "zone_type": self.zone.zone_type,
            "detection": self.detection.to_dict(),
            "timestamp": self.timestamp,
            "violation_type": self.violation_type,
            "should_trigger_relay": self.should_trigger_relay,
            "should_trigger_alarm": self.should_trigger_alarm,
            "should_log": self.should_log,
        }


class ZoneAnalyzer:
    """
    Analyzes detections relative to defined danger zones.
    Checks if objects intersect with danger zones.
    """

    def __init__(self, zones: List[DangerZone] = None):
        """Initialize zone analyzer."""
        self.zones: List[DangerZone] = zones or []

        # Load default zones from config if none provided
        if not self.zones:
            self._load_default_zones()

        # Cooldown tracking (prevent spam alerts)
        self.last_violation_time: Dict[str, float] = {}
        self.cooldown_seconds = config.zone.alert_cooldown_seconds

        logger.info(f"ZoneAnalyzer initialized with {len(self.zones)} zones")

    def _load_default_zones(self):
        """Load default zones from configuration."""
        for zone_data in config.zone.default_zones:
            zone = DangerZone.from_dict(zone_data)
            self.zones.append(zone)
        logger.debug(f"Loaded {len(self.zones)} default zones")

    def add_zone(self, zone: DangerZone):
        """Add a new danger zone."""
        self.zones.append(zone)
        logger.info(f"Added zone: {zone.name}")

    def remove_zone(self, zone_name: str) -> bool:
        """Remove a zone by name."""
        initial_count = len(self.zones)
        self.zones = [z for z in self.zones if z.name != zone_name]

        if len(self.zones) < initial_count:
            logger.info(f"Removed zone: {zone_name}")
            return True
        return False

    def get_zone(self, zone_name: str) -> Optional[DangerZone]:
        """Get zone by name."""
        for zone in self.zones:
            if zone.name == zone_name:
                return zone
        return None

    def enable_zone(self, zone_name: str):
        """Enable a zone."""
        zone = self.get_zone(zone_name)
        if zone:
            zone.enabled = True
            logger.info(f"Enabled zone: {zone_name}")

    def disable_zone(self, zone_name: str):
        """Disable a zone."""
        zone = self.get_zone(zone_name)
        if zone:
            zone.enabled = False
            logger.info(f"Disabled zone: {zone_name}")

    @staticmethod
    def point_in_polygon(point: Tuple[float, float], polygon: List[Tuple[int, int]]) -> bool:
        """Check if a point is inside a polygon using ray casting algorithm."""
        x, y = point
        n = len(polygon)
        inside = False

        p1x, p1y = polygon[0]
        for i in range(1, n + 1):
            p2x, p2y = polygon[i % n]
            if y > min(p1y, p2y):
                if y <= max(p1y, p2y):
                    if x <= max(p1x, p2x):
                        if p1y != p2y:
                            xinters = (y - p1y) * (p2x - p1x) / (p2y - p1y) + p1x
                        if p1x == p2x or x <= xinters:
                            inside = not inside
            p1x, p1y = p2x, p2y

        return inside

    @staticmethod
    def bbox_intersects_polygon(
        bbox: Tuple[float, float, float, float],
        polygon: List[Tuple[int, int]]
    ) -> bool:
        """Check if a bounding box intersects with a polygon."""
        x1, y1, x2, y2 = bbox

        # Check if any corner of bbox is inside polygon
        corners = [
            (x1, y1),  # Top-left
            (x2, y1),  # Top-right
            (x1, y2),  # Bottom-left
            (x2, y2),  # Bottom-right
        ]

        for corner in corners:
            if ZoneAnalyzer.point_in_polygon(corner, polygon):
                return True

        # Check if center is inside
        center = ((x1 + x2) / 2, (y1 + y2) / 2)
        if ZoneAnalyzer.point_in_polygon(center, polygon):
            return True

        # Could add more sophisticated checks here (edge intersections)
        # For now, this is sufficient for most cases

        return False

    def check_detection(self, detection: Detection, zone: DangerZone) -> bool:
        """Check if a detection intersects with a zone."""
        if not zone.enabled:
            return False

        # Skip check if zone is SAFE type (ignore detections)
        if zone.should_ignore_detections():
            return False

        return self.bbox_intersects_polygon(detection.bbox, zone.polygon)

    def analyze(self, detections: List[Detection]) -> List[ZoneViolation]:
        """Analyze detections for zone violations."""
        violations = []
        current_time = time.time()

        for zone in self.zones:
            if not zone.enabled or zone.should_ignore_detections():
                continue

            for detection in detections:
                if self.check_detection(detection, zone):
                    # Check cooldown
                    violation_key = f"{zone.name}_{detection.class_name}"
                    last_time = self.last_violation_time.get(violation_key, 0)

                    if current_time - last_time >= self.cooldown_seconds:
                        violation = ZoneViolation(
                            zone=zone,
                            detection=detection,
                            timestamp=current_time,
                            violation_type=(
                                "person_in_zone" if detection.class_name == "person"
                                else "component_in_zone"
                            )
                        )
                        violations.append(violation)

                        # Update cooldown
                        self.last_violation_time[violation_key] = current_time

                        # Log with appropriate level based on zone type
                        log_level = logging.CRITICAL if zone.zone_type == ZoneType.CRITICAL else logging.WARNING
                        logger.log(
                            log_level,
                            f"Zone violation [{zone.zone_type.upper()}]: {zone.name} - "
                            f"{detection.class_name} (conf: {detection.confidence:.2f})"
                        )

        return violations

    def draw_zones(
        self,
        frame: np.ndarray,
        thickness: int = 2,
        fill_alpha: float = 0.2,
        show_labels: bool = True,
        show_type: bool = True,
    ) -> np.ndarray:
        """Draw zones on frame with color-coding by type."""
        frame_copy = frame.copy()
        overlay = frame.copy()

        for zone in self.zones:
            # Get color from zone type
            zone_color = zone.color

            # Convert polygon to numpy array
            pts = np.array(zone.polygon, dtype=np.int32)
            pts = pts.reshape((-1, 1, 2))

            # Draw filled polygon on overlay
            cv2.fillPoly(overlay, [pts], zone_color)

            # Draw polygon outline (thicker for disabled zones to show dotted effect)
            line_style = cv2.LINE_AA
            cv2.polylines(frame_copy, [pts], isClosed=True, color=zone_color, thickness=thickness, lineType=line_style)

            # Draw X pattern for disabled zones
            if not zone.enabled and len(zone.polygon) >= 3:
                pts_array = np.array(zone.polygon)
                min_x, min_y = pts_array.min(axis=0)
                max_x, max_y = pts_array.max(axis=0)
                cv2.line(frame_copy, (int(min_x), int(min_y)), (int(max_x), int(max_y)), zone_color, thickness)
                cv2.line(frame_copy, (int(max_x), int(min_y)), (int(min_x), int(max_y)), zone_color, thickness)

            # Draw zone label
            if show_labels and len(zone.polygon) > 0:
                # Calculate centroid for label position
                centroid_x = int(np.mean([p[0] for p in zone.polygon]))
                centroid_y = int(np.mean([p[1] for p in zone.polygon]))

                # Create label
                label = zone.name
                if show_type:
                    label += f" [{zone.zone_type.upper()}]"
                if not zone.enabled:
                    label += " (DISABLED)"

                (text_width, text_height), baseline = cv2.getTextSize(
                    label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1
                )

                # Draw label background
                cv2.rectangle(
                    frame_copy,
                    (centroid_x - text_width // 2 - 5, centroid_y - text_height - 5),
                    (centroid_x + text_width // 2 + 5, centroid_y + 5),
                    zone_color,
                    -1
                )

                # Draw label text
                cv2.putText(
                    frame_copy,
                    label,
                    (centroid_x - text_width // 2, centroid_y),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    (255, 255, 255),
                    1
                )

        # Blend overlay with original
        cv2.addWeighted(overlay, fill_alpha, frame_copy, 1 - fill_alpha, 0, frame_copy)

        return frame_copy

    def update_zone(self, zone_name: str, **kwargs) -> bool:
        """Update zone properties."""
        zone = self.get_zone(zone_name)
        if not zone:
            return False

        if "polygon" in kwargs:
            zone.polygon = kwargs["polygon"]
        if "zone_type" in kwargs:
            zone.zone_type = kwargs["zone_type"]
        if "enabled" in kwargs:
            zone.enabled = kwargs["enabled"]
        if "description" in kwargs:
            zone.description = kwargs["description"]

        logger.info(f"Updated zone: {zone_name}")
        return True

    def save_zones_to_file(self, filepath: str) -> bool:
        """Save zones configuration to JSON file."""
        import json
        try:
            zones_data = [z.to_dict() for z in self.zones]
            with open(filepath, 'w') as f:
                json.dump(zones_data, f, indent=2)
            logger.info(f"Saved {len(self.zones)} zones to {filepath}")
            return True
        except Exception as e:
            logger.error(f"Failed to save zones: {e}")
            return False

    def load_zones_from_file(self, filepath: str) -> bool:
        """Load zones configuration from JSON file."""
        import json
        try:
            with open(filepath, 'r') as f:
                zones_data = json.load(f)

            self.zones = [DangerZone.from_dict(z) for z in zones_data]
            logger.info(f"Loaded {len(self.zones)} zones from {filepath}")
            return True
        except Exception as e:
            logger.error(f"Failed to load zones: {e}")
            return False

    def get_stats(self) -> Dict[str, Any]:
        """Get analyzer statistics."""
        zone_types_count = {}
        for zone_type in ZoneType.get_all_types():
            zone_types_count[zone_type] = sum(1 for z in self.zones if z.zone_type == zone_type)

        return {
            "total_zones": len(self.zones),
            "enabled_zones": sum(1 for z in self.zones if z.enabled),
            "zone_types_count": zone_types_count,
            "cooldown_seconds": self.cooldown_seconds,
            "zones": [z.to_dict() for z in self.zones],
        }


# Example usage
if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    print("Testing ZoneAnalyzer...")

    # Create test zones
    zone1 = DangerZone(
        name="Test_Zone_1",
        polygon=[(100, 100), (400, 100), (400, 300), (100, 300)]
    )

    zone2 = DangerZone(
        name="Test_Zone_2",
        polygon=[(450, 150), (600, 150), (600, 350), (450, 350)]
    )

    # Create analyzer
    analyzer = ZoneAnalyzer(zones=[zone1, zone2])

    print(f"\nAnalyzer stats: {analyzer.get_stats()}\n")

    # Create test frame
    frame = np.zeros((480, 640, 3), dtype=np.uint8)

    # Draw zones
    frame_with_zones = analyzer.draw_zones(frame, color=(0, 0, 255), show_labels=True)

    # Create test detection
    test_detection = Detection(
        class_id=0,
        class_name="person",
        confidence=0.95,
        bbox=(120, 120, 180, 250)  # Inside zone1
    )

    # Test violation detection
    violations = analyzer.analyze([test_detection])

    print(f"Violations detected: {len(violations)}")
    for violation in violations:
        print(f"  - {violation}")

    # Visualize
    cv2.imshow("Zone Test", frame_with_zones)
    cv2.waitKey(3000)
    cv2.destroyAllWindows()

    print("\nZoneAnalyzer test completed!")
