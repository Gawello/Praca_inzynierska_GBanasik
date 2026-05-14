# System wizyjny do nadzoru linii produkcyjnej

System prototypowy do wykrywania obecności człowieka w strefach niebezpiecznych oraz rozpoznawania komponentów produkcyjnych z wykorzystaniem algorytmów detekcji opartych na YOLOv8.

---

## Opis projektu

Projekt stanowi implementację prototypowego systemu wizyjnego przeznaczonego do:
- **Wykrywania obecności człowieka** w zdefiniowanych strefach niebezpiecznych
- **Rozpoznawania komponentów produkcyjnych** (części przemysłowe)
- **Automatycznego reagowania** poprzez sygnalizację (GPIO, buzzer, LED) i zatrzymanie linii produkcyjnej
- **Rejestrowania zdarzeń** w bazie danych z zachowaniem ramek wideo

System działa w czasie rzeczywistym na platformie **Raspberry Pi** z wykorzystaniem lokalnej detekcji (edge computing) oraz posiada aplikację desktopową do monitorowania i konfiguracji.

**UWAGA:** System ma charakter **demonstracyjny** i nie stanowi certyfikowanego systemu bezpieczeństwa maszyn zgodnego z normami przemysłowymi.

---

## Architektura systemu

```
┌─────────────────────────────────────────────────┐
│         Raspberry Pi 4/5 (Backend)              │
│                                                  │
│  Camera → Video Stream → YOLO Detection         │
│               ↓                                  │
│     Zone Analyzer + Component Recognizer        │
│               ↓                                  │
│     Event Logger + GPIO Controller              │
│               ↓                                  │
│          FastAPI REST API                       │
└──────────────────┬──────────────────────────────┘
                   │ HTTP/WebSocket
                   ↓
┌──────────────────────────────────────────────────┐
│    Desktop App (PyQt6) - PC/Laptop              │
│                                                  │
│  Live View | Zone Config | Event Log | Stats    │
└──────────────────────────────────────────────────┘
```

---

## Stack technologiczny

### Hardware
- **Raspberry Pi 4/5** (8GB RAM zalecane)
- **Kamera USB/CSI** (rozdzielczość 640x480 @ 30 FPS minimum)
- **GPIO peripherals** (opcjonalnie):
  - Relay do kontroli linii produkcyjnej
  - Buzzer piezoelektryczny
  - LEDs (czerwona, zielona)

### Backend (Raspberry Pi)
- **Python 3.9+**
- **OpenCV 4.x** - przetwarzanie obrazu
- **YOLOv8** (Ultralytics) - detekcja obiektów
- **FastAPI** - REST API
- **SQLite** - baza danych
- **RPi.GPIO** - sterowanie GPIO

### Frontend (Desktop App)
- **PyQt6** - framework GUI
- **PyQtGraph** - wykresy czasu rzeczywistego
- **Requests** - komunikacja HTTP z backend

### Data Generation & Training
- **BlenderProc** - generowanie syntetycznych danych
- **PyTorch** - trenowanie modeli
- **Roboflow** - zarządzanie datasets

---

## Struktura projektu

```
Praca_inzynierska_GBanasik_308892/
├── backend/                    # Backend na Raspberry Pi
│   ├── main.py                # Entry point (FastAPI app)
│   ├── config.py              # Konfiguracja systemu
│   ├── camera/
│   │   ├── camera_handler.py # Akwizycja obrazu z kamery
│   │   └── frame_buffer.py   # Thread-safe buffer ramek
│   ├── detection/
│   │   ├── yolo_detector.py  # Wrapper dla YOLO
│   │   ├── zone_analyzer.py  # Analiza stref niebezpiecznych
│   │   └── component_recognizer.py # Rozpoznawanie komponentów
│   ├── actions/
│   │   ├── gpio_controller.py # Sterowanie GPIO
│   │   └── event_logger.py   # Logowanie zdarzeń
│   ├── database/
│   │   ├── models.py         # Modele SQLAlchemy
│   │   └── database.py       # Zarządzanie bazą danych
│   ├── api/
│   │   ├── routes.py         # REST API endpoints
│   │   └── websocket.py      # WebSocket streaming
│   ├── models/               # Modele YOLO (.pt)
│   └── requirements.txt
├── frontend/                  # Aplikacja desktopowa PyQt6
│   ├── main.py
│   ├── ui/
│   │   ├── main_window.py
│   │   ├── live_view.py
│   │   ├── zone_config.py
│   │   ├── event_log.py
│   │   └── statistics.py
│   └── requirements.txt
├── data_generation/          # Generowanie danych treningowych
│   ├── blender_scripts/
│   │   └── generate_dataset.py
│   ├── training/
│   │   ├── train_yolo.py
│   │   └── validate.py
│   └── requirements.txt
├── docs/                     # Dokumentacja
└── README.md
```

