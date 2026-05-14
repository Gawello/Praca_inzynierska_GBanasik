# Instrukcja użytkownika

## Przegląd systemu

System Wizyjny do Nadzoru Linii Produkcyjnej składa się z dwóch głównych komponentów:

1. **Backend (Raspberry Pi)** - Serwer wykonujący detekcję w czasie rzeczywistym
2. **Frontend (Desktop App)** - Aplikacja do monitorowania i konfiguracji

---

## Uruchomienie systemu

### 1. Uruchomienie Backend (Raspberry Pi)

```bash
# Połącz się z Raspberry Pi
ssh pi@raspberrypi.local

# Przejdź do katalogu projektu
cd ~/Praca_inzynierska_GBanasik_308892/backend

# Aktywuj środowisko wirtualne
source venv/bin/activate

# Uruchom serwer
python main.py
```

Backend powinien wyświetlić:
```
INFO: System initialized successfully!
INFO: Camera FPS: 30
INFO: Detection device: cpu
INFO: Uvicorn running on http://0.0.0.0:8000
```

### 2. Uruchomienie Frontend (Desktop)

```bash
# W nowym terminalu na swoim komputerze
cd ~/Praca_inzynierska_GBanasik_308892/frontend

# Aktywuj środowisko wirtualne
source venv/bin/activate

# Uruchom aplikację
python main.py
```

### 3. Połączenie z Backend

Przy pierwszym uruchomieniu pojawi się okno **Backend Connection**:

1. Wprowadź adres IP Raspberry Pi, np:
   - `http://192.168.1.100:8000`
   - Lub `http://raspberrypi.local:8000` (jeśli mDNS działa)

2. Kliknij **OK**

3. Aplikacja powinna pokazać:
   - Status **Connected** w górnym pasku
   - Status: **Running** w zakładce Live View

---

## Interfejs użytkownika

### Zakładka: Live View

Wyświetla obraz z kamery w czasie rzeczywistym z nałożonymi:
- **Strefy niebezpieczne** (kolorowe wielokąty)
- **Detekcje osób** (zielone/czerwone ramki)
- **FPS** kamery

**Kontrolki:**
- **Hide/Show Zones** - Włącz/wyłącz wyświetlanie stref
- **Hide/Show Detections** - Włącz/wyłącz bounding boxy
- **Hide/Show FPS** - Włącz/wyłącz licznik FPS
- **Snapshot** - Zrób zrzut ekranu (zapisywany na backend)

### Zakładka: Zone Configuration

Edytor graficzny do konfiguracji stref niebezpiecznych.

**Podstawowe operacje:**

#### Rysowanie nowej strefy
1. Kliknij **Draw New Zone**
2. Wprowadź nazwę strefy (np. "Prasa_Strefa_1")
3. Wybierz typ strefy:
   - **Critical** - Zatrzymanie linii + alarm
   - **Danger** - Alarm bez zatrzymania
   - **Warning** - Tylko logowanie
   - **Safe** - Ignoruj detekcje

4. Kliknij myszką na obrazie aby dodać punkty wielokąta
   - Minimum 3 punkty
   - Każde kliknięcie = nowy wierzchołek

5. Kliknij **Finish Drawing**

#### Edycja istniejącej strefy
1. Wybierz strefę z listy
2. Przeciągnij białe punkty (wierzchołki) aby zmienić kształt
3. Lub zmień właściwości w panelu **Zone Properties**
4. Kliknij **Update** aby zatwierdzić

#### Usuwanie strefy
1. Wybierz strefę z listy
2. Kliknij **Delete**
3. Potwierdź usunięcie

#### Zapis/Wczytanie konfiguracji
- **Save Zones** - Zapisz do pliku JSON
- **Load Zones** - Wczytaj z pliku JSON

**Synchronizacja z backend:**
- `Zones → Sync to Backend` - Wyślij strefy do Raspberry Pi
- `Zones → Sync from Backend` - Pobierz strefy z Raspberry Pi

### Zakładka: Event Log

Historia zdarzeń i naruszeń stref.

**Kolumny:**
- **Timestamp** - Data i godzina zdarzenia
- **Zone** - Nazwa strefy
- **Type** - Typ zdarzenia (Person in Zone, etc.)
- **Severity** - Poziom krytyczności (kolorowany)
- **Persons** - Liczba wykrytych osób
- **Components** - Liczba wykrytych komponentów
- **Actions** - Podjęte działania (RELAY, BUZZER, NOTIFY)

