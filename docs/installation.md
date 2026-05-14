# Instrukcja instalacji systemu

Ten dokument zawiera szczegółową instrukcję instalacji systemu wizyjnego na Raspberry Pi i komputerze desktopowym.

---

## Wymagania

### Hardware

**Raspberry Pi:**
- Raspberry Pi 4 (4GB RAM minimum, 8GB zalecane) lub Raspberry Pi 5
- Kamera USB lub Raspberry Pi Camera Module v2/v3
- Karta microSD (32GB minimum, klasa 10)
- Zasilacz 5V/3A (oficjalny zalecany)
- Opcjonalnie: relay, buzzer, LEDs do GPIO

**Desktop (do aplikacji frontendowej):**
- Windows 10/11, Ubuntu 20.04+, lub macOS 11+
- 4GB RAM minimum, 8GB zalecane
- Python 3.9 lub nowszy

### Software

- **OS dla Raspberry Pi:** Raspberry Pi OS (64-bit, Bullseye lub nowszy)
- **Python:** 3.9 lub nowszy
- **Git:** Dla klonowania repozytorium

---

## Instalacja na Raspberry Pi (Backend)

### Krok 1: Przygotowanie systemu

```bash
# Aktualizacja systemu
sudo apt update && sudo apt upgrade -y

# Instalacja Python i pip
sudo apt install python3 python3-pip python3-venv -y

# Instalacja Git
sudo apt install git -y

# Instalacja zależności systemowych dla OpenCV
sudo apt install libopencv-dev python3-opencv -y
sudo apt install libatlas-base-dev libopenblas-dev liblapack-dev -y
sudo apt install libhdf5-dev libhdf5-serial-dev -y
sudo apt install libharfbuzz0b libwebp6 libtiff5 libjasper1 -y
sudo apt install libilmbase23 libopenexr23 libgstreamer1.0-0 -y
sudo apt install libavcodec58 libavformat58 libswscale5 -y

# Dla Raspberry Pi 5 (opcjonalnie lgpio zamiast RPi.GPIO)
sudo apt install python3-lgpio -y
```

### Krok 2: Klonowanie repozytorium

```bash
cd /home/pi
git clone <repository-url> Praca_inzynierska
cd Praca_inzynierska
```

### Krok 3: Konfiguracja środowiska wirtualnego

```bash
cd backend

# Tworzenie virtual environment
python3 -m venv venv

# Aktywacja
source venv/bin/activate

# Upgrade pip
pip install --upgrade pip setuptools wheel
```

### Krok 4: Instalacja zależności Python

```bash
# Instalacja requirements
pip install -r requirements.txt

# Dla Raspberry Pi, PyTorch CPU-only (oszczędza miejsce):
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
```

**Uwaga:** Instalacja może zająć 15-30 minut na Raspberry Pi.

### Krok 5: Konfiguracja

```bash
# Skopiuj przykładowy plik .env
cd /home/pi/Praca_inzynierska
cp .env.example .env

# Edytuj konfigurację
nano .env
```

Podstawowe ustawienia do sprawdzenia:
- `CAMERA_SOURCE=0` (dostosuj jeśli używasz innej kamery)
- `GPIO_ENABLE_GPIO=true` (jeśli podłączone GPIO)
- `DETECTION_DEVICE=cpu`

### Krok 6: Konfiguracja kamery

**Dla kamery USB:**
```bash
# Sprawdź dostępne kamery
v4l2-ctl --list-devices

# Test kamery
ffplay /dev/video0
```

**Dla Raspberry Pi Camera Module:**
```bash
# Włącz interfejs kamery
sudo raspi-config
# Interfacing Options -> Camera -> Enable

# Reboot
sudo reboot

# Test kamery
libcamera-hello
```

### Krok 7: Inicjalizacja bazy danych

```bash
cd /home/pi/Praca_inzynierska_GBanasik_308892/backend
source venv/bin/activate

# Utworzenie tabel
python -m backend.database.database
```

### Krok 8: Test uruchomienia

```bash
# Test modułów
python -m backend.camera.camera_handler  # Test kamery (Ctrl+C aby przerwać)
python -m backend.detection.yolo_detector  # Test YOLO (pobierze model)

# Uruchomienie serwera
python main.py
```

Backend powinien być dostępny pod: `http://<raspberry-pi-ip>:8000`

Sprawdź w przeglądarce: `http://<raspberry-pi-ip>:8000/docs` (Swagger UI)

### Krok 9: Konfiguracja autostartu (opcjonalne)

```bash
# Utwórz katalog na logi
sudo mkdir -p /var/log/vision-system
sudo chown pi:pi /var/log/vision-system

# Edytuj ścieżki w service file
nano /home/pi/Praca_inzynierska_GBanasik_308892/deploy/systemd/vision-system.service

# Dostosuj User, WorkingDirectory, ExecStart jeśli potrzeba

# Zainstaluj service
sudo cp /home/pi/Praca_inzynierska_GBanasik_308892/deploy/systemd/vision-system.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable vision-system.service
sudo systemctl start vision-system.service

# Sprawdź status
sudo systemctl status vision-system.service

# Logi
sudo journalctl -u vision-system.service -f
```