---

## Instalacja

### 1. Wymagania wstępne

**Raspberry Pi:**
```bash
# Aktualizacja systemu
sudo apt update && sudo apt upgrade -y

# Instalacja Python 3.9+
sudo apt install python3 python3-pip python3-venv -y

# Instalacja zależności systemowych
sudo apt install libopencv-dev python3-opencv -y
sudo apt install libatlas-base-dev libopenblas-dev -y
```

**Desktop (Ubuntu/Windows/macOS):**
```bash
# Python 3.9+ wymagany
python3 --version
```

### 2. Klonowanie repozytorium

```bash
cd /home/pi  # lub wybrana lokalizacja
git clone <repository-url>
cd Praca_inzynierska_GBanasik_308892
```

### 3. Instalacja Backend (Raspberry Pi)

```bash
cd backend

# Utwórz środowisko wirtualne
python3 -m venv venv
source venv/bin/activate

# Instalacja zależności
pip install -r requirements.txt

# Inicjalizacja bazy danych
python -m backend.database.database
```

### 4. Instalacja Frontend (Desktop)

```bash
cd frontend

# Utwórz środowisko wirtualne
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# lub
venv\Scripts\activate  # Windows

# Instalacja zależności
pip install -r requirements.txt
```

### 5. Pobieranie modelu YOLO

Backend automatycznie pobierze YOLOv8n przy pierwszym uruchomieniu, ale możesz to zrobić ręcznie:

```bash
cd backend
python -c "from ultralytics import YOLO; YOLO('yolov8n.pt')"
```

Model zostanie zapisany w `backend/models/yolov8n.pt`

---

## Konfiguracja

### Plik konfiguracyjny `.env`

Utwórz plik `.env` w głównym katalogu projektu:

```env
# Camera Configuration
CAMERA_SOURCE=0  # 0 = USB camera, ścieżka do video file
CAMERA_WIDTH=640
CAMERA_HEIGHT=480
CAMERA_FPS=30

# Detection Configuration
DETECTION_CONFIDENCE_THRESHOLD=0.5
DETECTION_IOU_THRESHOLD=0.45
DETECTION_DEVICE=cpu  # cpu, cuda, mps

# GPIO Configuration
GPIO_ENABLE_GPIO=true
GPIO_RELAY_PIN=17
GPIO_BUZZER_PIN=27
GPIO_LED_RED_PIN=22
GPIO_LED_GREEN_PIN=23

# API Configuration
API_HOST=0.0.0.0
API_PORT=8000

# System
SYSTEM_DEBUG=false
SYSTEM_LOG_LEVEL=INFO
```

### Konfiguracja stref niebezpiecznych

Strefy są definiowane w `backend/config.py` jako polygony:

```python
default_zones = [
    {
        "name": "Zone_1",
        "polygon": [(100, 100), (500, 100), (500, 400), (100, 400)],
        "enabled": True
    }
]
```

Możesz również konfigurować strefy przez aplikację desktopową w trybie runtime.

---

## Uruchomienie

### Backend (Raspberry Pi)

```bash
cd backend
source venv/bin/activate

# Uruchom serwer FastAPI
python main.py

# Lub z auto-reload (development)
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```

Backend będzie dostępny pod adresem: `http://<raspberry-pi-ip>:8000`

### Frontend (Desktop App)

```bash
cd frontend
source venv/bin/activate

# Uruchom aplikację
python main.py
```

W aplikacji podaj adres IP Raspberry Pi do połączenia z backendem.

---

## Użycie

### 1. Podstawowe funkcje

**Backend:**
- Automatyczna detekcja ludzi w czasie rzeczywistym
- Analiza stref niebezpiecznych
- Triggerowanie alarmów (GPIO, buzzer, LED)
- Logowanie zdarzeń do bazy danych
- API REST do komunikacji z frontendem

**Frontend:**
- Live view z kamery z wizualizacją detekcji
- Konfiguracja stref niebezpiecznych (drawing tool)
- Log zdarzeń z timestampami
- Statystyki i wykresy w czasie rzeczywistym
- Panel kontrolny (start/stop, enable/disable zones)

### 2. Testowanie modułów

Każdy moduł ma wbudowane testy standalone:

```bash
# Test kamery
python -m backend.camera.camera_handler

# Test detektora YOLO
python -m backend.detection.yolo_detector

# Test analizy stref
python -m backend.detection.zone_analyzer

# Test GPIO (mock mode na non-RPi)
python -m backend.actions.gpio_controller

# Test event logger
python -m backend.actions.event_logger
```

### 3. API Endpoints

Backend udostępnia REST API:

**System Status:**
```
GET  /api/status                      # Status systemu
GET  /api/health                      # Health check
GET  /api/statistics                  # Statystyki systemu
```