**Filtry:**
- **Zone** - Filtruj po strefie
- **Type** - Filtruj po typie zdarzenia
- **Limit** - Liczba wyświetlanych zdarzeń

**Kontrolki:**
- **Auto-Refresh** - Automatyczne odświeżanie (domyślnie co 5s)
- **Refresh** - Odśwież ręcznie
- **Clear** - Wyczyść listę

**Export:**
- `File → Export Events to CSV` - Eksport do Excel

### Zakładka: Statistics

Statystyki i metryki systemu.

**Event Statistics:**
- Total Events - Łączna liczba zdarzeń
- Critical Events - Zdarzenia krytyczne
- Person Detections - Detekcje osób
- Component Detections - Detekcje komponentów

**System Performance:**
- Camera FPS - Klatki na sekundę
- Detection Time - Czas detekcji
- CPU Usage - Użycie CPU
- Memory - Użycie pamięci

**Zone Statistics:**
- Total Zones - Liczba stref
- Enabled Zones - Aktywne strefy
- Critical Zones - Strefy krytyczne
- Violations Today - Naruszenia dzisiaj

**System Actions:**
- Relay Activations - Ile razy zatrzymano linię
- Alarms Triggered - Alarmy
- Uptime - Czas pracy systemu
- System Status - Status (OK/ERROR)

---

## Funkcje bezpieczeństwa

### Emergency Stop

**Lokalizacja:** Toolbar (czerwony przycisk)

**Funkcja:** Natychmiastowe zatrzymanie linii produkcyjnej

**Jak używać:**
1. Kliknij **EMERGENCY STOP**
2. Potwierdź w oknie dialogowym
3. System aktywuje relay
4. Linia produkcyjna zostaje zatrzymana

**Uwaga:** Używaj tylko w sytuacjach awaryjnych!

### Resume

**Lokalizacja:** Toolbar (zielony przycisk)

**Funkcja:** Wznowienie produkcji po emergency stop

**Jak używać:**
1. Upewnij się, że obszar jest bezpieczny
2. Kliknij **Resume**
3. Potwierdź
4. Relay zostaje dezaktywowany
5. Produkcja wznowiona

---

## Typowe scenariusze użycia

### Scenariusz 1: Konfiguracja systemu od zera

1. **Uruchom backend** na Raspberry Pi
2. **Uruchom frontend** na komputerze
3. **Połącz** z backendem (podaj IP Raspberry Pi)
4. **Przejdź do Zone Configuration**
5. **Narysuj strefy:**
   - Strefa krytyczna przy maszynie (Critical)
   - Strefa ostrzegawcza przy wejściu (Warning)
   - Strefa bezpieczna dla operatora (Safe)
6. **Zapisz konfigurację** (`Zones → Save Zones`)
7. **Synchronizuj z backend** (`Zones → Sync to Backend`)
8. **Przejdź do Live View** i obserwuj działanie

### Scenariusz 2: Monitorowanie w czasie rzeczywistym

1. **Przejdź do Live View**
2. Obserwuj obraz z kamery
3. Gdy osoba wejdzie w strefę:
   - Ramka wokół osoby zmieni kolor na **czerwony**
   - Zostanie wyzwolony alarm (jeśli zona typu DANGER/CRITICAL)
   - Zdarzenie pojawi się w **Event Log**
4. **Sprawdź Event Log** aby zobaczyć szczegóły
5. **Sprawdź Statistics** dla ogólnego przeglądu

### Scenariusz 3: Analiza historyczna

1. **Przejdź do Event Log**
2. **Ustaw filtry:**
   - Zone: wybierz konkretną strefę
   - Type: Person in Zone
   - Limit: 500
3. **Kliknij Refresh**
4. **Przeanalizuj** dane w tabeli
5. **Eksportuj** do CSV: `File → Export Events to CSV`
6. **Otwórz w Excel** do dalszej analizy

### Scenariusz 4: Zmiana typu strefy

Jeśli strefa generuje zbyt wiele fałszywych alarmów:

1. **Przejdź do Zone Configuration**
2. **Wybierz strefę** z listy
3. **Zmień typ** z "Danger" na "Warning"
4. **Kliknij Update**
5. **Synchronizuj** z backend
6. Teraz strefa będzie tylko logować, bez alarmu

### Scenariusz 5: Testowanie systemu

