# Algorytm detekcji obiektów i analizy stref niebezpiecznych

## 1. Wprowadzenie

Algorytm detekcji stanowi rdzeń systemu wizyjnego i składa się z trzech głównych etapów:
1. **Detekcja obiektów** - wykrywanie ludzi i komponentów w obrazie (YOLO)
2. **Analiza stref** - sprawdzanie kolizji obiektów ze strefami niebezpiecznymi
3. **Podejmowanie decyzji** - triggerowanie odpowiednich akcji bezpieczeństwa

Cały proces działa w czasie rzeczywistym w pętli przetwarzania wideo z częstotliwością 10-25 FPS w zależności od platformy sprzętowej.

## 2. Architektura algorytmu

### 2.1. Schemat blokowy ogólny

```
┌─────────────────────────────────────────────────────────────┐
│                    GŁÓWNA PĘTLA PRZETWARZANIA                │
└─────────────────────────────────────────────────────────────┘
                              │
                              ↓
┌─────────────────────────────────────────────────────────────┐
│  ETAP 1: AKWIZYCJA RAMKI                                    │
│  ┌────────────┐                                             │
│  │  Camera    │ → read() → frame (640x480x3 BGR)           │
│  │  Handler   │                                             │
│  └────────────┘                                             │
└─────────────────────────────────────────────────────────────┘
                              │
                              ↓
┌─────────────────────────────────────────────────────────────┐
│  ETAP 2: DETEKCJA OBIEKTÓW (YOLO)                          │
│  ┌────────────────────────────────────────────────────────┐│
│  │  Pre-processing:                                        ││
│  │  - Resize 640x640                                       ││
│  │  - Normalizacja [0-255] → [0-1]                        ││
│  │  - BGR → RGB conversion                                ││
│  └────────────────────────────────────────────────────────┘│
│                              ↓                               │
│  ┌────────────────────────────────────────────────────────┐│
│  │  YOLO Neural Network Inference                         ││
│  │  - Input: 640x640x3                                    ││
│  │  - Backbone: CSPDarknet                                ││
│  │  - Neck: PAN                                           ││
│  │  - Head: Detection heads (3 scales)                    ││
│  │  - Output: [num_detections, 85] tensor                ││
│  └────────────────────────────────────────────────────────┘│
│                              ↓                               │
│  ┌────────────────────────────────────────────────────────┐│
│  │  Post-processing:                                       ││
│  │  - Confidence filtering (> 0.5)                        ││
│  │  - NMS (IoU threshold 0.45)                            ││
│  │  - Coordinate scaling (640x640 → 640x480)              ││
│  │  - Class filtering (person = class 0)                  ││
│  └────────────────────────────────────────────────────────┘│
│                              ↓                               │
│           List[Detection] (bbox, class, confidence)          │
└─────────────────────────────────────────────────────────────┘
                              │
                              ↓
┌─────────────────────────────────────────────────────────────┐
│  ETAP 3: ANALIZA STREF                                      │
│  ┌────────────────────────────────────────────────────────┐│
│  │  For each zone:                                         ││
│  │    For each detection:                                  ││
│  │      if bbox_intersects_polygon(detection, zone):      ││
│  │        if not in_cooldown:                             ││
│  │          create ZoneViolation                          ││
│  └────────────────────────────────────────────────────────┘│
│                              ↓                               │
│           List[ZoneViolation] (zone, detection, timestamp)   │
└─────────────────────────────────────────────────────────────┘
                              │
                              ↓
┌─────────────────────────────────────────────────────────────┐
│  ETAP 4: PODEJMOWANIE DECYZJI                               │
│  ┌────────────────────────────────────────────────────────┐│
│  │  Analiza wszystkich naruszeń:                          ││
│  │                                                         ││
│  │  CRITICAL zone? → activate_relay() + alarm() + log()   ││
│  │  DANGER zone?   → alarm() + log()                      ││
│  │  WARNING zone?  → log()                                ││
│  │  SAFE zone?     → ignore                               ││
│  └────────────────────────────────────────────────────────┘│
│                              ↓                               │
│  GPIO Actions + Database Logging + Status Update            │
└─────────────────────────────────────────────────────────────┘
```

## 3. Algorytm detekcji YOLO (YOLOv8)

### 3.1. Architektura sieci neuronowej

