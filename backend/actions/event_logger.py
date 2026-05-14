"""Rejestracja zdarzen do bazy + zapis ramek do plikow."""

import cv2
import logging
from pathlib import Path
from datetime import datetime
from typing import List, Optional, Dict, Any
import json

from backend.database.database import db
from backend.database.models import Event, Detection as DBDetection
from backend.detection.yolo_detector import Detection
from backend.detection.zone_analyzer import ZoneViolation
from backend.config import config

logger = logging.getLogger(__name__)


class EventLogger:
    """
    Logs safety events to database and saves associated frames.
    """

    def __init__(self, frames_dir: str = "backend/event_frames"):
        """Initialize event logger."""
        self.frames_dir = Path(frames_dir)
        self.frames_dir.mkdir(parents=True, exist_ok=True)

        logger.info(f"EventLogger initialized: frames_dir={self.frames_dir}")

    def _save_frame(self, frame, event_id: int) -> Optional[str]:
        """Save frame image to disk."""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"event_{event_id}_{timestamp}.jpg"
            filepath = self.frames_dir / filename

            # Save frame
            cv2.imwrite(str(filepath), frame)

            logger.debug(f"Saved frame: {filepath}")
            return str(filepath)

        except Exception as e:
            logger.error(f"Failed to save frame: {e}")
            return None

    def log_zone_violation(
        self,
        violation: ZoneViolation,
        frame=None,
        trigger_relay: bool = False,
        trigger_buzzer: bool = False,
        additional_detections: List[Detection] = None,
    ) -> Optional[int]:
        """Log a zone violation event to database."""
        try:
            # Determine severity
            if violation.detection.class_name == "person":
                severity = "critical"
            else:
                severity = "medium"

            # Get zone polygon from config
            zone_polygon = None
            for zone_data in config.zone.default_zones:
                if zone_data["name"] == violation.zone_name:
                    zone_polygon = zone_data["polygon"]
                    break

            # Count detections
            num_persons = 1 if violation.detection.class_name == "person" else 0
            num_components = 0 if violation.detection.class_name == "person" else 1

            if additional_detections:
                for det in additional_detections:
                    if det.class_name == "person":
                        num_persons += 1
                    else:
                        num_components += 1

            # Create event in database
            event = db.create_event(
                event_type=violation.violation_type,
                severity=severity,
                zone_name=violation.zone_name,
                zone_polygon=zone_polygon,
                num_persons=num_persons,
                num_components=num_components,
                relay_triggered=trigger_relay,
                buzzer_triggered=trigger_buzzer,
                description=f"{violation.detection.class_name} detected in {violation.zone_name}",
                metadata={
                    "detection": violation.detection.to_dict(),
                    "timestamp": violation.timestamp,
                }
            )

            logger.info(f"Event logged: ID={event.id}, type={event.event_type}, zone={violation.zone_name}")

            # Save frame if provided
            if frame is not None:
                frame_path = self._save_frame(frame, event.id)
                if frame_path:
                    # Update event with frame path
                    with db.get_session() as session:
                        db_event = session.query(Event).filter(Event.id == event.id).first()
                        if db_event:
                            db_event.frame_path = frame_path
                            session.commit()

            # Log primary detection to database
            self._log_detection(violation.detection, event.id, in_danger_zone=True)

            # Log additional detections
            if additional_detections:
                for det in additional_detections:
                    if det != violation.detection:  # Avoid duplicate
                        self._log_detection(det, event.id, in_danger_zone=False)

            return event.id

        except Exception as e:
            logger.error(f"Failed to log event: {e}", exc_info=True)
            return None

    def _log_detection(
        self,
        detection: Detection,
        event_id: Optional[int] = None,
        in_danger_zone: bool = False
    ):
        """Log a detection to database."""
        try:
            db.create_detection(
                class_name=detection.class_name,
                class_id=detection.class_id,
                confidence=detection.confidence,
                bbox=detection.bbox,
                event_id=event_id,
                in_danger_zone=in_danger_zone,
                metadata=detection.metadata
            )
        except Exception as e:
            logger.error(f"Failed to log detection: {e}")

    def log_system_event(
        self,
        level: str,
        module: str,
        message: str,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """Log a system event."""
        try:
            db.create_system_log(
                level=level,
                module=module,
                message=message,
                metadata=metadata
            )
        except Exception as e:
            logger.error(f"Failed to log system event: {e}")

    def get_recent_events(
        self,
        limit: int = 50,
        event_type: str = None,
        zone_name: str = None
    ) -> List[Event]:
        """Retrieve recent events from database."""
        return db.get_events(limit=limit, event_type=event_type, zone_name=zone_name)

    def get_event_statistics(self) -> Dict[str, Any]:
        """Get event statistics."""
        try:
            with db.get_session() as session:
                total_events = session.query(Event).count()
                critical_events = session.query(Event).filter(Event.severity == "critical").count()
                relay_triggered_count = session.query(Event).filter(Event.relay_triggered == True).count()

                # Get events by type
                person_events = session.query(Event).filter(
                    Event.event_type == "person_in_danger_zone"
                ).count()

                component_events = session.query(Event).filter(
                    Event.event_type == "component_in_zone"
                ).count()

                return {
                    "total_events": total_events,
                    "critical_events": critical_events,
                    "relay_triggered_count": relay_triggered_count,
                    "person_events": person_events,
                    "component_events": component_events,
                }

        except Exception as e:
            logger.error(f"Failed to get statistics: {e}")
            return {}

    def cleanup_old_events(self, days: int = None):
        """Remove old events from database."""
        try:
            db.cleanup_old_events(days=days)
        except Exception as e:
            logger.error(f"Failed to cleanup old events: {e}")

    def export_events_to_json(
        self,
        output_path: str,
        limit: int = 100
    ) -> bool:
        """Export events to JSON file."""
        try:
            events = self.get_recent_events(limit=limit)

            # Convert to dictionaries
            events_data = [event.to_dict() for event in events]

            # Write to file
            with open(output_path, 'w') as f:
                json.dump(events_data, f, indent=2, default=str)

            logger.info(f"Exported {len(events_data)} events to {output_path}")
            return True

        except Exception as e:
            logger.error(f"Failed to export events: {e}")
            return False


# Example usage
if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    print("Testing EventLogger...")

    # Initialize database
    from backend.database.database import init_database
    init_database()

    # Create logger
    event_logger = EventLogger()

    # Create test detection
    from backend.detection.zone_analyzer import ZoneViolation
    from backend.config import DangerZone

    test_detection = Detection(
        class_id=0,
        class_name="person",
        confidence=0.95,
        bbox=(100, 100, 200, 300)
    )

    test_zone = DangerZone(
        name="Test_Zone",
        polygon=[(50, 50), (300, 50), (300, 400), (50, 400)]
    )

    test_violation = ZoneViolation(
        zone_name="Test_Zone",
        detection=test_detection,
        timestamp=datetime.now().timestamp()
    )

    # Log event
    print("\nLogging test event...")
    event_id = event_logger.log_zone_violation(
        violation=test_violation,
        trigger_relay=True,
        trigger_buzzer=True
    )

    if event_id:
        print(f"Event logged with ID: {event_id}")

        # Get statistics
        print("\nEvent statistics:")
        stats = event_logger.get_event_statistics()
        for key, value in stats.items():
            print(f"  {key}: {value}")

        # Export events
        print("\nExporting events...")
        event_logger.export_events_to_json("test_events_export.json", limit=10)

    print("\nEventLogger test completed!")
