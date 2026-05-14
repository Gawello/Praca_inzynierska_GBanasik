"""Wrapper na model YOLOv8 z biblioteki ultralytics."""

import cv2
import numpy as np
import time
import logging
from typing import List, Tuple, Optional, Dict, Any
from pathlib import Path

try:
    from ultralytics import YOLO
    YOLO_AVAILABLE = True
except ImportError:
    YOLO_AVAILABLE = False
    logging.warning("Ultralytics YOLO not available. Install with: pip install ultralytics")

from backend.config import config

logger = logging.getLogger(__name__)


class Detection:
    """Represents a single object detection."""

    def __init__(
        self,
        class_id: int,
        class_name: str,
        confidence: float,
        bbox: Tuple[float, float, float, float],
        metadata: Optional[Dict[str, Any]] = None
    ):
        """Initialize detection."""
        self.class_id = class_id
        self.class_name = class_name
        self.confidence = confidence
        self.bbox = bbox  # (x1, y1, x2, y2)
        self.metadata = metadata or {}

    @property
    def x1(self) -> float:
        return self.bbox[0]

    @property
    def y1(self) -> float:
        return self.bbox[1]

    @property
    def x2(self) -> float:
        return self.bbox[2]

    @property
    def y2(self) -> float:
        return self.bbox[3]

    @property
    def center(self) -> Tuple[float, float]:
        """Get center point of bounding box."""
        return ((self.x1 + self.x2) / 2, (self.y1 + self.y2) / 2)

    @property
    def area(self) -> float:
        """Get area of bounding box."""
        return (self.x2 - self.x1) * (self.y2 - self.y1)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "class_id": self.class_id,
            "class_name": self.class_name,
            "confidence": self.confidence,
            "bbox": {
                "x1": self.x1,
                "y1": self.y1,
                "x2": self.x2,
                "y2": self.y2,
            },
            "center": self.center,
            "area": self.area,
            "metadata": self.metadata,
        }

    def __repr__(self):
        return (
            f"Detection(class={self.class_name}, conf={self.confidence:.2f}, "
            f"bbox=({self.x1:.0f},{self.y1:.0f},{self.x2:.0f},{self.y2:.0f}))"
        )


