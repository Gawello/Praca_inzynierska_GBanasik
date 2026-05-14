# Opis prototypu systemu wizyjnego do nadzoru linii produkcyjnej

## 1. Wprowadzenie

Opracowany prototyp systemu wizyjnego stanowi zintegrowane rozwiązanie do monitorowania stanowisk produkcyjnych w czasie rzeczywistym. System wykorzystuje techniki wizji komputerowej oraz algorytmy detekcji obiektów oparte na sieciach neuronowych do wykrywania obecności człowieka w strefach niebezpiecznych oraz rozpoznawania komponentów produkcyjnych.

System został zaprojektowany jako rozwiązanie brzegowe (edge computing), które całość przetwarzania realizuje lokalnie na platformie Raspberry Pi, co zapewnia:
- Niskie opóźnienia przetwarzania (< 100ms)
- Niezależność od połączenia internetowego
- Ochronę prywatności (brak przesyłania obrazu do chmury)
- Redukcję kosztów operacyjnych

## 2. Architektura systemu

### 2.1. Architektura ogólna

System składa się z dwóch głównych komponentów:

```
┌─────────────────────────────────────────────────────────┐
│              RASPBERRY PI 4/5 (Backend)                 │
│                                                          │
│  ┌──────────┐    ┌─────────────┐    ┌───────────────┐  │
│  │ Kamera   │───>│   Detekcja  │───>│   Analiza     │  │
│  │ USB/CSI  │    │   YOLO v8   │    │   Stref       │  │
│  └──────────┘    └─────────────┘    └───────┬───────┘  │
│                                               │          │
│  ┌──────────────────────────────────────────┐│          │
│  │         Event Logger + GPIO              ││          │
│  │  (Logowanie + Sterowanie urządzeniami)   ││          │
│  └──────────────────────────────────────────┘│          │
│                                               ↓          │
│  ┌─────────────────────────────────────────────────┐   │
│  │          FastAPI REST API + WebSocket           │   │
│  └─────────────────────────────────────────────────┘   │
└────────────────────────┬────────────────────────────────┘
                         │ HTTP/WebSocket
                         ↓
┌─────────────────────────────────────────────────────────┐
│        Aplikacja desktopowa (PyQt6) - PC/Laptop        │
│                                                          │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐  │
│  │  Live    │ │  Edytor  │ │   Log    │ │Statystyki│  │
│  │  View    │ │  Stref   │ │ Zdarzeń  │ │          │  │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘  │
└─────────────────────────────────────────────────────────┘
```

### 2.2. Architektura modułowa backendu

Backend systemu został zaprojektowany zgodnie z zasadami modularności i separacji odpowiedzialności:

```
backend/
├── main.py                    # Aplikacja FastAPI (orchestrator)
├── config.py                  # Centralna konfiguracja
│
├── camera/                    # Moduł akwizycji obrazu
│   ├── camera_handler.py      # Interfejs kamery z threadingiem
│   └── frame_buffer.py        # Bufor FIFO dla ramek
│
├── detection/                 # Moduł detekcji
│   ├── yolo_detector.py       # Wrapper YOLOv8
│   ├── zone_analyzer.py       # Analiza stref geometrycznych
│   └── component_recognizer.py # Rozpoznawanie komponentów
│
├── actions/                   # Moduł akcji
│   ├── gpio_controller.py     # Sterowanie GPIO (relay, buzzer, LED)
│   └── event_logger.py        # Logowanie zdarzeń do bazy
│
├── database/                  # Moduł persystencji
│   ├── models.py              # Modele SQLAlchemy
│   └── database.py            # Zarządzanie bazą danych
│
├── api/                       # Moduł API
│   ├── routes.py              # REST endpoints
│   └── websocket.py           # Streaming czasu rzeczywistego
│
└── video_processor.py         # Główna pętla przetwarzania
```

## 3. Komponenty sprzętowe

### 3.1. Platforma obliczeniowa

**Raspberry Pi 4/5 (8GB RAM)**
- Procesor: ARM Cortex-A72 (4 rdzenie @ 1.5 GHz) / Cortex-A76 (4 rdzenie @ 2.4 GHz)
- GPU: VideoCore VI/VII
- Pamięć RAM: 8GB LPDDR4
- System operacyjny: Raspberry Pi OS (Linux)