**Model:** YOLOv8n (nano) - zoptymalizowany dla urządzeń brzegowych

```
INPUT (640x640x3)
    ↓
┌─────────────────────────────────────┐
│  BACKBONE (CSPDarknet53)            │
│  - Feature extraction               │
│  - Multi-scale features:            │
│    • P3: 80x80 (small objects)      │
│    • P4: 40x40 (medium objects)     │
│    • P5: 20x20 (large objects)      │
└─────────────────────────────────────┘
    ↓
┌─────────────────────────────────────┐
│  NECK (PAN - Path Aggregation)      │
│  - Feature fusion                   │
│  - Bottom-up + Top-down paths       │
└─────────────────────────────────────┘
    ↓
┌─────────────────────────────────────┐
│  HEAD (Detection Heads)             │
│  - 3 detection heads (P3, P4, P5)   │
│  - Anchor-free detection            │
│  - Per-pixel predictions            │
└─────────────────────────────────────┘
    ↓
OUTPUT: [N_detections, 85]
  - 4 bbox coords (x, y, w, h)
  - 1 objectness score
  - 80 class probabilities (COCO)
```

### 3.2. Proces detekcji krok po kroku

#### Krok 1: Pre-processing

```python
def preprocess_frame(frame: np.ndarray) -> np.ndarray:
    """
    Przygotowanie ramki do inferencji YOLO.

    Input: frame (H, W, 3) BGR uint8 [0-255]
    Output: tensor (1, 3, 640, 640) RGB float32 [0-1]
    """

    # 1. Resize z zachowaniem aspect ratio (letterbox)
    #    Jeśli frame jest 640x480, dodaje padding do 640x640
    resized = letterbox_resize(frame, target_size=640)

    # 2. Konwersja BGR → RGB
    rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)

    # 3. Normalizacja [0-255] → [0-1]
    normalized = rgb.astype(np.float32) / 255.0

    # 4. Zmiana wymiarów (H,W,C) → (C,H,W)
    transposed = np.transpose(normalized, (2, 0, 1))

    # 5. Dodanie batch dimension (C,H,W) → (1,C,H,W)
    batched = np.expand_dims(transposed, axis=0)

    return batched
```

#### Krok 2: Forward Pass (Inferencja)

```python
def forward_pass(input_tensor: np.ndarray) -> np.ndarray:
    """
    Propagacja w przód przez sieć neuronową.

    Input: (1, 3, 640, 640)
    Output: (1, N_predictions, 85)

    N_predictions ≈ 8400 (suma z 3 skal: 80x80 + 40x40 + 20x20)
    85 = 4 (bbox) + 1 (objectness) + 80 (classes)
    """

    # PyTorch/ONNX inference (abstrakcja - wykonywane przez Ultralytics)
    with torch.no_grad():
        predictions = model(input_tensor)

    # predictions shape: (1, 8400, 85)
    # gdzie każdy wiersz to:
    #   [x_center, y_center, width, height, objectness, class_0, ..., class_79]

    return predictions
```

#### Krok 3: Post-processing (NMS)

