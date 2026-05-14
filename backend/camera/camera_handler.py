"""Akwizycja klatek z kamery (USB/CSI) lub pliku wideo, w osobnym watku."""

import cv2
import threading
import time
import logging
from typing import Optional, Tuple
import numpy as np

from backend.config import config

logger = logging.getLogger(__name__)


class CameraHandler:
    """
    Handles camera capture with threading for optimal performance.
    Supports USB cameras, CSI cameras (Raspberry Pi), and video files.
    """

    def __init__(
        self,
        source: int | str = None,
        width: int = None,
        height: int = None,
        fps: int = None,
    ):
        """Initialize camera handler."""
        self.source = source if source is not None else config.camera.source
        self.width = width or config.camera.width
        self.height = height or config.camera.height
        self.target_fps = fps or config.camera.fps

        self.cap: Optional[cv2.VideoCapture] = None
        self.frame: Optional[np.ndarray] = None
        self.ret: bool = False
        self.running: bool = False
        self.thread: Optional[threading.Thread] = None
        self.lock = threading.Lock()

        # Performance metrics
        self.frame_count = 0
        self.fps = 0.0
        self.last_fps_time = time.time()

        logger.info(f"CameraHandler initialized: source={self.source}, resolution={self.width}x{self.height}")

    def start(self) -> bool:
        """Start camera capture in a separate thread."""
        if self.running:
            logger.warning("Camera is already running")
            return True

        # Open camera
        self.cap = cv2.VideoCapture(self.source)

        if not self.cap.isOpened():
            logger.error(f"Failed to open camera source: {self.source}")
            return False

        # Set camera properties
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        self.cap.set(cv2.CAP_PROP_FPS, self.target_fps)

        # Verify actual settings
        actual_width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        actual_height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        actual_fps = int(self.cap.get(cv2.CAP_PROP_FPS))

        logger.info(
            f"Camera opened: {actual_width}x{actual_height} @ {actual_fps} FPS "
            f"(requested: {self.width}x{self.height} @ {self.target_fps} FPS)"
        )

        # Read first frame to verify
        ret, frame = self.cap.read()
        if not ret or frame is None:
            logger.error("Failed to read first frame from camera")
            self.cap.release()
            return False

        with self.lock:
            self.ret = ret
            self.frame = frame

        # Start capture thread
        self.running = True
        self.thread = threading.Thread(target=self._capture_loop, daemon=True)
        self.thread.start()

        logger.info("Camera capture thread started")
        return True

    def _capture_loop(self):
        """
        Internal capture loop running in separate thread.
        Continuously reads frames from camera.
        """
        logger.info("Camera capture loop started")

        while self.running:
            if self.cap is None or not self.cap.isOpened():
                logger.error("Camera is not opened in capture loop")
                break

            ret, frame = self.cap.read()

            if not ret or frame is None:
                logger.warning("Failed to read frame, retrying...")
                time.sleep(0.1)
                continue

            # Update frame with thread safety
            with self.lock:
                self.ret = ret
                self.frame = frame.copy()

            # Update FPS counter
            self.frame_count += 1
            current_time = time.time()
            elapsed = current_time - self.last_fps_time

            if elapsed >= 1.0:  # Update FPS every second
                self.fps = self.frame_count / elapsed
                self.frame_count = 0
                self.last_fps_time = current_time
                logger.debug(f"Camera FPS: {self.fps:.2f}")

            # Small sleep to prevent CPU hogging
            time.sleep(0.001)

        logger.info("Camera capture loop stopped")

    def read(self) -> Tuple[bool, Optional[np.ndarray]]:
        """Read the latest frame from camera."""
        with self.lock:
            return self.ret, self.frame.copy() if self.frame is not None else None

    def get_frame(self) -> Optional[np.ndarray]:
        """Get the latest frame (convenience method)."""
        ret, frame = self.read()
        return frame if ret else None

    def get_fps(self) -> float:
        """Get current camera FPS."""
        return self.fps

    def is_opened(self) -> bool:
        """Check if camera is opened and running."""
        return self.running and self.cap is not None and self.cap.isOpened()

    def stop(self):
        """
        Stop camera capture and release resources.
        """
        logger.info("Stopping camera capture...")

        self.running = False

        # Wait for thread to finish
        if self.thread is not None and self.thread.is_alive():
            self.thread.join(timeout=2.0)

        # Release camera
        if self.cap is not None:
            self.cap.release()
            self.cap = None

        logger.info("Camera capture stopped")

    def __enter__(self):
        """Context manager entry."""
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.stop()

    def __del__(self):
        """Destructor to ensure cleanup."""
        self.stop()


class VideoRecorder:
    """
    Records video frames to file (for saving events).
    """

    def __init__(self, output_path: str, fps: int = 30, frame_size: Tuple[int, int] = (640, 480)):
        """Initialize video recorder."""
        self.output_path = output_path
        self.fps = fps
        self.frame_size = frame_size

        # Use H.264 codec (mp4)
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        self.writer = cv2.VideoWriter(output_path, fourcc, fps, frame_size)

        if not self.writer.isOpened():
            raise RuntimeError(f"Failed to open video writer: {output_path}")

        logger.info(f"VideoRecorder initialized: {output_path} @ {fps} FPS, size={frame_size}")

    def write(self, frame: np.ndarray):
        """Write a frame to video file."""
        if self.writer is not None and self.writer.isOpened():
            # Resize frame if necessary
            if frame.shape[1] != self.frame_size[0] or frame.shape[0] != self.frame_size[1]:
                frame = cv2.resize(frame, self.frame_size)

            self.writer.write(frame)

    def release(self):
        """Release video writer and save file."""
        if self.writer is not None:
            self.writer.release()
            self.writer = None
            logger.info(f"Video saved: {self.output_path}")

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.release()

    def __del__(self):
        """Destructor to ensure cleanup."""
        self.release()


# Example usage and testing
if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    print("Testing CameraHandler...")
    print("Press 'q' to quit\n")

    # Create camera handler
    camera = CameraHandler(source=0, width=640, height=480, fps=30)

    if not camera.start():
        print("Failed to start camera!")
        exit(1)

    try:
        while True:
            ret, frame = camera.read()

            if not ret or frame is None:
                print("Failed to read frame")
                time.sleep(0.1)
                continue

            # Display FPS on frame
            fps = camera.get_fps()
            cv2.putText(
                frame,
                f"FPS: {fps:.2f}",
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (0, 255, 0),
                2
            )

            # Show frame
            cv2.imshow("Camera Test", frame)

            # Check for 'q' key
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

    except KeyboardInterrupt:
        print("\nInterrupted by user")
    finally:
        camera.stop()
        cv2.destroyAllWindows()
        print("Camera test completed")