**Wydajność:**
- Raspberry Pi 4: 10-15 FPS @ 640x480 (YOLOv8n)
- Raspberry Pi 5: 20-25 FPS @ 640x480 (YOLOv8n)
- Latencja przetwarzania: 40-100ms

### 3.2. Kamera

**Specyfikacja kamery:**
- Typ: USB/CSI Camera
- Rozdzielczość: 640x480 (VGA) lub wyższa
- FPS: 30 klatek/sekundę
- Format: MJPEG/YUYV

**Interfejs:**
- OpenCV VideoCapture API
- Threaded frame grabbing dla eliminacji opóźnień I/O

### 3.3. Peryferia GPIO (opcjonalne)

System może sterować urządzeniami zewnętrznymi poprzez GPIO Raspberry Pi:

1. **Przekaźnik (Relay)** - GPIO Pin 17 (BCM)
   - Funkcja: Zatrzymanie linii produkcyjnej
   - Aktywacja: HIGH (3.3V)
   - Zastosowanie: Reakcja na naruszenie strefy krytycznej

2. **Buzzer piezoelektryczny** - GPIO Pin 27 (BCM)
   - Funkcja: Sygnalizacja akustyczna
   - Typ: Aktywny buzzer 3.3V/5V
   - Zastosowanie: Alarm przy naruszeniu strefy

3. **LED czerwona** - GPIO Pin 22 (BCM)
   - Funkcja: Sygnalizacja wizualna - alarm
   - Stan: ON przy naruszeniu

4. **LED zielona** - GPIO Pin 23 (BCM)
   - Funkcja: Sygnalizacja wizualna - system OK
   - Stan: ON gdy system działa prawidłowo

## 4. Komponenty programowe

### 4.1. Stack technologiczny

**Backend (Python 3.9+):**
- **OpenCV 4.x** - przetwarzanie obrazu, kodowanie/dekodowanie
- **Ultralytics YOLOv8** - detekcja obiektów
- **FastAPI** - framework REST API
- **Uvicorn** - serwer ASGI
- **SQLAlchemy** - ORM dla bazy danych
- **SQLite** - baza danych zdarzeń
- **RPi.GPIO** - interfejs GPIO dla Raspberry Pi
- **NumPy** - operacje numeryczne na obrazach
- **Pydantic** - walidacja konfiguracji

**Frontend (Python 3.9+):**
- **PyQt6** - framework GUI
- **PyQtGraph** - wykresy czasu rzeczywistego
- **Requests** - komunikacja HTTP
- **Pillow** - przetwarzanie obrazów

### 4.2. Moduł akwizycji obrazu (Camera Handler)

**Plik:** `backend/camera/camera_handler.py`

**Funkcjonalność:**
- Inicjalizacja kamery (USB/CSI/plik video)
- Konfiguracja rozdzielczości i FPS
- Threaded frame grabbing dla minimalizacji opóźnień
- Buforowanie ramek (FIFO)
- Monitoring FPS rzeczywistego

**Główne metody:**
```python
class CameraHandler:
    def start() -> bool              # Uruchomienie kamery
    def stop()                        # Zatrzymanie kamery
    def read() -> Tuple[bool, ndarray]  # Odczyt ramki
    def get_fps() -> float            # Monitoring FPS
    def is_opened() -> bool           # Status kamery
```

**Threading:**
- Oddzielny wątek pobiera ramki z kamery w tle
- Główny wątek odczytuje z bufora (eliminacja blokowania I/O)
- Buffer size: 2 ramki (najnowsza dostępna)

### 4.3. Moduł detekcji (YOLO Detector)

**Plik:** `backend/detection/yolo_detector.py`

**Model:** YOLOv8n (nano) - zoptymalizowany dla edge devices
- Rozmiar modelu: ~6MB
- Klasy: 80 (COCO dataset)
- Input size: 640x640
- Architektura: CSPDarknet53 backbone + PAN neck

**Konfiguracja detekcji:**
- Confidence threshold: 0.5 (min. pewność detekcji)
- IoU threshold: 0.45 (Non-Maximum Suppression)
- Device: CPU (możliwość GPU gdy dostępne)
- Half-precision: FALSE (FP32 dla stabilności)

**Klasy detekcji:**
- Ludzie: COCO class ID 0 ("person")
- Komponenty: Custom model (opcjonalnie)