```python
def postprocess_predictions(
    predictions: np.ndarray,
    conf_threshold: float = 0.5,
    iou_threshold: float = 0.45,
    target_classes: List[int] = [0]  # 0 = person
) -> List[Detection]:
    """
    Przetwarzanie surowych predykcji do finalnych detekcji.

    1. Filtrowanie po confidence
    2. Filtrowanie po klasie
    3. Non-Maximum Suppression (NMS)
    4. Skalowanie współrzędnych
    """

    detections = []

    # 1. FILTROWANIE PO CONFIDENCE
    # Bierzemy tylko predykcje z objectness > conf_threshold
    mask = predictions[:, 4] > conf_threshold
    filtered_preds = predictions[mask]

    # 2. FILTROWANIE PO KLASIE
    # Dla każdej predykcji bierzemy klasę z najwyższym prawdopodobieństwem
    class_probs = filtered_preds[:, 5:]  # shape: (N, 80)
    class_ids = np.argmax(class_probs, axis=1)
    class_confs = np.max(class_probs, axis=1)

    # Filtrujemy tylko wybrane klasy (np. person = 0)
    class_mask = np.isin(class_ids, target_classes)
    filtered_preds = filtered_preds[class_mask]
    class_ids = class_ids[class_mask]
    class_confs = class_confs[class_mask]

    if len(filtered_preds) == 0:
        return []

    # 3. KONWERSJA BBOX (x_center, y_center, w, h) → (x1, y1, x2, y2)
    boxes = xywh_to_xyxy(filtered_preds[:, :4])

    # 4. NON-MAXIMUM SUPPRESSION
    # Eliminacja duplikatów (overlapping boxes dla tego samego obiektu)
    keep_indices = nms(boxes, class_confs, iou_threshold)

    # 5. SKALOWANIE WSPÓŁRZĘDNYCH
    # Z rozmiaru modelu (640x640) do rozmiaru ramki (640x480)
    scale_x = original_width / 640
    scale_y = original_height / 640

    for idx in keep_indices:
        x1, y1, x2, y2 = boxes[idx]

        # Skalowanie
        x1 *= scale_x
        x2 *= scale_x
        y1 *= scale_y
        y2 *= scale_y

        # Clipping do granic ramki
        x1 = max(0, min(x1, original_width))
        x2 = max(0, min(x2, original_width))
        y1 = max(0, min(y1, original_height))
        y2 = max(0, min(y2, original_height))

        detection = Detection(
            class_id=int(class_ids[idx]),
            class_name=class_names[class_ids[idx]],
            confidence=float(class_confs[idx]),
            bbox=(x1, y1, x2, y2)
        )
        detections.append(detection)

    return detections
```

### 3.3. Non-Maximum Suppression (NMS)

**Cel:** Eliminacja duplikatów - gdy kilka bounding boxów wykrywa ten sam obiekt.

**Algorytm NMS:**

```python
def nms(boxes: np.ndarray, scores: np.ndarray, iou_threshold: float) -> List[int]:
    """
    Non-Maximum Suppression.

    Args:
        boxes: (N, 4) array of [x1, y1, x2, y2]
        scores: (N,) array of confidence scores
        iou_threshold: IoU threshold (default 0.45)

    Returns:
        List of indices to keep
    """

    # 1. Sortowanie po confidence (malejąco)
    sorted_indices = np.argsort(scores)[::-1]

    keep = []

    while len(sorted_indices) > 0:
        # 2. Bierzemy box z najwyższym confidence
        current_idx = sorted_indices[0]
        keep.append(current_idx)

        if len(sorted_indices) == 1:
            break

        # 3. Obliczamy IoU z pozostałymi boxami
        current_box = boxes[current_idx]
        other_boxes = boxes[sorted_indices[1:]]

        ious = compute_iou(current_box, other_boxes)

        # 4. Usuwamy boxy z IoU > threshold (duplikaty)
        #    Zostają tylko boxy z IoU <= threshold (różne obiekty)
        mask = ious <= iou_threshold
        sorted_indices = sorted_indices[1:][mask]

    return keep


def compute_iou(box: np.ndarray, boxes: np.ndarray) -> np.ndarray:
    """
    Oblicza IoU (Intersection over Union) między jednym boxem a wieloma.

    IoU = Area of Intersection / Area of Union
    """

    x1, y1, x2, y2 = box

    # Współrzędne przecięcia
    inter_x1 = np.maximum(x1, boxes[:, 0])
    inter_y1 = np.maximum(y1, boxes[:, 1])
    inter_x2 = np.minimum(x2, boxes[:, 2])
    inter_y2 = np.minimum(y2, boxes[:, 3])

    # Powierzchnia przecięcia
    inter_width = np.maximum(0, inter_x2 - inter_x1)
    inter_height = np.maximum(0, inter_y2 - inter_y1)
    inter_area = inter_width * inter_height

    # Powierzchnia unii
    box_area = (x2 - x1) * (y2 - y1)
    boxes_area = (boxes[:, 2] - boxes[:, 0]) * (boxes[:, 3] - boxes[:, 1])
    union_area = box_area + boxes_area - inter_area

    # IoU
    iou = inter_area / (union_area + 1e-6)  # epsilon dla stabilności

    return iou
```

**Przykład działania NMS:**

```
Przed NMS (3 detections dla jednej osoby):
  Box A: (100, 100, 200, 300) conf=0.92
  Box B: (105, 98, 198, 295) conf=0.87  <- overlap z A (IoU=0.82)
  Box C: (450, 200, 550, 400) conf=0.75  <- różny obiekt

Po NMS (iou_threshold=0.45):
  Box A: (100, 100, 200, 300) conf=0.92  -> kept
  Box B: REMOVED (IoU=0.82 > 0.45)
  Box C: (450, 200, 550, 400) conf=0.75  -> kept
```

