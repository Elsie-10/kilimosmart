from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from datetime import datetime

class GeoJSONPolygon(BaseModel):
    type: str = "Polygon"
    coordinates: List[List[List[float]]] = Field(
        ...,
        description="List of [longitude, latitude] coordinate pairs forming a closed polygon ring"
    )

class FarmPlotBase(BaseModel):
    plot_name: str
    crop_type: str = Field(..., description="E.g., Maize, Coffee, Tea, French Beans, Sorghum")
    acreage: Optional[float] = Field(None, description="Acreage (auto-calculated from polygon if omitted)")
    soil_type: Optional[str] = Field("Loam", description="E.g., Sandy Loam, Clay Loam, Volcanic Red Loam")

class FarmPlotCreate(FarmPlotBase):
    farmer_id: int
    polygon: GeoJSONPolygon

class FarmPlotOut(FarmPlotBase):
    id: int
    farmer_id: int
    acreage: float
    polygon_geojson: str
    centroid_lat: Optional[float] = None
    centroid_lon: Optional[float] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