**Główne metody:**
```python
class YOLODetector:
    def detect(frame, classes) -> (List[Detection], float)
    def detect_persons(frame) -> (List[Detection], float)
    def draw_detections(frame, detections) -> ndarray
    def get_stats() -> Dict
```

**Obiekt Detection:**
```python
@dataclass
class Detection:
    class_id: int           # ID klasy
    class_name: str         # Nazwa klasy
    confidence: float       # Pewność [0-1]
    bbox: Tuple[x1,y1,x2,y2]  # Bounding box
    center: Tuple[x, y]     # Środek bbox
    area: float             # Powierzchnia bbox
```

### 4.4. Moduł analizy stref (Zone Analyzer)

**Plik:** `backend/detection/zone_analyzer.py`

**Funkcjonalność:**
- Definicja stref niebezpiecznych jako polygonów
- Detekcja kolizji obiektów ze strefami
- Klasyfikacja naruszeń według typu strefy
- Cooldown alerts (zapobieganie spamowi)

**Typy stref:**

1. **CRITICAL (krytyczna)** - kolor czerwony (0, 0, 255)
   - Akcje: Zatrzymanie linii + Alarm + Log
   - Zastosowanie: Strefy bezpośredniego zagrożenia

2. **DANGER (niebezpieczna)** - kolor pomarańczowy (0, 140, 255)
   - Akcje: Alarm + Log
   - Zastosowanie: Strefy ostrzegawcze

3. **WARNING (ostrzegawcza)** - kolor żółty (0, 255, 255)
   - Akcje: Log
   - Zastosowanie: Strefy monitorowane

4. **SAFE (bezpieczna)** - kolor zielony (0, 255, 0)
   - Akcje: Brak (ignorowanie detekcji)
   - Zastosowanie: Strefy bezpieczne

**Klasa DangerZone:**
```python
class DangerZone:
    name: str                      # Nazwa strefy
    polygon: List[Tuple[x, y]]     # Wierzchołki polygonu
    zone_type: str                 # Typ (critical/danger/warning/safe)
    enabled: bool                  # Aktywna/nieaktywna
    description: str               # Opis opcjonalny
```

**Algorytmy geometryczne:**
- **Point-in-polygon:** Ray casting algorithm
- **Bbox-polygon intersection:** Sprawdzanie 4 rogów + centrum bbox

**Główne metody:**
```python
class ZoneAnalyzer:
    @staticmethod
    def point_in_polygon(point, polygon) -> bool

    @staticmethod
    def bbox_intersects_polygon(bbox, polygon) -> bool

    def analyze(detections) -> List[ZoneViolation]
    def draw_zones(frame) -> ndarray
    def add_zone(zone)
    def enable_zone(zone_name)
    def disable_zone(zone_name)
```

### 4.5. Moduł akcji (GPIO Controller + Event Logger)

**Plik:** `backend/actions/gpio_controller.py`

**Sterowanie GPIO:**
```python
class GPIOController:
    def activate_relay()      # Zatrzymaj linię
    def deactivate_relay()    # Wznów linię
    def buzzer_on()           # Włącz alarm
    def buzzer_off()          # Wyłącz alarm
    def buzzer_beep(duration) # Krótki sygnał
    def led_red_on()          # LED alarm
    def led_green_on()        # LED OK
```

**Mock mode:**
- Dla rozwoju bez Raspberry Pi
- Symulacja GPIO w logach
- Automatyczne wykrywanie platformy

**Plik:** `backend/actions/event_logger.py`

**Logowanie zdarzeń:**
```python
class EventLogger:
    def log_zone_violation(violation, frame)
    def log_system_event(level, module, message)
    def get_recent_events(limit, event_type, zone_name)
    def get_event_statistics()
```

**Baza danych (SQLite):**
- Tabela: `events`
- Pola: id, timestamp, event_type, zone_name, detection_data, frame_path, metadata
- Retencja: 30 dni (konfigurowalne)

### 4.6. Pipeline przetwarzania (Video Processor)

**Plik:** `backend/video_processor.py`

Główna pętla integrująca wszystkie komponenty:

```python
class VideoProcessor:
    def _processing_loop():
        while running:
            # 1. Akwizycja ramki
            ret, frame = camera.read()

            # 2. Detekcja obiektów
            detections, inference_time = detector.detect_persons(frame)

            # 3. Analiza stref
            violations = zone_analyzer.analyze(detections)

            # 4. Obsługa naruszeń
            if violations:
                _handle_violations(violations, frame)

            # 5. Aktualizacja metryk (FPS, processing time)
```

