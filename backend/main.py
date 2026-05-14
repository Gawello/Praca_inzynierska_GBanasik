"""Serwer FastAPI - punkt wejscia backendu."""

import logging
import sys
from pathlib import Path

# Add backend to Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
import uvicorn
import cv2
import numpy as np
from io import BytesIO

from backend.config import config
from backend.database.database import init_database, db
from backend.camera.camera_handler import CameraHandler
from backend.detection.yolo_detector import YOLODetector
from backend.detection.zone_analyzer import ZoneAnalyzer
from backend.actions.gpio_controller import GPIOController
from backend.actions.event_logger import EventLogger
from backend.video_processor import VideoProcessor
from backend.api.routes import router as zones_router, set_zone_analyzer

# Configure logging
logging.basicConfig(
    level=getattr(logging, config.log_level),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(config.logs_dir / "backend.log")
    ]
)

logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Vision System API",
    description="Detekcja osob i monitorowanie stref niebezpiecznych",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.api.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global instances (will be initialized on startup)
camera: CameraHandler = None
detector: YOLODetector = None
zone_analyzer: ZoneAnalyzer = None
gpio_controller: GPIOController = None
event_logger: EventLogger = None
video_processor: VideoProcessor = None

# Include zone management router
app.include_router(zones_router)


@app.on_event("startup")
async def startup_event():
    """Initialize system components on startup."""
    global camera, detector, zone_analyzer, gpio_controller, event_logger, video_processor

    logger.info("Uruchamianie backendu...")

    try:
        # Initialize database
        logger.info("Initializing database...")
        init_database()

        # Initialize event logger
        logger.info("Initializing event logger...")
        event_logger = EventLogger()

        # Initialize camera
        logger.info("Initializing camera...")
        camera = CameraHandler()
        if not camera.start():
            logger.error("Failed to start camera!")
            raise RuntimeError("Camera initialization failed")

        # Initialize YOLO detector
        logger.info("Initializing YOLO detector...")
        detector = YOLODetector()

        # Initialize zone analyzer
        logger.info("Initializing zone analyzer...")
        zone_analyzer = ZoneAnalyzer()

        # Set zone analyzer for API routes
        set_zone_analyzer(zone_analyzer)

        # Initialize GPIO controller
        logger.info("Initializing GPIO controller...")
        gpio_controller = GPIOController()

        # Initialize video processor
        logger.info("Initializing video processor...")
        video_processor = VideoProcessor(
            camera=camera,
            detector=detector,
            zone_analyzer=zone_analyzer,
            gpio_controller=gpio_controller,
            event_logger=event_logger
        )

        # Start video processing
        logger.info("Starting video processing...")
        video_processor.start()

        logger.info("System zainicjalizowany.")
        logger.info(f"Camera FPS: {camera.target_fps}")
        logger.info(f"Detection device: {detector.device}")
        logger.info(f"Number of zones: {len(zone_analyzer.zones)}")
        logger.info(f"GPIO enabled: {not gpio_controller.mock_mode}")
        logger.info(f"Video processor running: {video_processor.running}")

        # Log system start
        event_logger.log_system_event(
            level="INFO",
            module="main",
            message="System started successfully",
            metadata={
                "camera_fps": camera.target_fps,
                "detector_device": detector.device,
                "num_zones": len(zone_analyzer.zones),
                "gpio_enabled": not gpio_controller.mock_mode,
                "video_processor_running": video_processor.running
            }
        )

    except Exception as e:
        logger.error(f"Failed to initialize system: {e}", exc_info=True)
        raise


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    logger.info("Shutting down system...")

    try:
        if video_processor:
            video_processor.stop()
            logger.info("Video processor stopped")

        if camera:
            camera.stop()
            logger.info("Camera stopped")

        if gpio_controller:
            gpio_controller.cleanup()
            logger.info("GPIO cleaned up")

        if event_logger:
            event_logger.log_system_event(
                level="INFO",
                module="main",
                message="System shutting down"
            )

        logger.info("System shutdown complete")

    except Exception as e:
        logger.error(f"Error during shutdown: {e}", exc_info=True)


# ============================================
# API Endpoints
# ============================================

