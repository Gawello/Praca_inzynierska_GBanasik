# Instrukcja obsługi edytora stref

## Przegląd

Edytor stref pozwala na graficzną konfigurację obszarów monitorowanych na obrazie z kamery. Strefy są definiowane jako wielokąty rysowane bezpośrednio na podglądzie z kamery.

---

## Typy stref

System obsługuje 4 typy stref z różnymi poziomami reakcji:

### 1. CRITICAL (Krytyczna) - Czerwona
**Reakcja:**
- Zatrzymanie linii produkcyjnej (relay)
- Alarm dźwiękowy (buzzer)
- Alarm wizualny (czerwona LED)
- Zapis zdarzenia do bazy danych
- Zapis ramki wideo

**Zastosowanie:** Obszary bezwzględnie zabronione, gdzie obecność człowieka wymaga natychmiastowego zatrzymania maszyn.

### 2. DANGER (Niebezpieczna) - Pomarańczowa
**Reakcja:**
- Brak zatrzymania linii
- Alarm dźwiękowy (buzzer)
- Alarm wizualny (czerwona LED)
- Zapis zdarzenia do bazy danych
- Zapis ramki wideo

**Zastosowanie:** Obszary niebezpieczne, gdzie obecność człowieka powinna być sygnalizowana, ale nie wymaga zatrzymania produkcji.

### 3. WARNING (Ostrzegawcza) - Żółta
**Reakcja:**
- Brak zatrzymania linii
- Brak alarmu dźwiękowego
- Brak alarmu wizualnego
- Zapis zdarzenia do bazy danych
- Zapis ramki wideo (opcjonalnie)

**Zastosowanie:** Obszary monitorowane statystycznie, np. strefy przejść, gdzie chcemy śledzić ruch bez generowania alarmów.

### 4. SAFE (Bezpieczna) - Zielona
**Reakcja:**
- Detekcje całkowicie ignorowane

**Zastosowanie:** Obszary bezpieczne, gdzie obecność człowieka jest normalna i pożądana (np. strefa operatora, punkty obsługi).

---

## Interfejs edytora

### Panel rysowania (lewy)

#### Obszar rysowania
- Wyświetla podgląd z kamery
- Pozwala na rysowanie wielokątów
- Pokazuje wszystkie zdefiniowane strefy z kolorami

#### Kontrolki rysowania
- **Draw New Zone** - rozpocznij rysowanie nowej strefy
- **Finish Drawing** - zakończ rysowanie (wymaga min. 3 punktów)
- **Cancel** - anuluj bieżące rysowanie

### Panel konfiguracji (prawy)

#### Zone Properties
- **Name** - nazwa strefy (unikalna)
- **Type** - typ strefy (Critical/Danger/Warning/Safe)
- **Enabled** - czy strefa jest aktywna
- **Description** - opcjonalny opis strefy

#### Zones (lista)
- Wyświetla wszystkie zdefiniowane strefy
- Kliknij aby wybrać strefę do edycji
- Pokazuje status (enabled/disabled)

#### Akcje na strefach
- **Delete** - usuń wybraną strefę
- **Update** - zaktualizuj właściwości wybranej strefy

#### File (operacje na plikach)
- **Save Zones** - zapisz konfigurację stref do pliku JSON
- **Load Zones** - wczytaj konfigurację z pliku JSON

---

## Instrukcja użycia

### 1. Rysowanie nowej strefy

#### Krok 1: Rozpocznij rysowanie
1. Kliknij **Draw New Zone**
2. Wprowadź nazwę strefy (np. "Strefa_Prasy")
3. Wybierz typ strefy z menu rozwijanego

#### Krok 2: Narysuj wielokąt
1. Kliknij na obrazie aby dodać punkt wielokąta
2. Każde kliknięcie dodaje kolejny wierzchołek
3. Rysuj wokół obszaru, który chcesz oznaczyć
4. Minimalna liczba punktów: **3**

#### Krok 3: Zakończ rysowanie
1. Gdy narysowałeś wszystkie punkty, kliknij **Finish Drawing**
2. Strefa zostanie zapisana i pojawi się na liście

**Wskazówki:**
- Rysuj w kolejności zgodnej lub przeciwnej do ruchu wskazówek zegara
- Unikaj przecinających się krawędzi
- Dla prostokątów: kliknij 4 rogi
- Dla bardziej złożonych kształtów: dodaj więcej punktów

### 2. Edycja istniejącej strefy

#### Zmiana właściwości
1. Kliknij strefę na liście
2. Zmień nazwę, typ, opis lub status enabled/disabled
3. Kliknij **Update** aby zatwierdzić zmiany

#### Przesuwanie wierzchołków
1. Kliknij strefę na liście aby ją wybrać
2. Wierzchołki zostaną podświetlone białymi punktami
3. Kliknij i przeciągnij wierzchołek aby zmienić kształt strefy
4. Zmiany są zapisywane automatycznie

### 3. Usuwanie strefy

1. Wybierz strefę z listy
2. Kliknij **Delete**
3. Potwierdź usunięcie w oknie dialogowym

### 4. Zapisywanie i wczytywanie konfiguracji

#### Zapis do pliku
1. Kliknij **Save Zones**
2. Wybierz lokalizację i nazwę pliku (*.json)
3. Plik zawiera wszystkie strefy z ich konfiguracją