### 3.4. Charakterystyka detekcji

**Klasy COCO (80 klas):**
- 0: person ← **wykorzystywana w systemie**
- 1-79: inne obiekty (car, bicycle, dog, etc.)

**Metryki detekcji:**
- **Precision:** 0.85-0.95 (dla class "person" w dobrych warunkach)
- **Recall:** 0.80-0.90
- **mAP@0.5:** ~0.50 (YOLOv8n na COCO)
- **Inference time:** 50-100ms (CPU Raspberry Pi 4)

**Ograniczenia:**
- Problemy z okluzją (częściowe zasłonięcie)
- False positives przy trudnym oświetleniu
- Mniejsza dokładność przy małych obiektach (< 32x32 px)
- Brak rozróżnienia na "całe ciało" vs "fragment ciała"

## 4. Algorytm analizy stref geometrycznych

### 4.1. Reprezentacja stref

Strefy niebezpieczne są definiowane jako **wielokąty** (polygony) w przestrzeni 2D obrazu.

**Struktura danych:**

```python
@dataclass
class DangerZone:
    name: str                        # "Zone_Critical_1"
    polygon: List[Tuple[int, int]]   # [(x1,y1), (x2,y2), (x3,y3), ...]
    zone_type: str                   # "critical" | "danger" | "warning" | "safe"
    enabled: bool                    # True/False
    description: str                 # Opis opcjonalny
```

**Typy stref i przypisane akcje:**

| Typ | Kolor | Relay | Buzzer | LED | Log |
|-----|-------|-------|--------|-----|-----|
| CRITICAL | Czerwony (0,0,255) | TAK | TAK | Red | TAK |
| DANGER | Pomarańczowy (0,140,255) | NIE | TAK | Red | TAK |
| WARNING | Żółty (0,255,255) | NIE | NIE | - | TAK |
| SAFE | Zielony (0,255,0) | NIE | NIE | - | NIE |

### 4.2. Algorytm Point-in-Polygon (Ray Casting)

**Problem:** Sprawdzić, czy punkt (x, y) znajduje się wewnątrz wielokąta.

**Algorytm Ray Casting:**
1. Wyślij promień z punktu w dowolnym kierunku (np. poziomo w prawo)
2. Policz liczbę przecięć promienia z krawędziami wielokąta
3. Jeśli liczba przecięć jest **nieparzysta** → punkt WEWNĄTRZ
4. Jeśli liczba przecięć jest **parzysta** → punkt NA ZEWNĄTRZ

**Implementacja:**

```python
@staticmethod
def point_in_polygon(point: Tuple[float, float], polygon: List[Tuple[int, int]]) -> bool:
    """
    Sprawdza czy punkt (x, y) jest wewnątrz wielokąta.

    Algorytm: Ray Casting
    Złożoność: O(n), gdzie n = liczba wierzchołków
    """

    x, y = point
    n = len(polygon)
    inside = False

    # Iteracja po krawędziach wielokąta
    p1x, p1y = polygon[0]

    for i in range(1, n + 1):
        p2x, p2y = polygon[i % n]  # Następny wierzchołek (z zawinięciem)

        # Sprawdzenie czy promień przecina krawędź (p1 → p2)
        if y > min(p1y, p2y):           # Punkt powyżej dolnego końca
            if y <= max(p1y, p2y):       # Punkt poniżej górnego końca
                if x <= max(p1x, p2x):   # Punkt na lewo od prawego końca

                    # Obliczenie przecięcia promienia z krawędzią
                    if p1y != p2y:
                        xinters = (y - p1y) * (p2x - p1x) / (p2y - p1y) + p1x

                    # Jeśli promień przecina krawędź, toggle 'inside'
                    if p1x == p2x or x <= xinters:
                        inside = not inside

        # Przejdź do następnej krawędzi
        p1x, p1y = p2x, p2y

    return inside
```

**Wizualizacja:**

