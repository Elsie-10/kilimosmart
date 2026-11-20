import json
import math
from typing import Tuple, Dict, Any, List
from shapely.geometry import Polygon, Point, mapping
from shapely.validation import explain_validity

class GeospatialService:
    @staticmethod
    def validate_and_parse_polygon(coordinates: List[List[List[float]]]) -> Tuple[Polygon, float, float, float]:
        """
        Validates GeoJSON polygon coordinate rings:
        - Coordinates structure: [[[lon, lat], [lon, lat], ...]]
        - Must be closed (first point equals last point)
        - Must be geometrically valid
        Returns: (shapely_polygon, acreage, centroid_lat, centroid_lon)
        """
        if not coordinates or not coordinates[0]:
            raise ValueError("Polygon must contain at least one exterior linear ring of coordinates.")
        
        exterior_ring = coordinates[0]
        if len(exterior_ring) < 4:
            raise ValueError("A polygon exterior ring must have at least 4 coordinate pairs (first and last identical).")

        # Ensure ring is closed
        if exterior_ring[0] != exterior_ring[-1]:
            exterior_ring.append(exterior_ring[0])

        poly = Polygon(exterior_ring)
        if not poly.is_valid:
            reason = explain_validity(poly)
            raise ValueError(f"Invalid polygon geometry: {reason}")

        # Centroid
        centroid = poly.centroid
        centroid_lon = centroid.x
        centroid_lat = centroid.y

        # Calculate approximate geodesic area in acres for equatorial Kenya
        # 1 degree latitude ~= 111,139 meters
        # 1 degree longitude ~= 111,320 * cos(lat) meters
        lat_rad = math.radians(centroid_lat)
        m_per_deg_lat = 111139.0
        m_per_deg_lon = 111320.0 * math.cos(lat_rad)
        
        # Scale coords to meters to compute area
        projected_ring = [(lon * m_per_deg_lon, lat * m_per_deg_lat) for lon, lat in exterior_ring]
        projected_poly = Polygon(projected_ring)
        area_sq_meters = abs(projected_poly.area)
        
        # 1 acre = 4046.8564224 square meters
        acreage = round(area_sq_meters / 4046.8564224, 2)
        if acreage <= 0.0:
            acreage = 0.01

        return poly, acreage, centroid_lat, centroid_lon

    @staticmethod
    def is_point_in_plot(polygon_geojson_str: str, lat: float, lon: float) -> bool:
        """
        Checks whether a GPS coordinate (lat, lon) is contained inside the farm plot polygon.
        """
        data = json.loads(polygon_geojson_str)
        coords = data["coordinates"][0]
        poly = Polygon(coords)
        pt = Point(lon, lat)
        return poly.contains(pt)

    @staticmethod
    def serialize_polygon(poly: Polygon) -> str:
        return json.dumps(mapping(poly))