1. **Przejdź do Zone Configuration**
2. **Utwórz strefę testową** typu "Warning"
3. **Synchronizuj** z backend
4. **Przejdź do Live View**
5. **Wejdź** w pole widzenia kamery w obszarze strefy
6. **Sprawdź** czy:
   - Detekcja się pojawia (zielona ramka)
   - Zdarzenie trafia do Event Log
   - Brak alarmu (typ Warning)

---

## Rozwiązywanie problemów

### Problem: Nie mogę połączyć się z backendem

**Objawy:** "Connection Failed" przy próbie połączenia

**Rozwiązanie:**
1. Sprawdź czy backend działa:
   ```bash
   ssh pi@raspberrypi.local
   ps aux | grep python
   ```

2. Sprawdź czy port 8000 jest otwarty:
   ```bash
   curl http://raspberrypi.local:8000/api/health
   ```

3. Sprawdź firewall na Raspberry Pi:
   ```bash
   sudo ufw status
   sudo ufw allow 8000
   ```

4. Sprawdź adres IP:
   ```bash
   hostname -I
   ```

### Problem: Nie widzę obrazu z kamery w Live View

**Objawy:** "No video feed" w Live View

**Rozwiązanie:**
1. Sprawdź czy kamera działa na backend:
   ```bash
   v4l2-ctl --list-devices
   ```

2. Sprawdź logi backend:
   ```bash
   tail -f backend/logs/backend.log
   ```

3. Zrestartuj backend

### Problem: Detekcje są nieprecyzyjne

**Objawy:** Fałszywe alarmy, brak detekcji osób

**Rozwiązanie:**
1. **Zmień confidence threshold** w `backend/.env`:
   ```
   DETECTION_CONFIDENCE_THRESHOLD=0.6  # Zwiększ dla mniejszej liczby detekcji
   ```

2. **Popraw oświetlenie** w obszarze monitorowanym

3. **Zmień kąt kamery** aby lepiej widzieć strefę

### Problem: System jest wolny (niskie FPS)

**Objawy:** FPS < 10

**Rozwiązanie:**
1. **Obniż rozdzielczję** w `backend/.env`:
   ```
   CAMERA_WIDTH=416
   CAMERA_HEIGHT=416
   ```

2. **Zwiększ confidence threshold**:
   ```
   DETECTION_CONFIDENCE_THRESHOLD=0.7
   ```

3. **Sprawdź obciążenie CPU** na Raspberry Pi:
   ```bash
   htop
   ```

### Problem: Strefy nie są synchronizowane

**Objawy:** Zmiany w edytorze nie widoczne w Live View

**Rozwiązanie:**
1. Kliknij `Zones → Sync to Backend`
2. Poczekaj na potwierdzenie
3. Odśwież Live View: F5

---

## Skróty klawiszowe

| Skrót | Akcja |
|-------|-------|
| `F5` | Odśwież wszystkie dane |
| `Ctrl+O` | Otwórz okno połączenia |
| `Ctrl+Q` | Zamknij aplikację |

---

## Najlepsze praktyki

### Bezpieczeństwo
- Testuj system przed wdrożeniem produkcyjnym
- Używaj Emergency Stop tylko w nagłych wypadkach
- Regularnie sprawdzaj Event Log
- Konfiguruj strefy z marginesem bezpieczeństwa
- Nie używaj systemu jako jedynego zabezpieczenia

### Konfiguracja stref
- Nazywaj strefy opisowo, np. "Prasa_Strefa_Krytyczna"
- Dodaj opisy do każdej strefy
- Używaj hierarchii typów: Critical, Danger, Warning, Safe
- Unikaj nakładania się stref tego samego typu
- Zapisuj konfigurację regularnie

### Monitorowanie
- Włącz Auto-Refresh w Event Log
- Sprawdzaj zakładkę Statistics codziennie
- Eksportuj dane do analizy co tydzień
- Reaguj na zdarzenia krytyczne natychmiast

### Konserwacja
- Czyść kamerę regularnie
- Sprawdzaj połączenie codziennie
- Aktualizuj system co miesiąc
- Testuj Emergency Stop co tydzień

---

## Wsparcie i pomoc

### Dokumentacja
- **README.md** - Przegląd projektu
- **installation.md** - Instalacja
- **zone_editor_guide.md** - Edytor stref
- **API docs** - http://raspberrypi.local:8000/docs

### Logi
- Backend: `backend/logs/backend.log`
- Frontend: `frontend/logs/frontend.log`