```
Polygon (prostokąt):
  (100,100) ──────── (500,100)
     │                  │
     │    Point A       │
     │    (300,200)     │
     │                  │
  (100,400) ──────── (500,400)

Ray casting z Point A (300, 200):
  Promień: ──────────────────────────→ (w prawo)

  Przecięcia:
    1. Krawędź (500,100)-(500,400): TAK

  Liczba przecięć: 1 (nieparzysta)
  Wynik: Point A WEWNĄTRZ


Point B (50, 200) - na zewnątrz:
  Promień: ──────────────────────────→

  Przecięcia:
    1. Krawędź (100,100)-(100,400): TAK
    2. Krawędź (500,100)-(500,400): TAK

  Liczba przecięć: 2 (parzysta)
  Wynik: Point B NA ZEWNĄTRZ
```

### 4.3. Algorytm Bbox-Polygon Intersection

**Problem:** Sprawdzić, czy bounding box (prostokąt) przecina się z wielokątem.

**Podejście:** Sprawdzamy kilka warunków:
1. Czy którykolwiek **róg** bbox jest wewnątrz polygonu?
2. Czy **środek** bbox jest wewnątrz polygonu?
3. (Opcjonalnie) Czy krawędzie się przecinają?

**Implementacja:**

```python
@staticmethod
def bbox_intersects_polygon(
    bbox: Tuple[float, float, float, float],
    polygon: List[Tuple[int, int]]
) -> bool:
    """
    Sprawdza czy bounding box przecina się z polygonem.

    Args:
        bbox: (x1, y1, x2, y2) - lewy górny i prawy dolny róg
        polygon: Lista wierzchołków wielokąta

    Returns:
        True jeśli bbox intersects polygon
    """

    x1, y1, x2, y2 = bbox

    # STRATEGIA 1: Sprawdź 4 rogi bbox
    corners = [
        (x1, y1),  # Lewy górny
        (x2, y1),  # Prawy górny
        (x1, y2),  # Lewy dolny
        (x2, y2),  # Prawy dolny
    ]

    for corner in corners:
        if ZoneAnalyzer.point_in_polygon(corner, polygon):
            return True  # Przynajmniej jeden róg wewnątrz

    # STRATEGIA 2: Sprawdź środek bbox
    center_x = (x1 + x2) / 2
    center_y = (y1 + y2) / 2

    if ZoneAnalyzer.point_in_polygon((center_x, center_y), polygon):
        return True  # Środek wewnątrz

    # STRATEGIA 3 (opcjonalna): Sprawdź przecięcia krawędzi
    # Możliwe do dodania dla większej dokładności, ale:
    # - Zwiększa złożoność obliczeniową
    # - W większości przypadków strategie 1-2 wystarczają

    return False
```

**Przypadki graniczne:**

```
Przypadek 1: Bbox całkowicie wewnątrz polygonu
  ┌─────────────────────┐
  │  Polygon            │
  │   ┌─────┐           │
  │   │Bbox │           │
  │   └─────┘           │
  └─────────────────────┘
  Wynik: TRUE (wszystkie rogi + środek wewnątrz)

Przypadek 2: Bbox częściowo wewnątrz
  ┌─────────────────────┐
  │  Polygon      ┌─────┼─────┐
  │               │Bbox │     │
  │               └─────┼─────┘
  └─────────────────────┘
  Wynik: TRUE (2 rogi wewnątrz)

Przypadek 3: Bbox na zewnątrz
  ┌─────────────────────┐
  │  Polygon            │
  │                     │
  └─────────────────────┘
                            ┌─────┐
                            │Bbox │
                            └─────┘
  Wynik: FALSE (żaden róg ani środek nie wewnątrz)

Przypadek 4: Bbox otacza polygon (edge case)
  ┌─────────────────────────────┐
  │         Bbox                │
  │    ┌─────────────┐          │
  │    │  Polygon    │          │
  │    └─────────────┘          │
  └─────────────────────────────┘
  Wynik: FALSE z obecną implementacją
  (wymaga sprawdzenia krawędzi - strategia 3)
```

### 4.4. Główna pętla analizy stref