class YOLODetector:
    """
    YOLO object detector with optimizations for edge devices.
    Supports YOLOv8 models from Ultralytics.
    """

    def __init__(
        self,
        model_path: str = None,
        confidence_threshold: float = None,
        iou_threshold: float = None,
        device: str = None,
    ):
        """Initialize YOLO detector."""
        if not YOLO_AVAILABLE:
            raise ImportError("Ultralytics YOLO not available. Install with: pip install ultralytics")

        self.model_path = model_path or config.detection.person_model_path
        self.confidence_threshold = confidence_threshold or config.detection.confidence_threshold
        self.iou_threshold = iou_threshold or config.detection.iou_threshold
        self.device = device or config.detection.device

        # Load model
        logger.info(f"Loading YOLO model from: {self.model_path}")
        self.model = None
        self.class_names = []
        self._load_model()

        # Performance metrics
        self.inference_times = []
        self.avg_inference_time = 0.0

        logger.info(
            f"YOLODetector initialized: conf={self.confidence_threshold}, "
            f"iou={self.iou_threshold}, device={self.device}"
        )

    def _load_model(self):
        """Load YOLO model from file."""
        model_path = Path(self.model_path)

        if not model_path.exists():
            logger.warning(f"Model file not found: {model_path}")
            logger.info("Downloading default YOLOv8n model...")
            # Ultralytics will auto-download if model doesn't exist
            self.model = YOLO("yolov8n.pt")
        else:
            self.model = YOLO(str(model_path))

        # Get class names
        self.class_names = self.model.names
        logger.info(f"Model loaded with {len(self.class_names)} classes")
        logger.debug(f"Classes: {self.class_names}")

    def detect(
        self,
        frame: np.ndarray,
        classes: Optional[List[int]] = None,
        verbose: bool = False
    ) -> Tuple[List[Detection], float]:
        """Perform object detection on a frame."""
        if frame is None or frame.size == 0:
            logger.warning("Empty frame provided to detector")
            return [], 0.0

        start_time = time.time()

        # Run inference
        results = self.model.predict(
            frame,
            conf=self.confidence_threshold,
            iou=self.iou_threshold,
            classes=classes,
            device=self.device,
            verbose=verbose,
            half=config.detection.half_precision,
        )

        inference_time = (time.time() - start_time) * 1000  # Convert to ms

        # Update performance metrics
        self.inference_times.append(inference_time)
        if len(self.inference_times) > 100:
            self.inference_times.pop(0)
        self.avg_inference_time = sum(self.inference_times) / len(self.inference_times)

        # Parse results
        detections = []

        if results and len(results) > 0:
            result = results[0]  # Single image

            if result.boxes is not None and len(result.boxes) > 0:
                boxes = result.boxes.xyxy.cpu().numpy()  # x1, y1, x2, y2
                confidences = result.boxes.conf.cpu().numpy()
                class_ids = result.boxes.cls.cpu().numpy().astype(int)

                for box, conf, cls_id in zip(boxes, confidences, class_ids):
                    detection = Detection(
                        class_id=int(cls_id),
                        class_name=self.class_names[int(cls_id)],
                        confidence=float(conf),
                        bbox=(float(box[0]), float(box[1]), float(box[2]), float(box[3])),
                    )
                    detections.append(detection)

        if verbose:
            logger.debug(
                f"Detected {len(detections)} objects in {inference_time:.2f}ms "
                f"(avg: {self.avg_inference_time:.2f}ms)"
            )

        return detections, inference_time

    def detect_persons(self, frame: np.ndarray, verbose: bool = False) -> Tuple[List[Detection], float]:
        """Detect only persons in frame (COCO class 0)."""
        return self.detect(frame, classes=[config.detection.person_class_id], verbose=verbose)

    def draw_detections(
        self,
        frame: np.ndarray,
        detections: List[Detection],
        color: Tuple[int, int, int] = (0, 255, 0),
        thickness: int = 2,
        show_confidence: bool = True,
    ) -> np.ndarray:
        """Draw detection bounding boxes on frame."""
        frame_copy = frame.copy()

        for det in detections:
            x1, y1, x2, y2 = int(det.x1), int(det.y1), int(det.x2), int(det.y2)

            # Draw bounding box
            cv2.rectangle(frame_copy, (x1, y1), (x2, y2), color, thickness)

            # Draw label
            label = f"{det.class_name}"
            if show_confidence:
                label += f" {det.confidence:.2f}"

            # Get text size for background
            (text_width, text_height), baseline = cv2.getTextSize(
                label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1
            )

            # Draw background for text
            cv2.rectangle(
                frame_copy,
                (x1, y1 - text_height - baseline - 5),
                (x1 + text_width, y1),
                color,
                -1
            )

            # Draw text
            cv2.putText(
                frame_copy,
                label,
                (x1, y1 - 5),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (0, 0, 0),
                1
            )

        return frame_copy

    def get_stats(self) -> Dict[str, Any]:
        """Get detector statistics."""
        return {
            "model_path": self.model_path,
            "device": self.device,
            "confidence_threshold": self.confidence_threshold,
            "iou_threshold": self.iou_threshold,
            "num_classes": len(self.class_names),
            "avg_inference_time_ms": self.avg_inference_time,
        }


# Example usage
if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    print("Testing YOLODetector...")
    print("Note: This requires a camera or test image\n")

    # Create detector
    detector = YOLODetector()

    print(f"Detector stats: {detector.get_stats()}\n")

    # Test with webcam
    try:
        cap = cv2.VideoCapture(0)

        if not cap.isOpened():
            print("Cannot open camera")
            exit(1)

        print("Press 'q' to quit, 'p' to detect only persons, 'a' to detect all")
        detect_all = True

        while True:
            ret, frame = cap.read()
            if not ret:
                break

            # Perform detection
            if detect_all:
                detections, inf_time = detector.detect(frame, verbose=True)
            else:
                detections, inf_time = detector.detect_persons(frame, verbose=True)

            # Draw detections
            frame_with_boxes = detector.draw_detections(frame, detections)

            # Display info
            cv2.putText(
                frame_with_boxes,
                f"Detections: {len(detections)} | Time: {inf_time:.1f}ms",
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 0),
                2
            )

            cv2.imshow("YOLO Detection Test", frame_with_boxes)

            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('p'):
                detect_all = False
                print("Detecting persons only")
            elif key == ord('a'):
                detect_all = True
                print("Detecting all objects")

    except KeyboardInterrupt:
        print("\nInterrupted by user")
    finally:
        cap.release()
        cv2.destroyAllWindows()
        print("Test completed")