@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": "Vision System API",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/api/status")
async def get_status():
    """Get system status."""
    try:
        return {
            "status": "running",
            "camera": {
                "running": camera.is_opened() if camera else False,
                "fps": camera.get_fps() if camera else 0,
            },
            "detector": detector.get_stats() if detector else {},
            "zones": zone_analyzer.get_stats() if zone_analyzer else {},
            "gpio": gpio_controller.get_status() if gpio_controller else {},
        }
    except Exception as e:
        logger.error(f"Error getting status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.get("/api/events")
async def get_events(
    limit: int = 50,
    offset: int = 0,
    event_type: str = None,
    zone_name: str = None
):
    """Get recent events."""
    try:
        events = event_logger.get_recent_events(
            limit=limit,
            event_type=event_type,
            zone_name=zone_name
        )
        return {
            "events": [event.to_dict() for event in events],
            "count": len(events)
        }
    except Exception as e:
        logger.error(f"Error getting events: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/statistics")
async def get_statistics():
    """Get system statistics."""
    try:
        return event_logger.get_event_statistics()
    except Exception as e:
        logger.error(f"Error getting statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/zones")
async def get_zones():
    """Get configured danger zones."""
    try:
        return zone_analyzer.get_stats()
    except Exception as e:
        logger.error(f"Error getting zones: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/zones/{zone_name}/enable")
async def enable_zone(zone_name: str):
    """Enable a danger zone."""
    try:
        zone_analyzer.enable_zone(zone_name)
        return {"status": "success", "message": f"Zone {zone_name} enabled"}
    except Exception as e:
        logger.error(f"Error enabling zone: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/zones/{zone_name}/disable")
async def disable_zone(zone_name: str):
    """Disable a danger zone."""
    try:
        zone_analyzer.disable_zone(zone_name)
        return {"status": "success", "message": f"Zone {zone_name} disabled"}
    except Exception as e:
        logger.error(f"Error disabling zone: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/gpio/relay/activate")
async def activate_relay():
    """Activate relay (stop production line)."""
    try:
        gpio_controller.activate_relay()
        return {"status": "success", "message": "Relay activated"}
    except Exception as e:
        logger.error(f"Error activating relay: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/gpio/relay/deactivate")
async def deactivate_relay():
    """Deactivate relay (resume production line)."""
    try:
        gpio_controller.deactivate_relay()
        return {"status": "success", "message": "Relay deactivated"}
    except Exception as e:
        logger.error(f"Error deactivating relay: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/gpio/buzzer/beep")
async def buzzer_beep(duration: float = 0.5):
    """Make buzzer beep."""
    try:
        gpio_controller.buzzer_beep(duration)
        return {"status": "success", "message": f"Buzzer beeped for {duration}s"}
    except Exception as e:
        logger.error(f"Error with buzzer: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/processing/status")
async def get_processing_status():
    """Get video processing status."""
    try:
        if not video_processor:
            raise HTTPException(status_code=503, detail="Video processor not initialized")

        return video_processor.get_status()
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting processing status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/processing/performance")
async def get_processing_performance():
    """Get processing performance statistics."""
    try:
        if not video_processor:
            raise HTTPException(status_code=503, detail="Video processor not initialized")

        return video_processor.get_performance_stats()
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting performance stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/detections")
async def get_current_detections():
    """Get current detections."""
    try:
        if not video_processor:
            raise HTTPException(status_code=503, detail="Video processor not initialized")

        detections = video_processor.get_current_detections()
        return {
            "detections": detections,
            "count": len(detections)
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting detections: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/violations")
async def get_current_violations():
    """Get current zone violations."""
    try:
        if not video_processor:
            raise HTTPException(status_code=503, detail="Video processor not initialized")

        violations = video_processor.get_current_violations()
        return {
            "violations": violations,
            "count": len(violations)
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting violations: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/processing/pause")
async def pause_processing():
    """Pause video processing."""
    try:
        if not video_processor:
            raise HTTPException(status_code=503, detail="Video processor not initialized")

        video_processor.pause()
        return {"status": "success", "message": "Video processing paused"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error pausing processing: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/processing/resume")
async def resume_processing():
    """Resume video processing."""
    try:
        if not video_processor:
            raise HTTPException(status_code=503, detail="Video processor not initialized")

        video_processor.resume()
        return {"status": "success", "message": "Video processing resumed"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error resuming processing: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/frame")
async def get_current_frame(overlay: bool = True):
    """Get current frame as JPEG image."""
    try:
        if not video_processor:
            raise HTTPException(status_code=503, detail="Video processor not initialized")

        # Get frame with or without overlay
        if overlay:
            frame = video_processor.get_current_frame_with_overlay()
        else:
            frame = video_processor.get_current_frame()

        if frame is None:
            raise HTTPException(status_code=503, detail="No frame available")

        # Encode frame as JPEG
        ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])

        if not ret:
            raise HTTPException(status_code=500, detail="Failed to encode frame")

        # Return as streaming response
        return StreamingResponse(
            BytesIO(buffer.tobytes()),
            media_type="image/jpeg",
            headers={
                "Cache-Control": "no-cache, no-store, must-revalidate",
                "Pragma": "no-cache",
                "Expires": "0"
            }
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting frame: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Error handlers
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "detail": str(exc) if config.debug else "An error occurred"
        }
    )


# Main entry point
if __name__ == "__main__":
    logger.info(f"Starting server on {config.api.host}:{config.api.port}")

    uvicorn.run(
        "backend.main:app",
        host=config.api.host,
        port=config.api.port,
        reload=config.api.reload,
        log_level=config.log_level.lower()
    )
