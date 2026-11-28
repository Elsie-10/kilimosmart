from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from typing import List, Optional

from app.core.database import get_db
from app.api.deps import get_current_active_user, ensure_plot_access, require_roles
from app.models.user import User
from app.config import settings
from app.models.farmer import Farmer
from app.models.plot import FarmPlot
from app.schemas.plot import FarmPlotCreate, FarmPlotOut
from app.services.geospatial_service import GeospatialService

IS_POSTGRES = settings.DATABASE_URL.startswith("postgresql")
if IS_POSTGRES:
    from sqlalchemy import func

router = APIRouter(
    prefix="/plots",
    tags=["Farm Plots & Geospatial Boundaries"],
    dependencies=[Depends(get_current_active_user)],
)

@router.post("/", response_model=FarmPlotOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_roles("loan_officer", "admin"))])
def create_farm_plot(plot_in: FarmPlotCreate, db: Session = Depends(get_db)):
    """
    Register a farm plot with coordinate polygon boundary indexing.
    Acreage and centroid are automatically computed via geospatial analysis.
    """
    farmer = db.query(Farmer).filter(Farmer.id == plot_in.farmer_id).first()
    if not farmer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Farmer with ID {plot_in.farmer_id} not found."
        )

    try:
        poly, calc_acreage, centroid_lat, centroid_lon = GeospatialService.validate_and_parse_polygon(
            plot_in.polygon.coordinates
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    # Use user-specified acreage or computed acreage
    final_acreage = plot_in.acreage if plot_in.acreage else calc_acreage

    geojson_str = GeospatialService.serialize_polygon(poly)
    geom_val = f"SRID=4326;{poly.wkt}" if IS_POSTGRES else poly.wkt

    plot = FarmPlot(
        farmer_id=plot_in.farmer_id,
        plot_name=plot_in.plot_name,
        crop_type=plot_in.crop_type,
        acreage=final_acreage,
        soil_type=plot_in.soil_type,
        polygon_geojson=geojson_str,
        geom=geom_val,
        centroid_lat=centroid_lat,
        centroid_lon=centroid_lon
    )
    db.add(plot)
    db.commit()
    db.refresh(plot)
    return plot

@router.get("/", response_model=List[FarmPlotOut])
def list_farm_plots(
    farmer_id: Optional[int] = None,
    crop_type: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    List registered farm plots filtered by farmer ID or crop type.
    """
    query = db.query(FarmPlot)
    if current_user.role.lower() == "farmer":
        query = query.filter(FarmPlot.farmer_id == current_user.farmer_id)
    if farmer_id:
        query = query.filter(FarmPlot.farmer_id == farmer_id)
    if crop_type:
        query = query.filter(FarmPlot.crop_type.ilike(f"%{crop_type}%"))
    return query.offset(skip).limit(limit).all()

@router.get("/{plot_id}", response_model=FarmPlotOut)
def get_farm_plot(plot_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    """
    Retrieve specific farm plot and boundary polygon.
    """
    return ensure_plot_access(db, plot_id, current_user)

@router.get("/{plot_id}/check-containment")
def check_gps_containment(
    plot_id: int,
    lat: float = Query(..., description="Latitude of telemetry probe/device"),
    lon: float = Query(..., description="Longitude of telemetry probe/device"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Checks if a given GPS coordinate point falls strictly inside the farm plot polygon boundary.
    """
    plot = ensure_plot_access(db, plot_id, current_user)

    if IS_POSTGRES and plot.geom is not None:
        is_inside = bool(
            db.query(
                func.ST_Contains(
                    FarmPlot.geom,
                    func.ST_SetSRID(func.ST_MakePoint(lon, lat), 4326),
                )
            )
            .filter(FarmPlot.id == plot_id)
            .scalar()
        )
    else:
        is_inside = GeospatialService.is_point_in_plot(plot.polygon_geojson, lat=lat, lon=lon)
    return {
        "plot_id": plot_id,
        "plot_name": plot.plot_name,
        "point": {"lat": lat, "lon": lon},
        "is_inside_polygon": is_inside
    }

@router.delete("/{plot_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_roles("admin"))])
def delete_farm_plot(plot_id: int, db: Session = Depends(get_db)):
    """
    Delete a farm plot and associated telemetry and scores.
    """
    plot = db.query(FarmPlot).filter(FarmPlot.id == plot_id).first()
    if not plot:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Farm plot not found.")
    db.delete(plot)
    db.commit()
    return None
