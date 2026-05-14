"""Glowny watek przetwarzania wideo (kamera -> detekcja -> strefy -> akcje)."""

import cv2
import numpy as np
import time
import logging
import threading
from typing import Optional, List, Dict
from datetime import datetime

from backend.camera.camera_handler import CameraHandler
from backend.detection.yolo_detector import YOLODetector, Detection
from backend.detection.zone_analyzer import ZoneAnalyzer, ZoneViolation
from backend.actions.gpio_controller import GPIOController
from backend.actions.event_logger import EventLogger
from backend.config import config

logger = logging.getLogger(__name__)


class VideoProcessor:
    """
    Main video processing pipeline.
    Integrates camera, detection, zone analysis, and safety actions.
    """

    def __init__(
        self,
        camera: CameraHandler,
        detector: YOLODetector,
        zone_analyzer: ZoneAnalyzer,
        gpio_controller: GPIOController,
        event_logger: EventLogger
    ):
        """Initialize video processor."""
        self.camera = camera
        self.detector = detector
        self.zone_analyzer = zone_analyzer
        self.gpio = gpio_controller
        self.event_logger = event_logger

        # Processing state
        self.running = False
        self.paused = False
        self.thread: Optional[threading.Thread] = None

        # Current frame data
        self.current_frame: Optional[np.ndarray] = None
        self.current_detections: List[Detection] = []
        self.current_violations: List[ZoneViolation] = []
        self.frame_lock = threading.Lock()

        # Performance metrics
        self.fps = 0.0
        self.processing_time = 0.0
        self.frame_count = 0
        self.last_fps_time = time.time()

        # Active alarms
        self.active_relay = False
        self.active_buzzer = False
        self.alarm_lock = threading.Lock()

        logger.info("VideoProcessor initialized")

    def start(self):
        """Start video processing in background thread."""
        if self.running:
            logger.warning("Video processor already running")
            return

        self.running = True
        self.thread = threading.Thread(target=self._processing_loop, daemon=True)
        self.thread.start()

        logger.info("Video processor started")

    def stop(self):
        """Stop video processing."""
        logger.info("Stopping video processor...")

        self.running = False

        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=5.0)

        # Clear alarms
        self.clear_alarms()

        logger.info("Video processor stopped")

    def pause(self):
        """Pause processing."""
        self.paused = True
        logger.info("Video processor paused")

    def resume(self):
        """Resume processing."""
        self.paused = False
        logger.info("Video processor resumed")

    def _processing_loop(self):
        """
        Main processing loop.
        Runs in background thread.
        """
        logger.info("Video processing loop started")

        while self.running:
            try:
                if self.paused:
                    time.sleep(0.1)
                    continue

                loop_start = time.time()

                # Read frame from camera
                ret, frame = self.camera.read()

                if not ret or frame is None:
                    logger.warning("Failed to read frame")
                    time.sleep(0.1)
                    continue

                # Store current frame
                with self.frame_lock:
                    self.current_frame = frame.copy()

                # Perform detection
                detection_start = time.time()
                detections, detection_time = self.detector.detect_persons(frame, verbose=False)

                with self.frame_lock:
                    self.current_detections = detections

                # Analyze zones
                violations = self.zone_analyzer.analyze(detections)

                with self.frame_lock:
                    self.current_violations = violations

                # Process violations and take actions
                if violations:
                    self._handle_violations(violations, frame)

                # Update FPS
                self.frame_count += 1
                current_time = time.time()
                elapsed = current_time - self.last_fps_time

                if elapsed >= 1.0:
                    self.fps = self.frame_count / elapsed
                    self.frame_count = 0
                    self.last_fps_time = current_time

                # Calculate processing time
                self.processing_time = (time.time() - loop_start) * 1000  # ms

                # Log performance periodically
                if self.frame_count % 100 == 0:
                    logger.debug(
                        f"Processing: FPS={self.fps:.1f}, "
                        f"Detection={detection_time:.1f}ms, "
                        f"Total={self.processing_time:.1f}ms"
                    )

            except Exception as e:
                logger.error(f"Error in processing loop: {e}", exc_info=True)
                time.sleep(0.1)

        logger.info("Video processing loop stopped")

    def _handle_violations(self, violations: List[ZoneViolation], frame: np.ndarray):
        """Handle zone violations by triggering appropriate actions."""
        # Track actions needed
        needs_relay = False
        needs_alarm = False
        needs_logging = False

        # Determine required actions based on all violations
        for violation in violations:
            if violation.should_trigger_relay:
                needs_relay = True
            if violation.should_trigger_alarm:
                needs_alarm = True
            if violation.should_log:
                needs_logging = True

        # Trigger relay (emergency stop)
        if needs_relay:
            self._activate_relay()
        else:
            # Deactivate relay if no critical violations
            if not any(v.should_trigger_relay for v in violations):
                self._deactivate_relay()

        # Trigger alarm (buzzer + LED)
        if needs_alarm:
            self._activate_alarm()
        else:
            self._deactivate_alarm()

        # Log violations
        if needs_logging:
            for violation in violations:
                if violation.should_log:
                    self._log_violation(violation, frame)

    def _activate_relay(self):
        """Activate relay (stop production line)."""
        with self.alarm_lock:
            if not self.active_relay:
                self.gpio.activate_relay()
                self.active_relay = True
                logger.critical("RELAY ACTIVATED - Production line stopped!")

    def _deactivate_relay(self):
        """Deactivate relay (resume production)."""
        with self.alarm_lock:
            if self.active_relay:
                self.gpio.deactivate_relay()
                self.active_relay = False
                logger.info("Relay deactivated - Production resumed")

    def _activate_alarm(self):
        """Activate alarm (buzzer + red LED)."""
        with self.alarm_lock:
            if not self.active_buzzer:
                self.gpio.buzzer_on()
                self.gpio.led_red_on()
                self.gpio.led_green_off()
                self.active_buzzer = True
                logger.warning("Alarm activated")

    def _deactivate_alarm(self):
        """Deactivate alarm."""
        with self.alarm_lock:
            if self.active_buzzer:
                self.gpio.buzzer_off()
                self.gpio.led_red_off()
                self.gpio.led_green_on()
                self.active_buzzer = False
                logger.info("Alarm deactivated")

    def clear_alarms(self):
        """Clear all active alarms."""
        logger.info("Clearing all alarms...")
        self._deactivate_relay()
        self._deactivate_alarm()

    def _log_violation(self, violation: ZoneViolation, frame: np.ndarray):
        """Log violation to database."""
        try:
            # Get all detections for context
            all_detections = self.current_detections

            # Log event
            event_id = self.event_logger.log_zone_violation(
                violation=violation,
                frame=frame,
                trigger_relay=self.active_relay,
                trigger_buzzer=self.active_buzzer,
                additional_detections=all_detections
            )

            if event_id:
                logger.info(f"Logged violation event ID: {event_id}")

        except Exception as e:
            logger.error(f"Failed to log violation: {e}")

    def get_current_frame_with_overlay(self) -> Optional[np.ndarray]:
        """Get current frame with zones and detections overlay."""
        with self.frame_lock:
            if self.current_frame is None:
                return None

            frame = self.current_frame.copy()

        # Draw zones
        frame = self.zone_analyzer.draw_zones(frame)

        # Draw detections
        frame = self.detector.draw_detections(frame, self.current_detections)

        # Draw FPS
        cv2.putText(
            frame,
            f"FPS: {self.fps:.1f}",
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            1.0,
            (0, 255, 0),
            2
        )

        # Draw alarm status
        status_y = 70
        if self.active_relay:
            cv2.putText(
                frame,
                "RELAY: ACTIVE",
                (10, status_y),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 0, 255),
                2
            )
            status_y += 30

        if self.active_buzzer:
            cv2.putText(
                frame,
                "ALARM: ACTIVE",
                (10, status_y),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 140, 255),
                2
            )

        return frame

    def get_current_frame(self) -> Optional[np.ndarray]:
        """Get current raw frame without overlay."""
        with self.frame_lock:
            return self.current_frame.copy() if self.current_frame is not None else None

    def get_current_detections(self) -> List[Dict]:
        """Get current detections as dictionaries."""
        with self.frame_lock:
            return [d.to_dict() for d in self.current_detections]

    def get_current_violations(self) -> List[Dict]:
        """Get current violations as dictionaries."""
        with self.frame_lock:
            return [v.to_dict() for v in self.current_violations]

    def get_status(self) -> Dict:
        """Get current processing status."""
        return {
            "running": self.running,
            "paused": self.paused,
            "fps": self.fps,
            "processing_time_ms": self.processing_time,
            "active_relay": self.active_relay,
            "active_buzzer": self.active_buzzer,
            "num_detections": len(self.current_detections),
            "num_violations": len(self.current_violations),
        }

    def get_performance_stats(self) -> Dict:
        """Get performance statistics."""
        return {
            "fps": self.fps,
            "processing_time_ms": self.processing_time,
            "detection_time_ms": self.detector.avg_inference_time if self.detector else 0,
            "camera_fps": self.camera.get_fps() if self.camera else 0,
        }


