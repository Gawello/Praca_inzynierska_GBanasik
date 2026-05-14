# Video Processing Pipeline - Integration Complete

## Overview

The main video processing pipeline has been successfully integrated into the backend system. This creates a complete end-to-end flow from camera capture through detection, zone analysis, and safety actions.

## Architecture

```
┌──────────────┐
│    Camera    │
│   Handler    │
└──────┬───────┘
       │ Frame
       ▼
┌──────────────┐
│     YOLO     │
│   Detector   │
└──────┬───────┘
       │ Detections
       ▼
┌──────────────┐
│     Zone     │
│   Analyzer   │
└──────┬───────┘
       │ Violations
       ▼
┌──────────────┐
│    Action    │
│   Handler    │
├──────────────┤
│ • Relay      │
│ • Buzzer     │
│ • LED        │
│ • Logging    │
└──────────────┘
```

## Key Components

### 1. VideoProcessor Class (`backend/video_processor.py`)

Main class that orchestrates the entire pipeline:

```python
class VideoProcessor:
    def __init__(
        self,
        camera: CameraHandler,
        detector: YOLODetector,
        zone_analyzer: ZoneAnalyzer,
        gpio_controller: GPIOController,
        event_logger: EventLogger
    )
```

**Key Methods:**
- `start()` - Start processing in background thread
- `stop()` - Stop processing and cleanup
- `pause()` / `resume()` - Pause/resume processing
- `get_current_frame_with_overlay()` - Get frame with zones and detections drawn
- `get_status()` - Get current processing status
- `get_performance_stats()` - Get FPS and timing metrics

**Processing Loop:**
```python
def _processing_loop(self):
    while self.running:
        # 1. Read frame from camera
        ret, frame = self.camera.read()

        # 2. Perform person detection
        detections = self.detector.detect_persons(frame)

        # 3. Analyze zones for violations
        violations = self.zone_analyzer.analyze(detections)

        # 4. Handle violations (trigger actions)
        if violations:
            self._handle_violations(violations, frame)
```

### 2. Backend Main Integration (`backend/main.py`)

The main FastAPI application now:

1. **Initializes all components on startup:**
   - Camera Handler
   - YOLO Detector
   - Zone Analyzer
   - GPIO Controller
   - Event Logger
   - **Video Processor** (NEW)

2. **Starts the video processing pipeline:**
   ```python
   video_processor = VideoProcessor(
       camera=camera,
       detector=detector,
       zone_analyzer=zone_analyzer,
       gpio_controller=gpio_controller,
       event_logger=event_logger
   )
   video_processor.start()
   ```

3. **Properly shuts down on exit:**
   ```python
   @app.on_event("shutdown")
   async def shutdown_event():
       if video_processor:
           video_processor.stop()
   ```

### 3. New API Endpoints

#### Processing Status
- **GET `/api/processing/status`** - Get video processor status
  ```json
  {
    "running": true,
    "paused": false,
    "fps": 28.5,
    "processing_time_ms": 35.2,
    "active_relay": false,
    "active_buzzer": false,
    "num_detections": 2,
    "num_violations": 0
  }
  ```

#### Performance Metrics
- **GET `/api/processing/performance`** - Get performance statistics
  ```json
  {
    "fps": 28.5,
    "processing_time_ms": 35.2,
    "detection_time_ms": 25.8,
    "camera_fps": 30.0
  }
  ```

#### Current Detections
- **GET `/api/detections`** - Get current frame detections
  ```json
  {
    "detections": [
      {
        "class_id": 0,
        "class_name": "person",
        "confidence": 0.85,
        "bbox": [100, 150, 300, 450]
      }
    ],
    "count": 1
  }
  ```

#### Current Violations
- **GET `/api/violations`** - Get current zone violations
  ```json
  {
    "violations": [
      {
        "zone_name": "Critical_Zone_1",
        "zone_type": "critical",
        "persons_in_zone": 1,
        "should_trigger_relay": true,
        "should_trigger_alarm": true
      }
    ],
    "count": 1
  }
  ```

#### Video Frame
- **GET `/api/frame?overlay=true`** - Get current frame as JPEG
  - `overlay=true` - Include zones and detections (default)
  - `overlay=false` - Raw camera frame
  - Returns: JPEG image with proper cache-control headers

#### Processing Control
- **POST `/api/processing/pause`** - Pause video processing
- **POST `/api/processing/resume`** - Resume video processing

## Safety Actions

The system automatically triggers actions based on zone violations:

### Zone Type Behaviors

| Zone Type | Relay (Line Stop) | Alarm (Buzzer+LED) | Event Logging |
|-----------|-------------------|---------------------|---------------|
| **CRITICAL** | YES | YES | YES |
| **DANGER** | NO | YES | YES |
| **WARNING** | NO | NO | YES |
| **SAFE** | NO | NO | NO |

### Action Flow

```python
def _handle_violations(self, violations):
    needs_relay = any(v.should_trigger_relay for v in violations)
    needs_alarm = any(v.should_trigger_alarm for v in violations)
    needs_logging = any(v.should_log for v in violations)

    if needs_relay:
        self._activate_relay()  # Stop production line

    if needs_alarm:
        self._activate_alarm()  # Buzzer + Red LED

    if needs_logging:
        for violation in violations:
            self._log_violation(violation, frame)
```

