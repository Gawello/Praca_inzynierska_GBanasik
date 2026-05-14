# Testing Guide

## Overview

This guide provides step-by-step instructions for testing the complete vision system.

---

## Pre-Testing Checklist

### 1. Hardware Requirements

- [ ] Raspberry Pi 4/5 with power supply
- [ ] USB or CSI camera connected
- [ ] (Optional) GPIO peripherals:
  - Relay module on GPIO 17
  - Buzzer on GPIO 27
  - Red LED on GPIO 22
  - Green LED on GPIO 23

### 2. Software Requirements

- [ ] Python 3.9+ installed
- [ ] All dependencies installed (see `installation.md`)
- [ ] YOLO model downloaded (`models/yolov8n.pt`)
- [ ] Configuration file `.env` created from `.env.example`

### 3. Database Setup

- [ ] SQLite database initialized
- [ ] Database directory has write permissions

---

## Test Suite

### Test 1: Backend Startup

**Purpose:** Verify that the backend starts successfully and initializes all components.

**Steps:**

1. Start the backend:
   ```bash
   cd ~/Praca_inzynierska_GBanasik_308892/backend
   source venv/bin/activate
   python main.py
   ```

2. **Expected output:**
   ```
   ============================================================
   Starting backend
   ============================================================
   INFO: Initializing database...
   INFO: Initializing event logger...
   INFO: Initializing camera...
   INFO: Initializing YOLO detector...
   INFO: Initializing zone analyzer...
   INFO: Initializing GPIO controller...
   INFO: Initializing video processor...
   INFO: Starting video processing...
   ============================================================
   System initialized successfully!
   Camera FPS: 30
   Detection device: cpu
   Number of zones: 0
   GPIO enabled: True
   Video processor running: True
   ============================================================
   INFO: Uvicorn running on http://0.0.0.0:8000
   ```

3. **Check for errors:**
   - "Failed to start camera" → Check camera connection
   - "Failed to load model" → Check YOLO model path
   - "Permission denied" → Check GPIO permissions

**Pass Criteria:**
- Backend starts without errors
- "System initialized successfully!" message appears
- "Video processor running: True"
- Uvicorn server running on port 8000

---

### Test 2: API Health Check

**Purpose:** Verify that the REST API is accessible.

**Steps:**

1. Test health endpoint:
   ```bash
   curl http://localhost:8000/api/health
   ```

2. **Expected output:**
   ```json
   {"status": "healthy"}
   ```

3. Test status endpoint:
   ```bash
   curl http://localhost:8000/api/status
   ```

4. **Expected output:**
   ```json
   {
     "status": "running",
     "camera": {
       "running": true,
       "fps": 30.0
     },
     "detector": {
       "device": "cpu",
       "model_loaded": true
     },
     "zones": {
       "total": 0,
       "enabled": 0
     },
     "gpio": {
       "mock_mode": false,
       "relay_active": false,
       "buzzer_active": false
     }
   }
   ```

**Pass Criteria:**
- Both endpoints return 200 OK
- JSON responses are valid
- camera.running = true
- detector.model_loaded = true

---

### Test 3: Video Frame Capture

**Purpose:** Verify that the video processor is capturing and processing frames.

**Steps:**

1. Get current frame:
   ```bash
   curl http://localhost:8000/api/frame?overlay=true > test_frame.jpg
   ```

2. Open the image:
   ```bash
   xdg-open test_frame.jpg
   ```

3. **Expected result:**
   - Image displays current camera feed
   - FPS counter visible in top-left
   - No errors in backend logs

4. Test raw frame (no overlay):
   ```bash
   curl http://localhost:8000/api/frame?overlay=false > raw_frame.jpg
   ```

**Pass Criteria:**
- JPEG images successfully downloaded
- Images show current camera view
- FPS > 10

---

### Test 4: Processing Status

**Purpose:** Verify that processing metrics are being tracked.

**Steps:**

1. Get processing status:
   ```bash
   curl http://localhost:8000/api/processing/status
   ```

2. **Expected output:**
   ```json
   {
     "running": true,
     "paused": false,
     "fps": 28.5,
     "processing_time_ms": 35.2,
     "active_relay": false,
     "active_buzzer": false,
     "num_detections": 0,
     "num_violations": 0
   }
   ```

3. Get performance stats:
   ```bash
   curl http://localhost:8000/api/processing/performance
   ```

4. **Expected output:**
   ```json
   {
     "fps": 28.5,
     "processing_time_ms": 35.2,
     "detection_time_ms": 25.8,
     "camera_fps": 30.0
   }
   ```

