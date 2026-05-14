"""Konfiguracja systemu - kamera, detekcja, strefy, GPIO."""

from pydantic_settings import BaseSettings
from pydantic import Field
from typing import List, Tuple, Optional
from pathlib import Path
import os


class CameraConfig(BaseSettings):
    """Parametry konfiguracyjne kamery."""

    # Zrodlo: 0 dla kamery USB albo sciezka do pliku wideo
    source: int | str = Field(default=0, description="Zrodlo kamery (0,1,2...) lub sciezka do pliku wideo")

    # Rozdzielczosc
    width: int = Field(default=640, description="Szerokosc klatki w pikselach")
    height: int = Field(default=480, description="Wysokosc klatki w pikselach")

    # FPS
    fps: int = Field(default=30, description="Docelowa liczba klatek na sekunde")

    # Bufor
    buffer_size: int = Field(default=2, description="Rozmiar bufora klatek (threading)")

    class Config:
        env_prefix = "CAMERA_"


class DetectionConfig(BaseSettings):
    """Konfiguracja detekcji YOLO."""

    # Sciezki do modeli
    person_model_path: str = Field(
        default="backend/models/yolov8n.pt",
        description="Sciezka do modelu YOLO dla detekcji osob"
    )
    component_model_path: Optional[str] = Field(
        default=None,
        description="Sciezka do wlasnego modelu YOLO dla komponentow"
    )

    # Parametry detekcji
    confidence_threshold: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Minimalna pewnosc dla detekcji"
    )
    iou_threshold: float = Field(
        default=0.45,
        ge=0.0,
        le=1.0,
        description="Prog IoU dla NMS"
    )

    # Wydajnosc
    device: str = Field(
        default="cpu",
        description="Urzadzenie dla inferencji: 'cpu', 'cuda' lub 'mps'"
    )
    half_precision: bool = Field(
        default=False,
        description="Uzyj FP16 (wymaga GPU)"
    )

    # Klasy do detekcji (COCO class IDs)
    person_class_id: int = Field(default=0, description="ID klasy COCO dla person")

    class Config:
        env_prefix = "DETECTION_"


class ZoneType:
    """Typy stref i ich zachowania."""
    CRITICAL = "critical"      # Stop linii + alarm + log
    DANGER = "danger"          # Alarm + log
    WARNING = "warning"        # Tylko log
    SAFE = "safe"              # Ignoruj detekcje

    @staticmethod
    def get_color(zone_type: str) -> Tuple[int, int, int]:
        """Zwraca kolor BGR dla typu strefy."""
        colors = {
            ZoneType.CRITICAL: (0, 0, 255),    # Red
            ZoneType.DANGER: (0, 140, 255),    # Orange
            ZoneType.WARNING: (0, 255, 255),   # Yellow
            ZoneType.SAFE: (0, 255, 0),        # Green
        }
        return colors.get(zone_type, (128, 128, 128))  # Gray default

    @staticmethod
    def get_all_types() -> List[str]:
        """Lista wszystkich typow stref."""
        return [ZoneType.CRITICAL, ZoneType.DANGER, ZoneType.WARNING, ZoneType.SAFE]


class DangerZone:
    """Reprezentuje strefe monitorowana w obrazie."""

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
    def color(self) -> Tuple[int, int, int]:
        """Kolor strefy wedlug jej typu."""
        return ZoneType.get_color(self.zone_type)

    def should_trigger_relay(self) -> bool:
        """Czy strefa ma uruchomic przekaznik (stop linii)."""
        return self.zone_type == ZoneType.CRITICAL and self.enabled

    def should_trigger_alarm(self) -> bool:
        """Czy strefa ma uruchomic alarm (buzzer/LED)."""
        return self.zone_type in [ZoneType.CRITICAL, ZoneType.DANGER] and self.enabled

    def should_log_event(self) -> bool:
        """Czy strefa ma logowac zdarzenia."""
        return self.zone_type in [ZoneType.CRITICAL, ZoneType.DANGER, ZoneType.WARNING] and self.enabled

    def should_ignore_detections(self) -> bool:
        """Czy detekcje w strefie powinny byc ignorowane."""
        return self.zone_type == ZoneType.SAFE or not self.enabled

    def to_dict(self):
        """Serializacja do slownika."""
        return {
            "name": self.name,
            "polygon": self.polygon,
            "zone_type": self.zone_type,
            "enabled": self.enabled,
            "description": self.description,
            "color": self.color,
        }

    @classmethod
    def from_dict(cls, data: dict):
        """Utworz strefe ze slownika."""
        return cls(
            name=data["name"],
            polygon=[tuple(p) if isinstance(p, list) else p for p in data["polygon"]],
            zone_type=data.get("zone_type", ZoneType.DANGER),
            enabled=data.get("enabled", True),
            description=data.get("description", "")
        )


