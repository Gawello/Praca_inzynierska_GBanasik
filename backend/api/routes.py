"""Endpointy REST do zarzadzania strefami."""

from fastapi import APIRouter, HTTPException, Body
from pydantic import BaseModel, Field
from typing import List, Tuple, Optional
import logging

from backend.config import DangerZone, ZoneType

logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/api/zones", tags=["zones"])


# Pydantic models for API
class ZoneCreate(BaseModel):
    """Model for creating a new zone."""
    name: str = Field(..., min_length=1, max_length=100, description="Zone name")
    polygon: List[Tuple[int, int]] = Field(..., min_items=3, description="Polygon vertices [(x,y), ...]")
    zone_type: str = Field(default=ZoneType.DANGER, description="Zone type (critical, danger, warning, safe)")
    enabled: bool = Field(default=True, description="Whether zone is active")
    description: str = Field(default="", max_length=500, description="Optional description")

    class Config:
        schema_extra = {
            "example": {
                "name": "Zone_1",
                "polygon": [[100, 100], [400, 100], [400, 300], [100, 300]],
                "zone_type": "danger",
                "enabled": True,
                "description": "Main production area danger zone"
            }
        }


class ZoneUpdate(BaseModel):
    """Model for updating a zone."""
    polygon: Optional[List[Tuple[int, int]]] = Field(None, min_items=3)
    zone_type: Optional[str] = None
    enabled: Optional[bool] = None
    description: Optional[str] = Field(None, max_length=500)

    class Config:
        schema_extra = {
            "example": {
                "zone_type": "critical",
                "enabled": True
            }
        }


# Global zone_analyzer will be injected by main.py
zone_analyzer = None


def set_zone_analyzer(analyzer):
    """Set the global zone analyzer instance."""
    global zone_analyzer
    zone_analyzer = analyzer


# Endpoints
@router.get("/", summary="Get all zones")
async def get_zones():
    """
    Get list of all configured zones.

    Returns:
        List of zones with their properties
    """
    if zone_analyzer is None:
        raise HTTPException(status_code=500, detail="Zone analyzer not initialized")

    return zone_analyzer.get_stats()


@router.get("/{zone_name}", summary="Get zone by name")
async def get_zone(zone_name: str):
    """
    Get a specific zone by name.

    Args:
        zone_name: Name of the zone

    Returns:
        Zone details
    """
    if zone_analyzer is None:
        raise HTTPException(status_code=500, detail="Zone analyzer not initialized")

    zone = zone_analyzer.get_zone(zone_name)
    if not zone:
        raise HTTPException(status_code=404, detail=f"Zone '{zone_name}' not found")

    return zone.to_dict()


@router.post("/", summary="Create new zone", status_code=201)
async def create_zone(zone_data: ZoneCreate):
    """
    Create a new danger zone.

    Args:
        zone_data: Zone configuration

    Returns:
        Created zone details
    """
    if zone_analyzer is None:
        raise HTTPException(status_code=500, detail="Zone analyzer not initialized")

    # Check if zone already exists
    if zone_analyzer.get_zone(zone_data.name):
        raise HTTPException(status_code=409, detail=f"Zone '{zone_data.name}' already exists")

    # Validate zone type
    if zone_data.zone_type not in ZoneType.get_all_types():
        raise HTTPException(
            status_code=400,
            detail=f"Invalid zone_type. Must be one of: {ZoneType.get_all_types()}"
        )

    # Create zone
    new_zone = DangerZone(
        name=zone_data.name,
        polygon=zone_data.polygon,
        zone_type=zone_data.zone_type,
        enabled=zone_data.enabled,
        description=zone_data.description
    )

    zone_analyzer.add_zone(new_zone)

    logger.info(f"Created new zone: {zone_data.name} (type: {zone_data.zone_type})")

    return {
        "status": "success",
        "message": f"Zone '{zone_data.name}' created successfully",
        "zone": new_zone.to_dict()
    }


@router.put("/{zone_name}", summary="Update zone")
async def update_zone(zone_name: str, zone_data: ZoneUpdate):
    """
    Update an existing zone.

    Args:
        zone_name: Name of zone to update
        zone_data: Updated zone properties

    Returns:
        Updated zone details
    """
    if zone_analyzer is None:
        raise HTTPException(status_code=500, detail="Zone analyzer not initialized")

    # Check if zone exists
    zone = zone_analyzer.get_zone(zone_name)
    if not zone:
        raise HTTPException(status_code=404, detail=f"Zone '{zone_name}' not found")

    # Validate zone type if provided
    if zone_data.zone_type and zone_data.zone_type not in ZoneType.get_all_types():
        raise HTTPException(
            status_code=400,
            detail=f"Invalid zone_type. Must be one of: {ZoneType.get_all_types()}"
        )

    # Build update dict (only non-None values)
    update_dict = {}
    if zone_data.polygon is not None:
        update_dict["polygon"] = zone_data.polygon
    if zone_data.zone_type is not None:
        update_dict["zone_type"] = zone_data.zone_type
    if zone_data.enabled is not None:
        update_dict["enabled"] = zone_data.enabled
    if zone_data.description is not None:
        update_dict["description"] = zone_data.description

    # Update zone
    zone_analyzer.update_zone(zone_name, **update_dict)

    logger.info(f"Updated zone: {zone_name}")

    return {
        "status": "success",
        "message": f"Zone '{zone_name}' updated successfully",
        "zone": zone.to_dict()
    }