**Video Processing:**
```
GET  /api/frame?overlay=true          # Bieżąca ramka (JPEG)
GET  /api/detections                  # Aktualne detekcje
GET  /api/violations                  # Aktualne naruszenia stref
GET  /api/processing/status           # Status przetwarzania
GET  /api/processing/performance      # Metryki wydajności
POST /api/processing/pause            # Zatrzymaj przetwarzanie
POST /api/processing/resume           # Wznów przetwarzanie
```

**Zone Management:**
```
GET    /api/zones                     # Lista wszystkich stref
GET    /api/zones/{name}              # Pobierz strefę
POST   /api/zones                     # Utwórz strefę
PUT    /api/zones/{name}              # Zaktualizuj strefę
DELETE /api/zones/{name}              # Usuń strefę
POST   /api/zones/{name}/enable       # Włącz strefę
POST   /api/zones/{name}/disable      # Wyłącz strefę
POST   /api/zones/save                # Zapisz do pliku
POST   /api/zones/load                # Wczytaj z pliku
GET    /api/zones/types/all           # Pobierz typy stref
```

**Events:**
```
GET  /api/events?limit=50             # Lista zdarzeń
```

**GPIO Control:**
```
POST /api/gpio/relay/activate         # Włącz relay (zatrzymaj linię)
POST /api/gpio/relay/deactivate       # Wyłącz relay (wznów linię)
POST /api/gpio/buzzer/beep?duration=1 # Sygnał dźwiękowy
```

Dokumentacja API (Swagger): `http://<raspberry-pi-ip>:8000/docs`

---

## Dokumentacja

Szczegółowa dokumentacja projektu znajduje się w katalogu `docs/`:

- **[installation.md](docs/installation.md)** - Instrukcja instalacji krok po kroku
- **[user_guide.md](docs/user_guide.md)** - Przewodnik użytkownika z przykładami
- **[zone_editor_guide.md](docs/zone_editor_guide.md)** - Instrukcja obsługi edytora stref
- **[video_processing_integration.md](docs/video_processing_integration.md)** - Dokumentacja techniczna pipeline'u przetwarzania
- **[testing_guide.md](docs/testing_guide.md)** - Przewodnik testowania systemu

### Kluczowe dokumenty:

#### Dla użytkowników:
- Zacznij od: **user_guide.md** - kompletny przewodnik użytkownika
- Konfiguracja stref: **zone_editor_guide.md** - jak rysować i konfigurować strefy

#### Dla deweloperów:
- Instalacja: **installation.md** - setup środowiska na Raspberry Pi i PC
- Architektura: **video_processing_integration.md** - jak działa pipeline
- Testowanie: **testing_guide.md** - 12 testów do weryfikacji systemu

---

## Trenowanie własnego modelu (rozpoznawanie komponentów)

### 1. Generowanie datasetu z BlenderProc

```bash
cd data_generation
source venv/bin/activate
pip install -r requirements.txt

# Umieść modele 3D w 3d_models/
# Uruchom generowanie
python blender_scripts/generate_dataset.py \
    --models-dir 3d_models/ \
    --output-dir generated_images/ \
    --num-scenes 1000
```

### 2. Annotacja w Roboflow

1. Załaduj wygenerowane obrazy do Roboflow
2. Zweryfikuj/popraw annotacje
3. Zastosuj augmentacje (rotation, brightness, noise)
4. Eksportuj dataset w formacie YOLOv8

### 3. Trenowanie modelu

```bash
cd data_generation/training

# Trenowanie
python train_yolo.py \
    --data path/to/dataset/data.yaml \
    --epochs 100 \
    --imgsz 640 \
    --batch 16 \
    --model yolov8n.pt

# Walidacja
python validate.py \
    --model runs/train/exp/weights/best.pt \
    --data path/to/dataset/data.yaml

# Export do produkcji
python export_model.py \
    --weights runs/train/exp/weights/best.pt \
    --output backend/models/components_custom.pt
```

### 4. Użycie custom modelu

Zaktualizuj `backend/config.py`:

```python
component_model_path = "backend/models/components_custom.pt"
```

---

## Deployment na Raspberry Pi

### Autostart przy bootowaniu (systemd)

```bash
# Skopiuj service file
sudo cp deploy/systemd/vision-system.service /etc/systemd/system/

# Edytuj ścieżki w service file
sudo nano /etc/systemd/system/vision-system.service

# Enable i start
sudo systemctl daemon-reload
sudo systemctl enable vision-system.service
sudo systemctl start vision-system.service

# Sprawdź status
sudo systemctl status vision-system.service

# Logi
sudo journalctl -u vision-system.service -f
```

---

## Rozwiązywanie problemów

### Backend nie widzi kamery