```python
def analyze(self, detections: List[Detection]) -> List[ZoneViolation]:
    """
    Główna funkcja analizy stref.
    Sprawdza każdą detekcję względem każdej strefy.

    Złożoność: O(Z × D × P)
      Z = liczba stref
      D = liczba detekcji
      P = liczba wierzchołków polygonu (średnio ~4-8)

    Dla typowych wartości (Z=3, D=2, P=4): ~24 sprawdzenia/ramka
    """

    violations = []
    current_time = time.time()

    # Iteracja po wszystkich strefach
    for zone in self.zones:

        # Pomijamy wyłączone strefy
        if not zone.enabled:
            continue

        # Pomijamy strefy SAFE (ignorują detekcje)
        if zone.should_ignore_detections():
            continue

        # Iteracja po wszystkich detekcjach
        for detection in detections:

            # Sprawdź kolizję bbox z polygonem
            if self.check_detection(detection, zone):

                # COOLDOWN: Zapobieganie spamowi alarmów
                # Dla danej pary (strefa, klasa_obiektu) triggerujemy tylko raz na N sekund
                violation_key = f"{zone.name}_{detection.class_name}"
                last_time = self.last_violation_time.get(violation_key, 0)

                if current_time - last_time >= self.cooldown_seconds:

                    # Utwórz naruszenie
                    violation = ZoneViolation(
                        zone=zone,
                        detection=detection,
                        timestamp=current_time,
                        violation_type=(
                            "person_in_zone" if detection.class_name == "person"
                            else "component_in_zone"
                        )
                    )

                    violations.append(violation)

                    # Zaktualizuj czas ostatniego naruszenia
                    self.last_violation_time[violation_key] = current_time

                    # Logowanie z odpowiednim poziomem
                    log_level = (
                        logging.CRITICAL if zone.zone_type == ZoneType.CRITICAL
                        else logging.WARNING
                    )

                    logger.log(
                        log_level,
                        f"Zone violation [{zone.zone_type.upper()}]: {zone.name} - "
                        f"{detection.class_name} (conf: {detection.confidence:.2f})"
                    )

    return violations
```

### 4.5. Mechanizm Cooldown

**Cel:** Zapobieganie wielokrotnemu triggerowaniu tego samego alarmu dla tej samej osoby w tej samej strefie.

**Przykład bez cooldown:**
```
Frame 0: Person in Zone_1 → ALARM!
Frame 1: Person in Zone_1 → ALARM!
Frame 2: Person in Zone_1 → ALARM!
...
Frame 60: Person in Zone_1 → ALARM!

Problem: 60 alarmów w 2 sekundy dla jednego zdarzenia
```

**Przykład z cooldown (2s):**
```
Frame 0:  Person in Zone_1 → ALARM! (logged, buzzed)
Frame 1:  Person in Zone_1 → (ignored - cooldown)
Frame 2:  Person in Zone_1 → (ignored - cooldown)
...
Frame 60: Person in Zone_1 → ALARM! (cooldown expired)

Wynik: 2 alarmy w 2 sekundy
```

**Implementacja:**

```python
# Słownik: (zone_name, class_name) → last_trigger_time
self.last_violation_time: Dict[str, float] = {}
self.cooldown_seconds: float = 2.0

# W pętli analizy:
violation_key = f"{zone.name}_{detection.class_name}"
last_time = self.last_violation_time.get(violation_key, 0)

if current_time - last_time >= self.cooldown_seconds:
    # Trigger alarm
    self.last_violation_time[violation_key] = current_time
```

## 5. Algorytm podejmowania decyzji

### 5.1. Mapowanie naruszeń na akcje

```python
def _handle_violations(self, violations: List[ZoneViolation], frame: np.ndarray):
    """
    Podejmowanie decyzji na podstawie wykrytych naruszeń.

    Logika:
      - Jeśli KTÓRYKOLWIEK violation wymaga relay → activate relay
      - Jeśli KTÓRYKOLWIEK violation wymaga alarm → activate alarm
      - Dla KAŻDEGO violation z should_log → log to database
    """

    # Analiza wszystkich naruszeń - zbieranie wymagań
    needs_relay = False
    needs_alarm = False
    needs_logging = False

    for violation in violations:
        if violation.should_trigger_relay:
            needs_relay = True

        if violation.should_trigger_alarm:
            needs_alarm = True

        if violation.should_log:
            needs_logging = True

    # AKCJA 1: RELAY (zatrzymanie linii produkcyjnej)
    if needs_relay:
        self._activate_relay()
    else:
        # Deaktywacja tylko gdy NIE MA naruszeń krytycznych
        if not any(v.should_trigger_relay for v in violations):
            self._deactivate_relay()

    # AKCJA 2: ALARM (buzzer + LED)
    if needs_alarm:
        self._activate_alarm()
    else:
        self._deactivate_alarm()

    # AKCJA 3: LOGGING
    if needs_logging:
        for violation in violations:
            if violation.should_log:
                self._log_violation(violation, frame)
```