@router.delete("/{zone_name}", summary="Delete zone")
async def delete_zone(zone_name: str):
    """
    Delete a zone.

    Args:
        zone_name: Name of zone to delete

    Returns:
        Success message
    """
    if zone_analyzer is None:
        raise HTTPException(status_code=500, detail="Zone analyzer not initialized")

    # Check if zone exists
    if not zone_analyzer.get_zone(zone_name):
        raise HTTPException(status_code=404, detail=f"Zone '{zone_name}' not found")

    # Remove zone
    zone_analyzer.remove_zone(zone_name)

    logger.info(f"Deleted zone: {zone_name}")

    return {
        "status": "success",
        "message": f"Zone '{zone_name}' deleted successfully"
    }


@router.post("/{zone_name}/enable", summary="Enable zone")
async def enable_zone(zone_name: str):
    """
    Enable a zone.

    Args:
        zone_name: Name of zone to enable

    Returns:
        Success message
    """
    if zone_analyzer is None:
        raise HTTPException(status_code=500, detail="Zone analyzer not initialized")

    if not zone_analyzer.get_zone(zone_name):
        raise HTTPException(status_code=404, detail=f"Zone '{zone_name}' not found")

    zone_analyzer.enable_zone(zone_name)

    return {
        "status": "success",
        "message": f"Zone '{zone_name}' enabled"
    }


@router.post("/{zone_name}/disable", summary="Disable zone")
async def disable_zone(zone_name: str):
    """
    Disable a zone.

    Args:
        zone_name: Name of zone to disable

    Returns:
        Success message
    """
    if zone_analyzer is None:
        raise HTTPException(status_code=500, detail="Zone analyzer not initialized")

    if not zone_analyzer.get_zone(zone_name):
        raise HTTPException(status_code=404, detail=f"Zone '{zone_name}' not found")

    zone_analyzer.disable_zone(zone_name)

    return {
        "status": "success",
        "message": f"Zone '{zone_name}' disabled"
    }


@router.post("/save", summary="Save zones to file")
async def save_zones(filepath: str = Body(..., embed=True)):
    """
    Save current zones configuration to file.

    Args:
        filepath: Path to save file

    Returns:
        Success message
    """
    if zone_analyzer is None:
        raise HTTPException(status_code=500, detail="Zone analyzer not initialized")

    success = zone_analyzer.save_zones_to_file(filepath)

    if not success:
        raise HTTPException(status_code=500, detail="Failed to save zones")

    return {
        "status": "success",
        "message": f"Zones saved to {filepath}",
        "total_zones": len(zone_analyzer.zones)
    }


@router.post("/load", summary="Load zones from file")
async def load_zones(filepath: str = Body(..., embed=True)):
    """
    Load zones configuration from file.

    Args:
        filepath: Path to load file

    Returns:
        Success message with loaded zones count
    """
    if zone_analyzer is None:
        raise HTTPException(status_code=500, detail="Zone analyzer not initialized")

    success = zone_analyzer.load_zones_from_file(filepath)

    if not success:
        raise HTTPException(status_code=500, detail="Failed to load zones")

    return {
        "status": "success",
        "message": f"Zones loaded from {filepath}",
        "total_zones": len(zone_analyzer.zones),
        "zones": [z.to_dict() for z in zone_analyzer.zones]
    }


@router.get("/types/all", summary="Get available zone types")
async def get_zone_types():
    """
    Get list of available zone types.

    Returns:
        List of zone types with descriptions
    """
    return {
        "zone_types": [
            {
                "type": ZoneType.CRITICAL,
                "color": ZoneType.get_color(ZoneType.CRITICAL),
                "description": "Critical zone - triggers relay stop + alarm + logging"
            },
            {
                "type": ZoneType.DANGER,
                "color": ZoneType.get_color(ZoneType.DANGER),
                "description": "Danger zone - triggers alarm + logging"
            },
            {
                "type": ZoneType.WARNING,
                "color": ZoneType.get_color(ZoneType.WARNING),
                "description": "Warning zone - logging only"
            },
            {
                "type": ZoneType.SAFE,
                "color": ZoneType.get_color(ZoneType.SAFE),
                "description": "Safe zone - detections ignored"
            }
        ]
    }