**Obsługa naruszeń:**
```python
def _handle_violations(violations):
    for violation in violations:
        if violation.should_trigger_relay:
            gpio.activate_relay()          # Zatrzymaj linię

        if violation.should_trigger_alarm:
            gpio.buzzer_on()               # Włącz alarm
            gpio.led_red_on()

        if violation.should_log:
            event_logger.log_violation(violation, frame)
```

**Threading:**
- Przetwarzanie w osobnym wątku (daemon)
- Thread-safe dostęp do danych (locks)
- Możliwość pause/resume

### 4.7. API REST (FastAPI)

**Plik:** `backend/main.py`, `backend/api/routes.py`

**Główne endpointy:**

**Status systemu:**
- `GET /api/status` - Status wszystkich komponentów
- `GET /api/health` - Health check
- `GET /api/statistics` - Statystyki systemu

**Przetwarzanie wideo:**
- `GET /api/frame?overlay=true` - Bieżąca ramka (JPEG)
- `GET /api/detections` - Aktualne detekcje
- `GET /api/violations` - Aktualne naruszenia
- `GET /api/processing/status` - Status pipeline
- `GET /api/processing/performance` - Metryki wydajności
- `POST /api/processing/pause` - Zatrzymaj przetwarzanie
- `POST /api/processing/resume` - Wznów przetwarzanie

**Zarządzanie strefami:**
- `GET /api/zones` - Lista stref
- `GET /api/zones/{name}` - Szczegóły strefy
- `POST /api/zones` - Utwórz strefę
- `PUT /api/zones/{name}` - Aktualizuj strefę
- `DELETE /api/zones/{name}` - Usuń strefę
- `POST /api/zones/{name}/enable` - Włącz strefę
- `POST /api/zones/{name}/disable` - Wyłącz strefę
- `POST /api/zones/save` - Zapisz do pliku
- `POST /api/zones/load` - Wczytaj z pliku

**Eventi:**
- `GET /api/events?limit=50` - Historia zdarzeń

**GPIO:**
- `POST /api/gpio/relay/activate` - Włącz relay
- `POST /api/gpio/relay/deactivate` - Wyłącz relay
- `POST /api/gpio/buzzer/beep?duration=1` - Sygnał dźwiękowy

**Dokumentacja:** Automatyczna (Swagger) pod `/docs`

### 4.8. Aplikacja desktopowa (PyQt6)

**Plik:** `frontend/main.py`

**Architektura GUI:**
```
MainWindow (QMainWindow)
├── ConnectionDialog     # Dialog połączenia z backend
├── TabWidget
│   ├── LiveViewTab      # Podgląd na żywo
│   ├── ZoneConfigTab    # Edytor stref
│   ├── EventLogTab      # Historia zdarzeń
│   └── StatisticsTab    # Statystyki i wykresy
└── StatusBar            # Status połączenia + FPS
```

**Zakładka 1: Live View**
- Podgląd obrazu z kamery (JPEG streaming)
- Overlay: strefy + detekcje + bounding boxes
- Wyświetlanie FPS i czasu przetwarzania
- Przyciski: Pause/Resume, Refresh
- Auto-refresh co 100ms (10 FPS UI)

**Zakładka 2: Zone Configuration**
- Edytor graficzny stref (polygon drawing)
- Lista stref z możliwością enable/disable
- Zmiana typu strefy (critical/danger/warning/safe)
- Zapisywanie/wczytywanie konfiguracji
- Podgląd na żywo z nałożonymi strefami

**Zakładka 3: Event Log**
- Tabela zdarzeń z filtrami
- Kolumny: Timestamp, Typ, Strefa, Obiekt, Akcje
- Pagination (50/100/200 wpisów)
- Filtrowanie po typie zdarzenia i strefie
- Eksport do CSV

**Zakładka 4: Statistics**
- Wykresy czasu rzeczywistego (PyQtGraph):
  - FPS kamery i detektora
  - Processing time
  - Liczba detekcji
- Statystyki łączne:
  - Liczba zdarzeń dzisiaj/tydzień/miesiąc
  - Najczęściej naruszane strefy
  - Czas aktywności systemu

## 5. Przepływ danych w systemie

### 5.1. Pipeline przetwarzania czasu rzeczywistego