### Alarm States

**Relay Active (Production Line Stopped):**
- Relay GPIO pin set HIGH
- Log: "RELAY ACTIVATED - Production line stopped!"

**Alarm Active (Buzzer + LED):**
- Buzzer GPIO pin set HIGH
- Red LED GPIO pin set HIGH
- Green LED GPIO pin set LOW
- Log: "Alarm activated"

**All Clear:**
- Relay deactivated
- Buzzer OFF
- Red LED OFF
- Green LED ON
- Log: "Relay deactivated - Production resumed"

## Thread Safety

All shared data is protected with locks:

```python
# Frame data
self.frame_lock = threading.Lock()

with self.frame_lock:
    self.current_frame = frame.copy()
    self.current_detections = detections
    self.current_violations = violations

# Alarm state
self.alarm_lock = threading.Lock()

with self.alarm_lock:
    if not self.active_relay:
        self.gpio.activate_relay()
        self.active_relay = True
```

## Performance Monitoring

The system tracks real-time performance metrics:

- **FPS** - Frames processed per second
- **Processing Time** - Total time per frame (ms)
- **Detection Time** - YOLO inference time (ms)
- **Camera FPS** - Actual camera capture rate

Example output:
```
Processing: FPS=28.5, Detection=25.8ms, Total=35.2ms
```

## Event Logging

All violations are automatically logged to the database:

```python
def _log_violation(self, violation, frame):
    event_id = self.event_logger.log_zone_violation(
        violation=violation,
        frame=frame,
        trigger_relay=self.active_relay,
        trigger_buzzer=self.active_buzzer,
        additional_detections=all_detections
    )
```

**Logged Information:**
- Timestamp
- Zone name and type
- Number of persons detected
- Bounding boxes of all detections
- Actions triggered (relay, buzzer)
- Frame snapshot (saved to disk)

## Frontend Integration

The frontend can now:

1. **Display live video feed:**
   ```python
   # In LiveViewWidget
   response = requests.get(f"{backend_url}/api/frame?overlay=true")
   image_data = response.content
   pixmap = QPixmap()
   pixmap.loadFromData(image_data)
   self.video_label.setPixmap(pixmap)
   ```

2. **Monitor processing status:**
   ```python
   status = api_client.get_processing_status()
   # Update UI with FPS, detections, violations
   ```

3. **Control processing:**
   ```python
   api_client.pause_processing()
   api_client.resume_processing()
   ```

4. **View current detections and violations:**
   ```python
   detections = api_client.get_current_detections()
   violations = api_client.get_current_violations()
   ```

## Testing

### Manual Testing

1. **Start backend:**
   ```bash
   cd backend
   python main.py
   ```

2. **Check logs for successful startup:**
   ```
   INFO: System initialized successfully!
   INFO: Camera FPS: 30
   INFO: Detection device: cpu
   INFO: Video processor running: True
   ```

3. **Test frame endpoint:**
   ```bash
   curl http://localhost:8000/api/frame > test_frame.jpg
   ```

4. **Test status endpoint:**
   ```bash
   curl http://localhost:8000/api/processing/status
   ```

### Expected Behavior

1. **No person in zones:**
   - Green LED ON
   - Buzzer OFF
   - Relay OFF
   - No violations logged

2. **Person enters WARNING zone:**
   - Event logged to database
   - No alarm
   - No line stop

3. **Person enters DANGER zone:**
   - Event logged
   - Buzzer + Red LED activated
   - No line stop

4. **Person enters CRITICAL zone:**
   - Event logged
   - Buzzer + Red LED activated
   - **Relay activated (line stopped)**
   - Log: "RELAY ACTIVATED"

5. **Person leaves CRITICAL zone:**
   - Relay deactivated
   - Alarm cleared
   - Green LED ON
   - Log: "Production resumed"

## Configuration

Key configuration options in `.env`:

```bash
# Camera
CAMERA_SOURCE=0
CAMERA_WIDTH=640
CAMERA_HEIGHT=480
CAMERA_FPS=30

# Detection
DETECTION_CONFIDENCE_THRESHOLD=0.5
DETECTION_MODEL_PATH=models/yolov8n.pt

# GPIO
GPIO_RELAY_PIN=17
GPIO_BUZZER_PIN=27
GPIO_LED_RED_PIN=22
GPIO_LED_GREEN_PIN=23

# Performance
PROCESSING_SKIP_FRAMES=0  # Process every frame
```

## Next Steps

1. **Testing on Raspberry Pi:**
   - Deploy to actual hardware
   - Test GPIO actions
   - Measure performance (FPS)
   - Optimize if needed

2. **Frontend Live View:**
   - Implement continuous frame polling
   - Add WebSocket support for real-time updates (optional)
   - Display detections and violations overlay

3. **Performance Optimization:**
   - Frame skipping if FPS too low
   - Lower resolution for faster processing
   - Use YOLOv8n (nano) model for speed

4. **Component Recognition (Phase 2):**
   - Generate synthetic dataset with BlenderProc
   - Train YOLO model for components
   - Integrate component detection into pipeline

## Summary

Completed:
- Main video processing pipeline
- Integration with FastAPI backend
- Zone-based safety actions
- Event logging to database
- Real-time performance monitoring
- REST API for frontend
- Thread-safe concurrent processing
- Lifecycle management (startup/shutdown)