### 5.2. Tabela decyzyjna

| Zone Type | Person Detected | Relay | Buzzer | LED Red | LED Green | Log DB |
|-----------|----------------|-------|--------|---------|-----------|--------|
| CRITICAL | YES | **ON** | **ON** | **ON** | OFF | **YES** |
| CRITICAL | NO | OFF | OFF | OFF | ON | - |
| DANGER | YES | - | **ON** | **ON** | OFF | **YES** |
| DANGER | NO | - | OFF | OFF | ON | - |
| WARNING | YES | - | - | - | - | **YES** |
| WARNING | NO | - | - | - | - | - |
| SAFE | YES/NO | - | - | - | - | - |

**Legenda:**
- **ON/YES** = akcja wykonywana
- **OFF/NO** = akcja NIE wykonywana
- **-** = brak zmiany stanu

### 5.3. Akcje GPIO

**Relay (Przekaźnik):**

```python
def _activate_relay(self):
    """Zatrzymanie linii produkcyjnej."""
    with self.alarm_lock:
        if not self.active_relay:
            self.gpio.activate_relay()  # GPIO HIGH
            self.active_relay = True
            logger.critical("RELAY ACTIVATED - Production line stopped!")

def _deactivate_relay(self):
    """Wznowienie linii produkcyjnej."""
    with self.alarm_lock:
        if self.active_relay:
            self.gpio.deactivate_relay()  # GPIO LOW
            self.active_relay = False
            logger.info("Relay deactivated - Production resumed")
```

**Alarm (Buzzer + LED):**

```python
def _activate_alarm(self):
    """Aktywacja alarmu akustyczno-wizualnego."""
    with self.alarm_lock:
        if not self.active_buzzer:
            self.gpio.buzzer_on()       # Buzzer continuous
            self.gpio.led_red_on()      # Red LED ON
            self.gpio.led_green_off()   # Green LED OFF
            self.active_buzzer = True
            logger.warning("Alarm activated")

def _deactivate_alarm(self):
    """Deaktywacja alarmu."""
    with self.alarm_lock:
        if self.active_buzzer:
            self.gpio.buzzer_off()
            self.gpio.led_red_off()
            self.gpio.led_green_on()
            self.active_buzzer = False
            logger.info("Alarm deactivated")
```

### 5.4. Logowanie zdarzeń

```python
def _log_violation(self, violation: ZoneViolation, frame: np.ndarray):
    """
    Zapis naruszenia do bazy danych.

    Zapisywane dane:
      - Timestamp (ms precision)
      - Typ zdarzenia (person_in_zone)
      - Nazwa strefy
      - Typ strefy (critical/danger/warning)
      - Detekcja (bbox, confidence, class)
      - Ramka obrazu (JPEG)
      - Czy triggerowało relay/buzzer
      - Metadata (wszystkie detekcje w ramce)
    """

    event_id = self.event_logger.log_zone_violation(
        violation=violation,
        frame=frame,
        trigger_relay=self.active_relay,
        trigger_buzzer=self.active_buzzer,
        additional_detections=self.current_detections
    )

    if event_id:
        logger.info(f"Logged violation event ID: {event_id}")
```

**Schema bazy danych (SQLite):**

```sql
CREATE TABLE events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    event_type VARCHAR(50),           -- "person_in_zone"
    zone_name VARCHAR(100),            -- "Zone_Critical_1"
    zone_type VARCHAR(20),             -- "critical"
    detection_class VARCHAR(50),       -- "person"
    detection_confidence FLOAT,        -- 0.92
    detection_bbox_x1 FLOAT,
    detection_bbox_y1 FLOAT,
    detection_bbox_x2 FLOAT,
    detection_bbox_y2 FLOAT,
    frame_path VARCHAR(500),           -- "frames/event_123.jpg"
    trigger_relay BOOLEAN,             -- True/False
    trigger_buzzer BOOLEAN,            -- True/False
    metadata JSON                      -- Dodatkowe dane
);
```

## 6. Optymalizacje algorytmu

### 6.1. Zastosowane optymalizacje