```
1. AKWIZYCJA
   Camera (USB/CSI)
   ↓ 30 FPS
   CameraHandler (threaded)
   ↓ Buffer FIFO
   Frame (640x480 BGR)

2. DETEKCJA
   ↓
   YOLODetector
   ↓ ~50-100ms (RPi4)
   List[Detection]
   - person @ (x1,y1,x2,y2) conf=0.85
   - person @ (x1,y1,x2,y2) conf=0.92

3. ANALIZA STREF
   ↓
   ZoneAnalyzer
   ↓ Point-in-polygon checks
   List[ZoneViolation]
   - Zone_1 (CRITICAL): person detected
   - Zone_2 (DANGER): person detected

4. PODEJMOWANIE DECYZJI
   ↓
   VideoProcessor._handle_violations()
   ↓
   ├─> GPIOController
   │   ├─> activate_relay()    (CRITICAL)
   │   ├─> buzzer_on()         (CRITICAL + DANGER)
   │   └─> led_red_on()
   │
   └─> EventLogger
       └─> log_zone_violation()
           └─> SQLite DB + frame.jpg

5. PUBLIKACJA
   ↓
   FastAPI endpoints
   ↓ HTTP/REST
   Desktop App (PyQt6)
```

### 5.2. Komunikacja Backend ↔ Frontend

**Protokół:** HTTP REST API

**Polling (Live View):**
```
Frontend                    Backend
   │                           │
   ├──GET /api/frame?overlay=true─>
   │<─────────JPEG image──────┤
   │                           │
   ├──GET /api/detections────>│
   │<──────JSON detections─────┤
   │                           │
   │      (repeat every 100ms) │
```

**Request/Response (Zone Config):**
```
Frontend                    Backend
   │                           │
   ├──POST /api/zones─────────>│
   │  {name, polygon, type}    │
   │<─────{status: success}────┤
   │                           │
   ├──PUT /api/zones/Zone_1───>│
   │  {enabled: false}         │
   │<─────{status: success}────┤
```

## 6. Konfiguracja systemu

### 6.1. Plik konfiguracyjny (.env)

System wykorzystuje zmienne środowiskowe do konfiguracji:

```env
# Camera
CAMERA_SOURCE=0
CAMERA_WIDTH=640
CAMERA_HEIGHT=480
CAMERA_FPS=30

# Detection
DETECTION_CONFIDENCE_THRESHOLD=0.5
DETECTION_IOU_THRESHOLD=0.45
DETECTION_DEVICE=cpu

# GPIO
GPIO_ENABLE_GPIO=true
GPIO_RELAY_PIN=17
GPIO_BUZZER_PIN=27
GPIO_LED_RED_PIN=22
GPIO_LED_GREEN_PIN=23

# API
API_HOST=0.0.0.0
API_PORT=8000

# System
SYSTEM_DEBUG=false
SYSTEM_LOG_LEVEL=INFO
```

### 6.2. Konfiguracja stref

**Format JSON:**
```json
[
  {
    "name": "Zone_Critical_1",
    "polygon": [[100,100], [500,100], [500,400], [100,400]],
    "zone_type": "critical",
    "enabled": true,
    "description": "Strefa manipulatora"
  },
  {
    "name": "Zone_Warning_1",
    "polygon": [[50,50], [600,50], [600,450], [50,450]],
    "zone_type": "warning",
    "enabled": true,
    "description": "Strefa ostrzegawcza"
  }
]
```

**API do zarządzania:**
- Tworzenie przez GUI (polygon drawing)
- Importowanie z pliku JSON
- Eksportowanie do pliku JSON
- Runtime enable/disable

## 7. Bezpieczeństwo i niezawodność

### 7.1. Mechanizmy bezpieczeństwa

1. **Watchdog:**
   - Monitoring działania kamery
   - Auto-restart przy awarii
   - Logging błędów krytycznych

2. **Cooldown alerts:**
   - Zapobieganie spamowaniu alarmów
   - Konfigurowalne (domyślnie 2s)

3. **Thread-safe operations:**
   - Locks dla współdzielonych danych
   - Atomic operations na GPIO

4. **Error handling:**
   - Try-catch w pętli przetwarzania
   - Graceful degradation

### 7.2. Monitorowanie

**Metryki systemu:**
- FPS kamery (rzeczywisty vs. docelowy)
- Processing time (czas przetwarzania ramki)
- Detection time (czas inferencji YOLO)
- CPU usage
- Memory usage
- Liczba detekcji/s
- Liczba naruszeń/s