```bash
# Sprawdź dostępne urządzenia
v4l2-ctl --list-devices

# Test kamery
ffplay /dev/video0

# Uprawnienia
sudo usermod -a -G video $USER
```

### Niska wydajność (FPS)

- Użyj niższej rozdzielczości: 320x240 lub 416x416
- Włącz half-precision (wymaga GPU): `DETECTION_HALF_PRECISION=true`
- Zmniejsz confidence threshold: `DETECTION_CONFIDENCE_THRESHOLD=0.6`
- Użyj YOLOv8n (nano) zamiast większych modeli

### GPIO nie działa

```bash
# Sprawdź czy RPi.GPIO jest zainstalowane
pip list | grep RPi.GPIO

# Test GPIO
python -c "import RPi.GPIO as GPIO; GPIO.setmode(GPIO.BCM); print('GPIO OK')"

# Uprawnienia (dla Raspberry Pi 5 użyj lgpio)
sudo usermod -a -G gpio $USER
```

### Błędy bazy danych

```bash
# Reset bazy danych
rm backend/vision_system.db
python -m backend.database.database
```

---

## Wydajność

**Raspberry Pi 4 (4GB RAM):**
- YOLOv8n: ~10-15 FPS @ 640x480
- Latency: ~80-100ms
- CPU usage: ~60-80%

**Raspberry Pi 5 (8GB RAM):**
- YOLOv8n: ~20-25 FPS @ 640x480
- Latency: ~40-50ms
- CPU usage: ~50-60%

**ThinkPad T14 Gen 1:**
- YOLOv8n: ~60+ FPS @ 640x480
- Latency: ~15-20ms

---

## Status implementacji

### Zrealizowane (Faza 1 - Core System)

- [x] Backend FastAPI z pełnym REST API
- [x] Integracja kamery z threaded capture
- [x] Detekcja osób z YOLOv8
- [x] System stref niebezpiecznych (4 typy: Critical, Danger, Warning, Safe)
- [x] Graficzny edytor stref (polygon drawing)
- [x] Analiza naruszeń stref w czasie rzeczywistym
- [x] Automatyczne akcje bezpieczeństwa (relay, buzzer, LED)
- [x] Event logging do SQLite z zapisem ramek
- [x] Aplikacja desktopowa PyQt6 z 4 zakładkami:
  - Live View (podgląd z kamery)
  - Zone Configuration (edytor stref)
  - Event Log (historia zdarzeń)
  - Statistics (statystyki systemu)
- [x] Kompletna pipeline przetwarzania wideo (camera → detection → zones → actions)
- [x] Metryki wydajności (FPS, processing time)
- [x] GPIO control (mock mode dla development)
- [x] Dokumentacja techniczna w katalogu docs/

### TODO / Dalszy rozwój (Faza 2+)

**Wysokie priorytety:**
- [ ] **Rozpoznawanie komponentów produkcyjnych** (główny cel fazy 2)
  - [ ] Generowanie syntetycznego datasetu z BlenderProc
  - [ ] Trenowanie modelu YOLO dla komponentów
  - [ ] Integracja component detection do pipeline
- [ ] **Testy end-to-end** na Raspberry Pi z rzeczywistym sprzętem
- [ ] **Optymalizacja wydajności** dla Raspberry Pi 4

**Średnie priorytety:**
- [ ] WebSocket streaming dla płynniejszego live view
- [ ] Email/SMS notifications przy zdarzeniach krytycznych
- [ ] Backup kamery (fallback w przypadku awarii)
- [ ] Docker containerization dla łatwiejszego deployment

**Niskie priorytety:**
- [ ] Web dashboard (alternatywa dla PyQt)
- [ ] Multi-camera support
- [ ] Advanced analytics (heatmaps, trajectories)
- [ ] Edge TPU support (Google Coral)
- [ ] Cloud logging (Azure/AWS IoT)

---

## Licencja

Ten projekt jest tworzony w ramach pracy dyplomowej i ma charakter edukacyjny.

**DISCLAIMER:** System nie jest certyfikowany i nie powinien być używany jako podstawowy system bezpieczeństwa w środowisku przemysłowym.

---

## Autor

- Gaweł Banasik, nr albumu 308892
- Promotor: dr hab. Bartłomiej Fajdek
- Politechnika Warszawska, Wydział Mechatroniki
- Kierunek: Automatyka, Robotyka i Informatyka Przemysłowa
- Rok: 2026

---

## Bibliografia i zasoby

- [Ultralytics YOLOv8](https://github.com/ultralytics/ultralytics)
- [OpenCV Documentation](https://docs.opencv.org/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [PyQt6 Documentation](https://www.riverbankcomputing.com/static/Docs/PyQt6/)
- [BlenderProc](https://github.com/DLR-RM/BlenderProc)
- [Raspberry Pi GPIO](https://sourceforge.net/projects/raspberry-gpio-python/)