---

## Instalacja na Desktop (Frontend)

### Krok 1: Przygotowanie

**Windows:**
```powershell
# Instalacja Python 3.9+ z python.org
# Sprawdź wersję
python --version

# Instalacja Git
# Pobierz z git-scm.com
```

**Ubuntu/Debian:**
```bash
sudo apt update
sudo apt install python3 python3-pip python3-venv git -y
```

**macOS:**
```bash
# Instalacja Homebrew (jeśli nie masz)
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Instalacja Python
brew install python@3.9 git
```

### Krok 2: Klonowanie repozytorium

```bash
# Windows
cd C:\Users\<username>\Documents
git clone <repository-url> Praca_inzynierska

# Linux/Mac
cd ~/Documents
git clone <repository-url> Praca_inzynierska
```

### Krok 3: Instalacja frontend

```bash
cd Praca_inzynierska_GBanasik_308892/frontend

# Tworzenie virtual environment
python3 -m venv venv

# Aktywacja
# Linux/Mac:
source venv/bin/activate
# Windows:
venv\Scripts\activate

# Instalacja zależności
pip install --upgrade pip
pip install -r requirements.txt
```

### Krok 4: Uruchomienie aplikacji

```bash
# Upewnij się że backend działa na Raspberry Pi
# Sprawdź adres IP Raspberry Pi (ifconfig lub ip addr na RPi)

# Uruchom aplikację
python main.py
```

W aplikacji wprowadź adres IP Raspberry Pi (np. `192.168.1.100:8000`)

---

## Weryfikacja instalacji

### Backend (Raspberry Pi)

1. **Test API:**
   ```bash
   curl http://localhost:8000/api/status
   ```

2. **Test kamery:**
   ```bash
   python -m backend.camera.camera_handler
   ```

3. **Test detekcji:**
   ```bash
   python -m backend.detection.yolo_detector
   ```

4. **Test GPIO (mock mode jeśli nie ma hardware):**
   ```bash
   python -m backend.actions.gpio_controller
   ```

### Frontend (Desktop)

1. Uruchom aplikację
2. Wprowadź IP Raspberry Pi
3. Sprawdź połączenie (powinien pokazać się status "Connected")
4. Sprawdź live view z kamery

---

## Rozwiązywanie problemów

### Problem: "Cannot open camera"

**Rozwiązanie:**
```bash
# Sprawdź dostępne kamery
ls /dev/video*

# Sprawdź uprawnienia
sudo usermod -a -G video $USER
# Wyloguj się i zaloguj ponownie

# Test kamery
v4l2-ctl --device=/dev/video0 --list-formats-ext
```

### Problem: "RPi.GPIO not available"

**Rozwiązanie dla Raspberry Pi 4:**
```bash
pip install RPi.GPIO
```

**Rozwiązanie dla Raspberry Pi 5:**
```bash
pip install lgpio
# W kodzie GPIO zostanie automatycznie wykryte
```

### Problem: "Out of memory" podczas instalacji

**Rozwiązanie:**
```bash
# Zwiększ swap
sudo dphys-swapfile swapoff
sudo nano /etc/dphys-swapfile
# Ustaw CONF_SWAPSIZE=2048
sudo dphys-swapfile setup
sudo dphys-swapfile swapon

# Spróbuj ponownie instalacji
```

### Problem: Niska wydajność/FPS

**Rozwiązanie:**
```bash
# Obniż rozdzielczość w .env
CAMERA_WIDTH=416
CAMERA_HEIGHT=416

# Zwiększ confidence threshold
DETECTION_CONFIDENCE_THRESHOLD=0.6

# Overclocking Raspberry Pi (ostrożnie!)
sudo raspi-config
# Performance Options -> Overclock
```

### Problem: PyQt6 nie instaluje się

**Rozwiązanie (Linux):**
```bash
# Zainstaluj zależności systemowe
sudo apt install python3-pyqt6 python3-pyqt6.qtcharts python3-pyqt6.qtwebengine

# Lub użyj PyQt5 jako alternatywy
pip install PyQt5
```

---

## Aktualizacja systemu

```bash
# Backend
cd /home/pi/Praca_inzynierska_GBanasik_308892/backend
source venv/bin/activate
git pull
pip install -r requirements.txt --upgrade
sudo systemctl restart vision-system.service

# Frontend
cd ~/Documents/Praca_inzynierska_GBanasik_308892/frontend
source venv/bin/activate
git pull
pip install -r requirements.txt --upgrade
```

---

## Deinstalacja

```bash
# Backend (Raspberry Pi)
sudo systemctl stop vision-system.service
sudo systemctl disable vision-system.service
sudo rm /etc/systemd/system/vision-system.service
sudo systemctl daemon-reload

# Usuń pliki
cd /home/pi
rm -rf Praca_inzynierska_GBanasik_308892

# Frontend (Desktop)
cd ~/Documents  # lub C:\Users\<username>\Documents
rm -rf Praca_inzynierska_GBanasik_308892
```

---

## Diagnostyka

W przypadku problemów z instalacją sprawdź logi serwisu:
```bash
sudo journalctl -u vision-system.service
```
