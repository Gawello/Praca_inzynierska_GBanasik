"""Klient REST do komunikacji z backendem."""

import requests
import logging
from typing import List, Dict, Optional, Any
from PyQt6.QtCore import QObject, pyqtSignal, QThread
import json
import time

logger = logging.getLogger(__name__)


class BackendAPIClient(QObject):
    """
    Klient do komunikacji z backendem.
    """

    # Signals
    connected = pyqtSignal()
    disconnected = pyqtSignal()
    error = pyqtSignal(str)
    status_updated = pyqtSignal(dict)

    def __init__(self, base_url: str = "http://localhost:8000"):
        super().__init__()
        self.base_url = base_url.rstrip('/')
        self.session = requests.Session()
        self.session.headers.update({
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        })
        self._connected = False

    @property
    def is_connected(self) -> bool:
        """Check if connected to backend."""
        return self._connected

    def set_base_url(self, url: str):
        """Set backend URL."""
        self.base_url = url.rstrip('/')
        self._connected = False

    def test_connection(self) -> bool:
        """Test connection to backend."""
        try:
            response = self.session.get(f"{self.base_url}/api/health", timeout=5)
            if response.status_code == 200:
                self._connected = True
                self.connected.emit()
                logger.info(f"Connected to backend: {self.base_url}")
                return True
            else:
                self._connected = False
                self.disconnected.emit()
                return False
        except Exception as e:
            logger.error(f"Connection failed: {e}")
            self._connected = False
            self.disconnected.emit()
            self.error.emit(f"Connection failed: {str(e)}")
            return False

    # ==========================================
    # System Status
    # ==========================================

    def get_status(self) -> Optional[Dict]:
        """Get system status."""
        try:
            response = self.session.get(f"{self.base_url}/api/status", timeout=5)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Failed to get status: {e}")
            self.error.emit(f"Failed to get status: {str(e)}")
            return None

    def get_statistics(self) -> Optional[Dict]:
        """Get system statistics."""
        try:
            response = self.session.get(f"{self.base_url}/api/statistics", timeout=5)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Failed to get statistics: {e}")
            return None

    # ==========================================
    # Zone Management
    # ==========================================

    def get_zones(self) -> Optional[Dict]:
        """Get all zones."""
        try:
            response = self.session.get(f"{self.base_url}/api/zones", timeout=5)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Failed to get zones: {e}")
            self.error.emit(f"Failed to get zones: {str(e)}")
            return None

    def get_zone(self, zone_name: str) -> Optional[Dict]:
        """Get specific zone by name."""
        try:
            response = self.session.get(f"{self.base_url}/api/zones/{zone_name}", timeout=5)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Failed to get zone {zone_name}: {e}")
            return None

    def create_zone(self, zone_data: Dict) -> bool:
        """Create new zone."""
        try:
            response = self.session.post(
                f"{self.base_url}/api/zones",
                json=zone_data,
                timeout=5
            )
            response.raise_for_status()
            logger.info(f"Created zone: {zone_data['name']}")
            return True
        except Exception as e:
            logger.error(f"Failed to create zone: {e}")
            self.error.emit(f"Failed to create zone: {str(e)}")
            return False

    def update_zone(self, zone_name: str, zone_data: Dict) -> bool:
        """Update existing zone."""
        try:
            response = self.session.put(
                f"{self.base_url}/api/zones/{zone_name}",
                json=zone_data,
                timeout=5
            )
            response.raise_for_status()
            logger.info(f"Updated zone: {zone_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to update zone: {e}")
            self.error.emit(f"Failed to update zone: {str(e)}")
            return False

    def delete_zone(self, zone_name: str) -> bool:
        """Delete zone."""
        try:
            response = self.session.delete(f"{self.base_url}/api/zones/{zone_name}", timeout=5)
            response.raise_for_status()
            logger.info(f"Deleted zone: {zone_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete zone: {e}")
            self.error.emit(f"Failed to delete zone: {str(e)}")
            return False

    def enable_zone(self, zone_name: str) -> bool:
        """Enable zone."""
        try:
            response = self.session.post(
                f"{self.base_url}/api/zones/{zone_name}/enable",
                timeout=5
            )
            response.raise_for_status()
            logger.info(f"Enabled zone: {zone_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to enable zone: {e}")
            return False

    def disable_zone(self, zone_name: str) -> bool:
        """Disable zone."""
        try:
            response = self.session.post(
                f"{self.base_url}/api/zones/{zone_name}/disable",
                timeout=5
            )
            response.raise_for_status()
            logger.info(f"Disabled zone: {zone_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to disable zone: {e}")
            return False

    def save_zones(self, filepath: str) -> bool:
        """Save zones to file on backend."""
        try:
            response = self.session.post(
                f"{self.base_url}/api/zones/save",
                json={"filepath": filepath},
                timeout=5
            )
            response.raise_for_status()
            logger.info(f"Saved zones to: {filepath}")
            return True
        except Exception as e:
            logger.error(f"Failed to save zones: {e}")
            return False

    def load_zones(self, filepath: str) -> bool:
        """Load zones from file on backend."""
        try:
            response = self.session.post(
                f"{self.base_url}/api/zones/load",
                json={"filepath": filepath},
                timeout=5
            )
            response.raise_for_status()
            logger.info(f"Loaded zones from: {filepath}")
            return True
        except Exception as e:
            logger.error(f"Failed to load zones: {e}")
            return False

    def get_zone_types(self) -> Optional[Dict]:
        """Get available zone types."""
        try:
            response = self.session.get(f"{self.base_url}/api/zones/types/all", timeout=5)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Failed to get zone types: {e}")
            return None

    # ==========================================
    # Events
    # ==========================================

    def get_events(
        self,
        limit: int = 50,
        offset: int = 0,
        event_type: Optional[str] = None,
        zone_name: Optional[str] = None
    ) -> Optional[Dict]:
        """Get events from database."""
        try:
            params = {"limit": limit, "offset": offset}
            if event_type:
                params["event_type"] = event_type
            if zone_name:
                params["zone_name"] = zone_name

            response = self.session.get(
                f"{self.base_url}/api/events",
                params=params,
                timeout=5
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Failed to get events: {e}")
            return None

    # ==========================================
    # GPIO Control
    # ==========================================

    def activate_relay(self) -> bool:
        """Activate relay (stop production line)."""
        try:
            response = self.session.post(f"{self.base_url}/api/gpio/relay/activate", timeout=5)
            response.raise_for_status()
            logger.warning("Relay activated - line stopped")
            return True
        except Exception as e:
            logger.error(f"Failed to activate relay: {e}")
            return False

    def deactivate_relay(self) -> bool:
        """Deactivate relay (resume production line)."""
        try:
            response = self.session.post(f"{self.base_url}/api/gpio/relay/deactivate", timeout=5)
            response.raise_for_status()
            logger.info("Relay deactivated - line resumed")
            return True
        except Exception as e:
            logger.error(f"Failed to deactivate relay: {e}")
            return False

    def buzzer_beep(self, duration: float = 0.5) -> bool:
        """Make buzzer beep."""
        try:
            response = self.session.post(
                f"{self.base_url}/api/gpio/buzzer/beep",
                params={"duration": duration},
                timeout=5
            )
            response.raise_for_status()
            return True
        except Exception as e:
            logger.error(f"Failed to beep buzzer: {e}")
            return False

    # ==========================================
    # Sync Methods for Zones
    # ==========================================

    def sync_zones_to_backend(self, zones: List[Dict]) -> bool:
        """

        Synchronize local zones to backend.
        Deletes all existing zones and uploads new ones.
        """
        try:
            # Get existing zones
            existing = self.get_zones()
            if not existing:
                return False

            # Delete all existing zones
            for zone in existing.get("zones", []):
                self.delete_zone(zone["name"])

            # Create new zones
            for zone in zones:
                if not self.create_zone(zone):
                    return False

            logger.info(f"Synchronized {len(zones)} zones to backend")
            return True

        except Exception as e:
            logger.error(f"Failed to sync zones: {e}")
            self.error.emit(f"Failed to sync zones: {str(e)}")
            return False

    def sync_zones_from_backend(self) -> Optional[List[Dict]]:
        """Synchronize zones from backend to local."""
        try:
            result = self.get_zones()
            if result and "zones" in result:
                zones = result["zones"]
                logger.info(f"Synchronized {len(zones)} zones from backend")
                return zones
            return None
        except Exception as e:
            logger.error(f"Failed to sync zones from backend: {e}")
            return None


class StatusMonitor(QThread):
    """
    Background thread for monitoring backend status.
    """

    status_updated = pyqtSignal(dict)
    connection_lost = pyqtSignal()

    def __init__(self, client: BackendAPIClient, interval: int = 2):
        super().__init__()
        self.client = client
        self.interval = interval
        self.running = False

    def run(self):
        """Monitor loop."""
        self.running = True
        consecutive_failures = 0

        while self.running:
            try:
                status = self.client.get_status()
                if status:
                    self.status_updated.emit(status)
                    consecutive_failures = 0
                else:
                    consecutive_failures += 1
                    if consecutive_failures >= 3:
                        self.connection_lost.emit()

            except Exception as e:
                logger.error(f"Status monitor error: {e}")
                consecutive_failures += 1

            time.sleep(self.interval)

    def stop(self):
        """Stop monitoring."""
        self.running = False


# Example usage
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    client = BackendAPIClient("http://localhost:8000")

    # Test connection
    if client.test_connection():
        print(" Connected to backend")

        # Get status
        status = client.get_status()
        if status:
            print(f"Status: {status}")

        # Get zones
        zones = client.get_zones()
        if zones:
            print(f"Zones: {zones}")

    else:
        print(" Failed to connect")