**Pass Criteria:**
- running = true
- fps > 10
- processing_time_ms < 200 (for decent performance)

---

### Test 5: Person Detection

**Purpose:** Verify that YOLO is detecting persons in the camera view.

**Steps:**

1. **Position yourself in front of the camera**

2. Get current detections:
   ```bash
   curl http://localhost:8000/api/detections
   ```

3. **Expected output (when person visible):**
   ```json
   {
     "detections": [
       {
         "class_id": 0,
         "class_name": "person",
         "confidence": 0.85,
         "bbox": [120, 150, 350, 480]
       }
     ],
     "count": 1
   }
   ```

4. **Expected output (when no person visible):**
   ```json
   {
     "detections": [],
     "count": 0
   }
   ```

5. Check frame with detections:
   ```bash
   curl http://localhost:8000/api/frame > detection_frame.jpg
   xdg-open detection_frame.jpg
   ```
   - Should show green bounding box around detected person

**Pass Criteria:**
- Person detected when in view (confidence > 0.5)
- No false positives when person not visible
- Bounding box appears on frame

---

### Test 6: Zone Configuration

**Purpose:** Test zone creation and management via API.

**Steps:**

1. Get current zones:
   ```bash
   curl http://localhost:8000/api/zones
   ```

2. Create a test zone:
   ```bash
   curl -X POST http://localhost:8000/api/zones \
     -H "Content-Type: application/json" \
     -d '{
       "name": "Test_Critical_Zone",
       "polygon": [[100, 100], [400, 100], [400, 400], [100, 400]],
       "zone_type": "critical",
       "enabled": true,
       "description": "Test critical zone"
     }'
   ```

3. **Expected output:**
   ```json
   {
     "status": "success",
     "zone": {
       "name": "Test_Critical_Zone",
       "polygon": [[100, 100], [400, 100], [400, 400], [100, 400]],
       "zone_type": "critical",
       "enabled": true,
       "description": "Test critical zone"
     }
   }
   ```

4. Verify zone appears on frame:
   ```bash
   curl http://localhost:8000/api/frame > zone_frame.jpg
   xdg-open zone_frame.jpg
   ```
   - Should show red rectangle overlay (critical zone)

5. Delete test zone:
   ```bash
   curl -X DELETE http://localhost:8000/api/zones/Test_Critical_Zone
   ```

**Pass Criteria:**
- Zone created successfully
- Zone visible on frame with correct color (red for critical)
- Zone can be retrieved and deleted

---

### Test 7: Zone Violation Detection

**Purpose:** Verify that the system detects when a person enters a zone.

**Steps:**

1. Create a critical zone in the camera view:
   ```bash
   curl -X POST http://localhost:8000/api/zones \
     -H "Content-Type: application/json" \
     -d '{
       "name": "Test_Critical",
       "polygon": [[200, 200], [440, 200], [440, 440], [200, 440]],
       "zone_type": "critical",
       "enabled": true
     }'
   ```

2. **Stay outside the zone**, check violations:
   ```bash
   curl http://localhost:8000/api/violations
   ```
   - Expected: `{"violations": [], "count": 0}`

3. **Move into the zone**, check violations:
   ```bash
   curl http://localhost:8000/api/violations
   ```
   - Expected:
   ```json
   {
     "violations": [
       {
         "zone_name": "Test_Critical",
         "zone_type": "critical",
         "persons_in_zone": 1,
         "should_trigger_relay": true,
         "should_trigger_alarm": true,
         "should_log": true
       }
     ],
     "count": 1
   }
   ```

4. Check processing status:
   ```bash
   curl http://localhost:8000/api/processing/status
   ```
   - Expected: `"active_relay": true`, `"active_buzzer": true`

5. **Move out of zone**, verify alarms clear:
   ```bash
   curl http://localhost:8000/api/processing/status
   ```
   - Expected: `"active_relay": false`, `"active_buzzer": false`

6. Cleanup:
   ```bash
   curl -X DELETE http://localhost:8000/api/zones/Test_Critical
   ```

**Pass Criteria:**
- Violation detected when person in zone
- Relay and buzzer activated for critical zone
- Alarms clear when person leaves zone
- Frame shows red bounding box around person in critical zone

---

### Test 8: Zone Type Behaviors

**Purpose:** Verify that different zone types trigger different actions.

**Test Cases:**

#### 8a. WARNING Zone