class ZoneConfig(BaseSettings):
    """Konfiguracja monitorowania stref."""

    # Domyslne strefy (mozna zmieniac w runtime)
    default_zones: List[dict] = Field(
        default=[
            {
                "name": "Zone_1",
                "polygon": [(100, 100), (500, 100), (500, 400), (100, 400)],
                "enabled": True
            }
        ],
        description="Domyslne strefy niebezpieczne"
    )

    # Cooldown alertow
    alert_cooldown_seconds: float = Field(
        default=2.0,
        description="Minimalny czas miedzy alertami dla tej samej strefy"
    )

    class Config:
        env_prefix = "ZONE_"


class GPIOConfig(BaseSettings):
    """Konfiguracja GPIO dla Raspberry Pi."""

    # Numery pinow GPIO (BCM)
    relay_pin: Optional[int] = Field(default=17, description="Pin GPIO dla przekaznika")
    buzzer_pin: Optional[int] = Field(default=27, description="Pin GPIO dla buzzera")
    led_red_pin: Optional[int] = Field(default=22, description="Pin GPIO dla czerwonej diody LED")
    led_green_pin: Optional[int] = Field(default=23, description="Pin GPIO dla zielonej diody LED")

    # Zachowanie
    enable_gpio: bool = Field(default=True, description="Czy GPIO ma byc aktywne")
    relay_active_high: bool = Field(default=True, description="Logika aktywacji przekaznika (HIGH/LOW)")

    class Config:
        env_prefix = "GPIO_"


class DatabaseConfig(BaseSettings):
    """Konfiguracja bazy danych."""

    database_url: str = Field(
        default="sqlite:///backend/vision_system.db",
        description="URL polaczenia z baza danych"
    )

    # Retencja
    event_retention_days: int = Field(
        default=30,
        description="Liczba dni przechowywania zdarzen w bazie"
    )

    class Config:
        env_prefix = "DB_"


class APIConfig(BaseSettings):
    """Konfiguracja serwera FastAPI."""

    host: str = Field(default="0.0.0.0", description="Host serwera")
    port: int = Field(default=8000, description="Port serwera")
    reload: bool = Field(default=False, description="Auto-reload (tylko dev)")

    # CORS
    cors_origins: List[str] = Field(
        default=["*"],
        description="Dozwolone origins CORS"
    )

    # WebSocket
    ws_heartbeat_interval: float = Field(
        default=30.0,
        description="Interwal heartbeatu WebSocket w sekundach"
    )

    class Config:
        env_prefix = "API_"


class SystemConfig(BaseSettings):
    """Glowna konfiguracja systemu."""

    # Podkonfiguracje
    camera: CameraConfig = Field(default_factory=CameraConfig)
    detection: DetectionConfig = Field(default_factory=DetectionConfig)
    zone: ZoneConfig = Field(default_factory=ZoneConfig)
    gpio: GPIOConfig = Field(default_factory=GPIOConfig)
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)
    api: APIConfig = Field(default_factory=APIConfig)

    # Ustawienia systemowe
    debug: bool = Field(default=False, description="Tryb debug")
    log_level: str = Field(default="INFO", description="Poziom logowania")

    # Katalogi
    base_dir: Path = Field(default_factory=lambda: Path(__file__).parent.parent)
    models_dir: Path = Field(default_factory=lambda: Path(__file__).parent / "models")
    logs_dir: Path = Field(default_factory=lambda: Path(__file__).parent / "logs")

    class Config:
        env_prefix = "SYSTEM_"
        env_file = ".env"
        env_file_encoding = "utf-8"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Utworz potrzebne katalogi
        self.models_dir.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)


# Globalna instancja konfiguracji
config = SystemConfig()


def load_config(env_file: Optional[str] = None) -> SystemConfig:
    """Wczytuje konfiguracje z pliku env."""
    if env_file and os.path.exists(env_file):
        return SystemConfig(_env_file=env_file)
    return SystemConfig()


if __name__ == "__main__":
    print("Konfiguracja systemu:")
    print(f"Camera: {config.camera.width}x{config.camera.height} @ {config.camera.fps} FPS")
    print(f"Detection model: {config.detection.person_model_path}")
    print(f"Database: {config.database.database_url}")
    print(f"API: {config.api.host}:{config.api.port}")
    print(f"GPIO enabled: {config.gpio.enable_gpio}")
    print(f"Debug mode: {config.debug}")
