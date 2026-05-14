"""Polaczenie z baza SQLite + operacje CRUD."""

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
from contextlib import contextmanager
from typing import Generator
import logging

from .models import Base, Event, Detection, SystemLog, SystemStatistics
from backend.config import config

logger = logging.getLogger(__name__)


class Database:
    """Database manager for the vision system."""

    def __init__(self, database_url: str = None):
        """Initialize database connection."""
        self.database_url = database_url or config.database.database_url

        # Create engine
        if self.database_url.startswith("sqlite"):
            # SQLite-specific settings
            self.engine = create_engine(
                self.database_url,
                connect_args={"check_same_thread": False},
                poolclass=StaticPool,
                echo=config.debug,
            )
            # Enable foreign keys for SQLite
            event.listen(self.engine, "connect", lambda c, _: c.execute("PRAGMA foreign_keys=ON"))
        else:
            self.engine = create_engine(self.database_url, echo=config.debug)

        # Create session factory
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)

        logger.info(f"Database initialized: {self.database_url}")

    def create_tables(self):
        """Create all database tables."""
        Base.metadata.create_all(bind=self.engine)
        logger.info("Database tables created successfully")

    def drop_tables(self):
        """Drop all database tables (use with caution!)."""
        Base.metadata.drop_all(bind=self.engine)
        logger.warning("All database tables dropped")

    @contextmanager
    def get_session(self) -> Generator[Session, None, None]:
        """Get a database session with automatic cleanup."""
        session = self.SessionLocal()
        try:
            yield session
        except Exception as e:
            session.rollback()
            logger.error(f"Database session error: {e}")
            raise
        finally:
            session.close()

    def get_session_dependency(self) -> Generator[Session, None, None]:
        """FastAPI dependency for database sessions."""
        session = self.SessionLocal()
        try:
            yield session
        finally:
            session.close()

    # --- CRUD Operations ---

    def create_event(
        self,
        event_type: str,
        severity: str,
        zone_name: str,
        **kwargs
    ) -> Event:
        """Create a new event in the database."""
        with self.get_session() as session:
            event = Event(
                event_type=event_type,
                severity=severity,
                zone_name=zone_name,
                **kwargs
            )
            session.add(event)
            session.commit()
            session.refresh(event)
            logger.info(f"Event created: {event}")
            return event

    def create_detection(
        self,
        class_name: str,
        class_id: int,
        confidence: float,
        bbox: tuple,
        event_id: int = None,
        **kwargs
    ) -> Detection:
        """Create a new detection in the database."""
        with self.get_session() as session:
            detection = Detection(
                class_name=class_name,
                class_id=class_id,
                confidence=confidence,
                bbox_x1=bbox[0],
                bbox_y1=bbox[1],
                bbox_x2=bbox[2],
                bbox_y2=bbox[3],
                event_id=event_id,
                **kwargs
            )
            session.add(detection)
            session.commit()
            session.refresh(detection)
            return detection

    def create_system_log(
        self,
        level: str,
        module: str,
        message: str,
        metadata: dict = None
    ) -> SystemLog:
        """Create a system log entry."""
        with self.get_session() as session:
            log = SystemLog(
                level=level,
                module=module,
                message=message,
                metadata=metadata
            )
            session.add(log)
            session.commit()
            session.refresh(log)
            return log

    def create_statistics(self, **kwargs) -> SystemStatistics:
        """Create a system statistics entry."""
        with self.get_session() as session:
            stats = SystemStatistics(**kwargs)
            session.add(stats)
            session.commit()
            session.refresh(stats)
            return stats

    def get_events(
        self,
        limit: int = 100,
        offset: int = 0,
        event_type: str = None,
        zone_name: str = None
    ) -> list[Event]:
        """Retrieve events from the database."""
        with self.get_session() as session:
            query = session.query(Event)

            if event_type:
                query = query.filter(Event.event_type == event_type)
            if zone_name:
                query = query.filter(Event.zone_name == zone_name)

            events = query.order_by(Event.timestamp.desc()).offset(offset).limit(limit).all()
            return events

    def get_statistics(
        self,
        limit: int = 100,
        offset: int = 0
    ) -> list[SystemStatistics]:
        """Retrieve system statistics."""
        with self.get_session() as session:
            stats = (
                session.query(SystemStatistics)
                .order_by(SystemStatistics.timestamp.desc())
                .offset(offset)
                .limit(limit)
                .all()
            )
            return stats

    def cleanup_old_events(self, days: int = None):
        """Remove events older than specified days."""
        from datetime import datetime, timedelta

        days = days or config.database.event_retention_days
        cutoff_date = datetime.utcnow() - timedelta(days=days)

        with self.get_session() as session:
            deleted = session.query(Event).filter(Event.timestamp < cutoff_date).delete()
            session.commit()
            logger.info(f"Cleaned up {deleted} old events (older than {days} days)")


# Global database instance
db = Database()


def init_database():
    """Initialize the database (create tables)."""
    db.create_tables()


def get_database() -> Database:
    """Get the global database instance."""
    return db


# Example usage
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    # Initialize database
    print("Initializing database...")
    init_database()

    # Create test event
    print("\nCreating test event...")
    event = db.create_event(
        event_type="person_in_danger_zone",
        severity="high",
        zone_name="Zone_1",
        num_persons=1,
        relay_triggered=True,
        description="Test event"
    )
    print(f"Created: {event}")

    # Create test detection
    print("\nCreating test detection...")
    detection = db.create_detection(
        class_name="person",
        class_id=0,
        confidence=0.95,
        bbox=(100, 100, 200, 300),
        event_id=event.id,
        in_danger_zone=True
    )
    print(f"Created: {detection}")

    # Retrieve events
    print("\nRetrieving events...")
    events = db.get_events(limit=5)
    for e in events:
        print(f"  - {e}")

    print("\nDatabase test completed!")