**Logowanie:**
- Poziomy: DEBUG, INFO, WARNING, ERROR, CRITICAL
- Output: stdout + plik (`backend/logs/backend.log`)
- Rotacja logów (opcjonalnie)

## 8. Wydajność systemu

### 8.1. Benchmarki

**Raspberry Pi 4 (4GB):**
- Model: YOLOv8n
- Rozdzielczość: 640x480
- FPS: 10-15 (CPU)
- Latency: 80-100ms
- CPU usage: 60-80%

**Raspberry Pi 5 (8GB):**
- Model: YOLOv8n
- Rozdzielczość: 640x480
- FPS: 20-25 (CPU)
- Latency: 40-50ms
- CPU usage: 50-60%

### 8.2. Optymalizacje

**Zastosowane:**
- Threaded camera capture (eliminacja opóźnień I/O)
- YOLOv8n (smallest model)
- CPU-only inference (brak CUDA overhead)
- Niższa rozdzielczość (640x480)

**Możliwe do wdrożenia:**
- Half-precision inference (FP16) - wymaga GPU
- Model pruning/quantization
- Frame skipping przy wysokim obciążeniu
- Edge TPU (Google Coral)

## 9. Ograniczenia prototypu

### 9.1. Ograniczenia techniczne

1. **Wydajność:**
   - FPS ograniczony mocą obliczeniową RPi
   - Pojedyncza kamera
   - Brak akceleracji sprzętowej (CPU only)

2. **Dokładność detekcji:**
   - Model COCO (ogólne klasy)
   - Brak fine-tuningu do specyficznych warunków
   - Problemy z okluzją i trudnymi warunkami oświetleniowymi

3. **Bezpieczeństwo:**
   - **System nie jest certyfikowany**
   - Nie spełnia norm bezpieczeństwa maszyn (ISO 13849, IEC 62061)
   - Charakter demonstracyjny/edukacyjny

### 9.2. Ograniczenia funkcjonalne

1. **Monokularne widzenie:**
   - Brak informacji o głębokości
   - 2D zone analysis tylko

2. **Komponenty produkcyjne:**
   - Wymaga custom dataset + training
   - Opcjonalne rozszerzenie

3. **Sieć:**
   - Brak redundancji połączeń
   - Single point of failure

## 10. Możliwości rozwoju

### 10.1. Planowane rozszerzenia

**Faza 2:**
- Rozpoznawanie komponentów produkcyjnych (custom YOLO model)
- Generowanie datasetu syntetycznego (BlenderProc)
- WebSocket streaming dla płynniejszego live view
- Email/SMS notifications

**Faza 3:**
- Multi-camera support
- Tracking obiektów (SORT/DeepSORT)
- Heatmapy i trajektorie
- Edge TPU support (Google Coral)
- Docker containerization

### 10.2. Integracja przemysłowa

**Możliwe zastosowania:**
- Monitoring dostępu do stref niebezpiecznych
- Quality control (wykrywanie defektów)
- Counting (liczenie produktów)
- Ergonomia pracy (analiza postury)
- Predykcja konserwacji (analiza zachowań)

**Wymagania do wdrożenia produkcyjnego:**
- Certyfikacja bezpieczeństwa
- Redundancja sprzętowa
- Industrial grade components
- Integracja z PLC/SCADA
- Backup power supply

## 11. Podsumowanie

Opracowany prototyp systemu wizyjnego stanowi funkcjonalną implementację rozwiązania do monitorowania stanowisk produkcyjnych. System integruje:

- akwizycję obrazu (camera handler z threadingiem),
- detekcję obiektów (YOLOv8 na edge device),
- analizę stref (algorytmy geometryczne),
- akcje bezpieczeństwa (GPIO control),
- logowanie zdarzeń (SQLite + ramki),
- API REST (FastAPI),
- aplikację GUI (PyQt6).

System działa w czasie rzeczywistym na platformie Raspberry Pi, zapewniając:
- Niskie opóźnienia (< 100ms)
- Lokalność przetwarzania (edge computing)
- Modularność i rozszerzalność
- Intuicyjny interfejs użytkownika

Prototyp ma charakter **demonstracyjny** i stanowi podstawę do dalszego rozwoju w kierunku systemów przemysłowych po odpowiedniej certyfikacji i walidacji.