```bash
# Create warning zone
curl -X POST http://localhost:8000/api/zones \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Warning_Test",
    "polygon": [[100, 100], [300, 100], [300, 300], [100, 300]],
    "zone_type": "warning",
    "enabled": true
  }'
```

**Enter zone → Check status:**
```bash
curl http://localhost:8000/api/processing/status
```

**Expected:**
- `active_relay`: false
- `active_buzzer`: false
- Event logged to database (but no alarms)

**Pass:** No alarms triggered, only logging

---

#### 8b. DANGER Zone

```bash
# Create danger zone
curl -X POST http://localhost:8000/api/zones \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Danger_Test",
    "polygon": [[350, 100], [550, 100], [550, 300], [350, 300]],
    "zone_type": "danger",
    "enabled": true
  }'
```

**Enter zone → Check status:**

**Expected:**
- `active_relay`: false (no line stop)
- `active_buzzer`: true (alarm active)

**Pass:** Alarm triggered, but no relay activation

---

#### 8c. SAFE Zone

```bash
# Create safe zone
curl -X POST http://localhost:8000/api/zones \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Safe_Test",
    "polygon": [[100, 350], [300, 350], [300, 550], [100, 550]],
    "zone_type": "safe",
    "enabled": true
  }'
```

**Enter zone → Check violations:**

**Expected:**
- `violations`: [] (empty, detections ignored)
- No alarms
- No logging

**Pass:** Detections in safe zone are completely ignored

---

### Test 9: Event Logging

**Purpose:** Verify that violations are logged to the database.

**Steps:**

1. Create a critical zone and trigger a violation (as in Test 7)

2. Get recent events:
   ```bash
   curl http://localhost:8000/api/events?limit=10
   ```

3. **Expected output:**
   ```json
   {
     "events": [
       {
         "id": 1,
         "timestamp": "2025-01-23T10:30:45.123456",
         "event_type": "zone_violation",
         "zone_name": "Test_Critical",
         "severity": "critical",
         "persons_detected": 1,
         "trigger_relay": true,
         "trigger_buzzer": true,
         "frame_path": "snapshots/event_1_20250123_103045.jpg"
       }
     ],
     "count": 1
   }
   ```

4. Verify snapshot was saved:
   ```bash
   ls -l backend/snapshots/
   ```

5. Get event statistics:
   ```bash
   curl http://localhost:8000/api/statistics
   ```

**Pass Criteria:**
- Events appear in database
- Snapshot images saved to disk
- Statistics updated correctly

---

### Test 10: GPIO Control

**Purpose:** Test manual GPIO control via API.

**Uwaga:** Działa tylko na Raspberry Pi z rzeczywistym sprzętem GPIO.

**Steps:**

1. Activate relay manually:
   ```bash
   curl -X POST http://localhost:8000/api/gpio/relay/activate
   ```
   - **Expected:** Relay clicks, production line stops

2. Deactivate relay:
   ```bash
   curl -X POST http://localhost:8000/api/gpio/relay/deactivate
   ```
   - **Expected:** Relay releases

3. Test buzzer:
   ```bash
   curl -X POST "http://localhost:8000/api/gpio/buzzer/beep?duration=1.0"
   ```
   - **Expected:** Buzzer sounds for 1 second

4. Check GPIO status:
   ```bash
   curl http://localhost:8000/api/status
   ```

**Pass Criteria:**
- Relay activates/deactivates on command
- Buzzer beeps with correct duration
- No GPIO errors in logs

---

### Test 11: Processing Control

**Purpose:** Test pause/resume functionality.

**Steps:**

1. Pause processing:
   ```bash
   curl -X POST http://localhost:8000/api/processing/pause
   ```

2. Check status:
   ```bash
   curl http://localhost:8000/api/processing/status
   ```
   - Expected: `"paused": true`

3. Get frame (should still work, but from paused state):
   ```bash
   curl http://localhost:8000/api/frame > paused_frame.jpg
   ```

4. Resume processing:
   ```bash
   curl -X POST http://localhost:8000/api/processing/resume
   ```

5. Check status:
   ```bash
   curl http://localhost:8000/api/processing/status
   ```
   - Expected: `"paused": false`

**Pass Criteria:**
- Processing can be paused and resumed
- Status accurately reflects paused state
- No errors during pause/resume

---

### Test 12: Frontend Integration

**Purpose:** Test the complete system with the frontend application.

**Steps:**

1. Start frontend (in separate terminal):
   ```bash
   cd ~/Praca_inzynierska_GBanasik_308892/frontend
   source venv/bin/activate
   python main.py
   ```