# Test/Example usage
if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    print("Testing VideoProcessor...")
    print("Note: Requires camera and YOLO model")

    # Initialize components
    from backend.database.database import init_database

    init_database()

    camera = CameraHandler()
    detector = YOLODetector()
    zone_analyzer = ZoneAnalyzer()
    gpio = GPIOController()
    event_logger = EventLogger()

    # Start camera
    if not camera.start():
        print("Failed to start camera!")
        exit(1)

    # Create processor
    processor = VideoProcessor(
        camera=camera,
        detector=detector,
        zone_analyzer=zone_analyzer,
        gpio_controller=gpio,
        event_logger=event_logger
    )

    # Start processing
    processor.start()

    try:
        print("\nProcessing video... Press Ctrl+C to stop")

        while True:
            # Display frame with overlay
            frame = processor.get_current_frame_with_overlay()

            if frame is not None:
                cv2.imshow("Video Processor Test", frame)

            # Show status
            status = processor.get_status()
            print(
                f"\rFPS: {status['fps']:.1f} | "
                f"Detections: {status['num_detections']} | "
                f"Violations: {status['num_violations']} | "
                f"Relay: {'ON' if status['active_relay'] else 'OFF'} | "
                f"Alarm: {'ON' if status['active_buzzer'] else 'OFF'}",
                end=""
            )

            # Check for quit
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

            time.sleep(0.1)

    except KeyboardInterrupt:
        print("\n\nStopping...")

    finally:
        processor.stop()
        camera.stop()
        cv2.destroyAllWindows()

    print("Test completed")
