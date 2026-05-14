"""Modele SQLAlchemy (events, detections, system_logs, system_statistics)."""

from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship, declarative_base
from datetime import datetime
from typing import Optional, Dict, Any

Base = declarative_base()


class Event(Base):
    """
    Represents a safety event (person in danger zone).
    """
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    # Event type
    event_type = Column(String(50), nullable=False, index=True)  # e.g., "person_in_danger_zone"
    severity = Column(String(20), nullable=False)  # "low", "medium", "high", "critical"

    # Zone information
    zone_name = Column(String(100), nullable=False, index=True)
    zone_polygon = Column(JSON, nullable=True)  # Store polygon coordinates

    # Detection information
    num_persons = Column(Integer, default=0)
    num_components = Column(Integer, default=0)

    # Actions taken
    relay_triggered = Column(Boolean, default=False)
    buzzer_triggered = Column(Boolean, default=False)
    notification_sent = Column(Boolean, default=False)

    # Additional data
    frame_path = Column(String(500), nullable=True)  # Path to saved frame image
    metadata = Column(JSON, nullable=True)  # Additional event metadata

    # Description
    description = Column(Text, nullable=True)

    # Relationships
    detections = relationship("Detection", back_populates="event", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Event(id={self.id}, type={self.event_type}, zone={self.zone_name}, time={self.timestamp})>"

    def to_dict(self) -> Dict[str, Any]:
        """Convert event to dictionary."""
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "event_type": self.event_type,
            "severity": self.severity,
            "zone_name": self.zone_name,
            "zone_polygon": self.zone_polygon,
            "num_persons": self.num_persons,
            "num_components": self.num_components,
            "relay_triggered": self.relay_triggered,
            "buzzer_triggered": self.buzzer_triggered,
            "notification_sent": self.notification_sent,
            "frame_path": self.frame_path,
            "metadata": self.metadata,
            "description": self.description,
        }


class Detection(Base):
    """
    Represents a single object detection (person or component).
    """
    __tablename__ = "detections"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    # Associated event
    event_id = Column(Integer, ForeignKey("events.id"), nullable=True, index=True)
    event = relationship("Event", back_populates="detections")

    # Detection details
    class_name = Column(String(100), nullable=False, index=True)  # e.g., "person", "screw", "bolt"
    class_id = Column(Integer, nullable=False)
    confidence = Column(Float, nullable=False)

    # Bounding box (normalized or pixel coordinates)
    bbox_x1 = Column(Float, nullable=False)
    bbox_y1 = Column(Float, nullable=False)
    bbox_x2 = Column(Float, nullable=False)
    bbox_y2 = Column(Float, nullable=False)

    # Additional info
    in_danger_zone = Column(Boolean, default=False)
    metadata = Column(JSON, nullable=True)

    def __repr__(self):
        return f"<Detection(id={self.id}, class={self.class_name}, conf={self.confidence:.2f})>"

    def to_dict(self) -> Dict[str, Any]:
        """Convert detection to dictionary."""
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "event_id": self.event_id,
            "class_name": self.class_name,
            "class_id": self.class_id,
            "confidence": self.confidence,
            "bbox": {
                "x1": self.bbox_x1,
                "y1": self.bbox_y1,
                "x2": self.bbox_x2,
                "y2": self.bbox_y2,
            },
            "in_danger_zone": self.in_danger_zone,
            "metadata": self.metadata,
        }


class SystemLog(Base):
    """
    System logs for monitoring and debugging.
    """
    __tablename__ = "system_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    # Log details
    level = Column(String(20), nullable=False, index=True)  # "DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"
    module = Column(String(100), nullable=False, index=True)  # Module that generated the log
    message = Column(Text, nullable=False)

    # Additional context
    metadata = Column(JSON, nullable=True)

    def __repr__(self):
        return f"<SystemLog(id={self.id}, level={self.level}, module={self.module}, time={self.timestamp})>"

    def to_dict(self) -> Dict[str, Any]:
        """Convert log to dictionary."""
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "level": self.level,
            "module": self.module,
            "message": self.message,
            "metadata": self.metadata,
        }


class SystemStatistics(Base):
    """
    System performance statistics (FPS, latency, etc.).
    """
    __tablename__ = "system_statistics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    # Performance metrics
    fps = Column(Float, nullable=True)
    detection_time_ms = Column(Float, nullable=True)
    total_processing_time_ms = Column(Float, nullable=True)

    # System metrics
    cpu_usage_percent = Column(Float, nullable=True)
    memory_usage_mb = Column(Float, nullable=True)
    temperature_celsius = Column(Float, nullable=True)  # For Raspberry Pi

    # Detection statistics
    total_detections = Column(Integer, default=0)
    persons_detected = Column(Integer, default=0)
    components_detected = Column(Integer, default=0)

    # Additional metrics
    metadata = Column(JSON, nullable=True)

    def __repr__(self):
        return f"<SystemStatistics(id={self.id}, fps={self.fps}, time={self.timestamp})>"

    def to_dict(self) -> Dict[str, Any]:
        """Convert statistics to dictionary."""
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "fps": self.fps,
            "detection_time_ms": self.detection_time_ms,
            "total_processing_time_ms": self.total_processing_time_ms,
            "cpu_usage_percent": self.cpu_usage_percent,
            "memory_usage_mb": self.memory_usage_mb,
            "temperature_celsius": self.temperature_celsius,
            "total_detections": self.total_detections,
            "persons_detected": self.persons_detected,
            "components_detected": self.components_detected,
            "metadata": self.metadata,
        }