2. **Connect to backend:**
   - Enter backend URL: `http://localhost:8000`
   - Verify: Connected status

3. **Test Live View tab:**
   - Video feed displays
   - FPS counter visible
   - Zones overlay visible
   - Person detection works (green boxes)

4. **Test Zone Configuration tab:**
   - Can draw new zones
   - Can edit existing zones
   - Sync to backend works
   - Save/Load JSON works

5. **Test Event Log tab:**
   - Events appear in table
   - Auto-refresh works
   - Filters work
   - Export to CSV works

6. **Test Statistics tab:**
   - Metrics display correctly
   - Values update in real-time

7. **Test Emergency Stop:**
   - Stop button activates relay
   - Resume button deactivates relay

**Pass Criteria:**
- All frontend features work
- UI updates in real-time
- No connection errors
- Performance acceptable (UI responsive)

---

## Performance Benchmarks

### Target Metrics

| Metric | Target | Acceptable | Poor |
|--------|--------|------------|------|
| **FPS** | > 25 | 15-25 | < 15 |
| **Detection Time** | < 30ms | 30-50ms | > 50ms |
| **Total Processing** | < 40ms | 40-70ms | > 70ms |
| **Camera FPS** | 30 | 20-30 | < 20 |

### Optimization Tips

If performance is poor:

1. **Lower resolution:**
   ```bash
   # In .env
   CAMERA_WIDTH=416
   CAMERA_HEIGHT=416
   ```

2. **Skip frames:**
   ```bash
   # In .env
   PROCESSING_SKIP_FRAMES=2  # Process every 3rd frame
   ```

3. **Increase confidence threshold:**
   ```bash
   # In .env
   DETECTION_CONFIDENCE_THRESHOLD=0.7
   ```

4. **Use smaller YOLO model:**
   ```bash
   # In .env
   DETECTION_MODEL_PATH=models/yolov8n.pt  # Nano version
   ```

---

## Troubleshooting

### Common Issues

#### 1. Camera not found
```
ERROR: Failed to start camera
```
**Solution:**
```bash
# Check available cameras
ls /dev/video*

# Update .env
CAMERA_SOURCE=/dev/video0
```

#### 2. YOLO model not found
```
ERROR: Model file not found
```
**Solution:**
```bash
mkdir -p backend/models
wget https://github.com/ultralytics/assets/releases/download/v0.0.0/yolov8n.pt \
  -O backend/models/yolov8n.pt
```

#### 3. GPIO permission denied
```
ERROR: Permission denied accessing GPIO
```
**Solution:**
```bash
# Add user to gpio group
sudo usermod -a -G gpio $USER

# Or run with sudo (not recommended for production)
sudo python main.py
```

#### 4. Low FPS
```
WARNING: FPS dropped below 10
```
**Solution:** See "Optimization Tips" above

---

## Test Report Template

Use this template to document your test results:

```
### Test Report

**Date:** 2025-01-23
**Tester:** [Your Name]
**Hardware:** Raspberry Pi 4, USB Camera
**Software Version:** 1.0.0

| Test | Status | FPS | Notes |
|------|--------|-----|-------|
| Backend Startup | PASS | - | All components initialized |
| API Health Check | PASS | - | All endpoints responsive |
| Frame Capture | PASS | 28.5 | Good quality |
| Person Detection | PASS | 27.2 | Accurate detections |
| Zone Creation | PASS | - | API works correctly |
| Violation Detection | PASS | - | All zone types work |
| Event Logging | PASS | - | Events saved correctly |
| GPIO Control | PASS | - | Relay/buzzer work |
| Frontend Integration | PASS | - | All features working |

**Performance Summary:**
- Average FPS: 27.5
- Detection Time: 26.8ms
- Total Processing: 36.4ms

**Issues Found:** None

**Recommendations:**
- System ready for production deployment
- Consider adding backup camera
```

---

## Automated Testing (Future)

For continuous integration, create automated tests:

```bash
# backend/tests/test_integration.py
pytest backend/tests/test_integration.py -v
```

**Test Coverage Goals:**
- API endpoints: 100%
- Video processing: 90%
- Zone detection: 95%
- Event logging: 100%

---

## Summary

Complete these tests in order to verify full system functionality:

1. Backend startup
2. API health
3. Frame capture
4. Processing status
5. Person detection
6. Zone configuration
7. Violation detection
8. Zone type behaviors
9. Event logging
10. GPIO control
11. Processing control
12. Frontend integration

Once all tests pass, the system is ready for production deployment!