1. **Threaded camera capture:**
   - Oddzielny wątek dla I/O kamery
   - Eliminacja blokowania głównej pętli
   - Przyrost wydajności: ~20-30%

2. **Early exit w NMS:**
   - Sortowanie po confidence (najlepsze najpierw)
   - Przerwanie gdy brak kandydatów
   - Redukcja obliczeń: ~40%

3. **Cooldown alerts:**
   - Hash map O(1) lookup
   - Zapobieganie nadmiarowym obliczeniom
   - Redukcja logów: ~95%

4. **Point-in-polygon caching:**
   - Możliwość pre-compute dla statycznych stref
   - Nie zaimplementowane (strefy edytowalne)

### 6.2. Złożoność obliczeniowa

**Całkowita złożoność na ramkę:**

```
T_total = T_preprocessing + T_inference + T_postprocessing + T_zone_analysis + T_actions

T_preprocessing:  O(H × W)                    ≈ 2ms
T_inference:      O(model_complexity)         ≈ 50-100ms (CPU)
T_postprocessing: O(N² × C) dla NMS           ≈ 1-5ms
T_zone_analysis:  O(Z × D × P)                ≈ 0.1-1ms
T_actions:        O(V)                        ≈ 0.1-2ms

Total (Raspberry Pi 4): ~60-110ms (9-16 FPS)
Total (Raspberry Pi 5): ~40-60ms (16-25 FPS)
```

**Gdzie:**
- H, W = wymiary obrazu (640, 480)
- N = liczba raw predictions (~8400)
- C = liczba klas (80)
- Z = liczba stref (typowo 2-5)
- D = liczba detekcji po NMS (typowo 0-5)
- P = liczba wierzchołków polygonu (typowo 4-8)
- V = liczba naruszeń (typowo 0-3)

### 6.3. Możliwe dalsze optymalizacje

1. **Model quantization (INT8):**
   - Redukcja rozmiaru modelu: 6MB → 2MB
   - Przyspieszenie inferencji: 2-3x
   - Wymaga: TensorRT lub OpenVINO

2. **Spatial filtering:**
   - Ograniczenie detekcji do ROI (regions of interest)
   - Pomijanie obszarów gdzie nie ma stref
   - Potencjalne przyspieszenie: 20-40%

3. **Frame skipping przy wysokim obciążeniu:**
   - Adaptacyjne FPS (skip co N-tą ramkę gdy CPU > 80%)
   - Utrzymanie responsywności systemu

4. **Hardware acceleration:**
   - Edge TPU (Google Coral): ~10x przyspieszenie
   - Neural Compute Stick: ~5x przyspieszenie

## 7. Podsumowanie algorytmu

### 7.1. Kluczowe komponenty

1. **YOLO Detection Pipeline:**
   - Pre-processing (resize, normalize)
   - Neural network inference (CSPDarknet + PAN + Detection heads)
   - Post-processing (NMS, filtering, scaling)

2. **Geometric Zone Analysis:**
   - Point-in-polygon (Ray casting)
   - Bbox-polygon intersection
   - Multi-zone, multi-detection checking

3. **Decision Making:**
   - Zone type → Action mapping
   - Cooldown mechanism
   - GPIO control + Database logging

### 7.2. Parametry kluczowe

| Parametr | Wartość | Wpływ |
|----------|---------|-------|
| Confidence threshold | 0.5 | Czułość detekcji (↑ = mniej FP, ↓ = więcej TP) |
| IoU threshold | 0.45 | Eliminacja duplikatów (↑ = więcej duplikatów) |
| Cooldown | 2.0s | Częstotliwość alarmów (↑ = mniej spamu) |
| Input size | 640x640 | Dokładność vs. szybkość (↑ = lepsza acc, wolniejsze) |
| Zone type | critical/danger/warning/safe | Rodzaj reakcji systemu |

### 7.3. Wydajność

**Metryki:**
- **Latencja:** 40-100ms (end-to-end)
- **FPS:** 10-25 (platforma zależna)
- **Precision:** 0.85-0.95 (person detection)
- **Recall:** 0.80-0.90

**Bottleneck:** Inferencja YOLO (~80% czasu przetwarzania)

Algorytm jest zoptymalizowany dla urządzeń brzegowych i zapewnia działanie w czasie rzeczywistym przy akceptowalnej dokładności detekcji.