#### Wczytanie z pliku
1. Kliknij **Load Zones**
2. Wybierz plik JSON z konfiguracją
3. Obecne strefy zostaną zastąpione wczytanymi

**Format pliku JSON:**
```json
[
  {
    "name": "Zone_1",
    "polygon": [[100, 100], [400, 100], [400, 300], [100, 300]],
    "zone_type": "critical",
    "enabled": true,
    "description": "Główna strefa niebezpieczna przy prasie"
  }
]
```

---

## Najlepsze praktyki

### Projektowanie stref

1. **Rozpocznij od CRITICAL**
   - Najpierw oznacz najbardziej niebezpieczne obszary
   - Użyj CRITICAL tylko tam, gdzie zatrzymanie jest absolutnie konieczne

2. **Używaj hierarchii stref**
   - CRITICAL: Bezpośredni kontakt z maszyną
   - DANGER: Strefa bezpośredniego zagrożenia
   - WARNING: Strefa wejścia/monitoringu
   - SAFE: Strefy operatora

3. **Unikaj nakładania się stref**
   - Jeśli strefy się nakładają, obowiązuje strefa o wyższym priorytecie
   - Priorytet: CRITICAL > DANGER > WARNING > SAFE

4. **Uwzględnij perspektywę kamery**
   - Rysuj strefy z uwzględnieniem kąta widzenia kamery
   - Testuj w rzeczywistych warunkach
   - Dodaj margines bezpieczeństwa

### Nazewnictwo

- **Dobre nazwy:**
  - `Prasa_Strefa_Krytyczna`
  - `Taśma_Wejście`
  - `Robot_Zasięg_Ramienia`

- **Złe nazwy:**
  - `Zone_1`, `Zone_2` (nienformacyjne)
  - `aaa`, `test` (tymczasowe nazwy)

### Opis

Dodawaj opisy zawierające:
- Powód utworzenia strefy
- Typ zagrożenia
- Wymagane działania w przypadku naruszenia

**Przykład:**
```
Strefa bezpośredniego zasięgu ramienia robota.
Wejście wymaga zatrzymania produkcji.
Kontakt: Jan Kowalski (safety officer)
```

---

## Integracja z backendem

### Synchronizacja z systemem

Edytor może pracować w dwóch trybach:

#### 1. Tryb lokalny (offline)
- Strefy przechowywane tylko w pliku JSON
- Do testowania i konfiguracji początkowej
- Nie wymaga działającego backendu

#### 2. Tryb online (z backendem)
- Strefy synchronizowane z backendem przez API
- Zmiany widoczne natychmiast w systemie detekcji
- Wymaga połączenia z Raspberry Pi

### API endpoints (dla zaawansowanych)

```python
GET    /api/zones              # Pobierz wszystkie strefy
POST   /api/zones              # Dodaj nową strefę
PUT    /api/zones/{name}       # Zaktualizuj strefę
DELETE /api/zones/{name}       # Usuń strefę
POST   /api/zones/save         # Zapisz do pliku
POST   /api/zones/load         # Wczytaj z pliku
```

---

## Rozwiązywanie problemów

### Problem: Nie mogę zakończyć rysowania

**Rozwiązanie:** Sprawdź czy masz co najmniej 3 punkty. Jeśli tak, kliknij **Finish Drawing** ponownie.

### Problem: Strefa ma nieprawidłowy kształt

**Rozwiązanie:**
1. Wybierz strefę z listy
2. Przeciągnij wierzchołki do poprawnych pozycji
3. Lub usuń i narysuj ponownie

### Problem: Nie widzę podglądu z kamery

**Rozwiązanie:**
- Sprawdź połączenie z backendem
- Upewnij się, że kamera jest włączona
- Edytor może działać bez podglądu (szare tło)

### Problem: Nie mogę wczytać pliku JSON

**Rozwiązanie:**
- Sprawdź format pliku (zobacz przykład powyżej)
- Upewnij się że plik zawiera poprawny JSON
- Sprawdź czy współrzędne punktów są liczbami całkowitymi

---

## Skróty klawiszowe (przyszła funkcjonalność)

- `Esc` - Anuluj rysowanie
- `Delete` - Usuń wybraną strefę
- `Ctrl+S` - Zapisz strefy
- `Ctrl+O` - Otwórz plik ze strefami

---

## FAQ

**Q: Ile stref mogę utworzyć?**
A: Brak limitu, ale zalecane jest max 10-15 dla czytelności.

**Q: Czy mogę tworzyć strefy "dziurawe" (z wykluczeniami)?**
A: Nie bezpośrednio. Możesz jednak nałożyć strefę SAFE na strefę DANGER.

**Q: Czy strefy działają w nocy/przy złym oświetleniu?**
A: Strefy są geometryczne i niezależne od oświetlenia. Detekcja osób może być gorsza.

**Q: Jak przetestować strefę bez uruchamiania alarmu?**
A: Ustaw strefę jako WARNING lub SAFE do testów.

**Q: Czy mogę eksportować strefy do innych formatów?**
A: Obecnie tylko JSON. W przyszłości planowane CSV, XML.

---

## Dodatkowe informacje

- Dokumentacja API: http://<raspberry-pi-ip>:8000/docs
