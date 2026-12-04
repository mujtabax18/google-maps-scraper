"""Shared geometry for the real area research map and radius analysis."""
from dataclasses import dataclass
import math

EARTH_RADIUS_KM = 6371.0088
MIN_RADIUS_KM, MAX_RADIUS_KM = 0.1, 5.0


def validate_radius(value):
    try:
        radius = float(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError('Enter a radius from 0.1 to 5 km (use a decimal point).') from None
    if not math.isfinite(radius) or not MIN_RADIUS_KM <= radius <= MAX_RADIUS_KM:
        raise ValueError('Enter a radius from 0.1 to 5 km (use a decimal point).')
    return radius


@dataclass(frozen=True)
class AreaSelection:
    latitude: float
    longitude: float
    radius_km: float


def circle_coordinates(latitude, longitude, radius_km):
    """Sample latitude/longitude points at a constant spherical ground distance."""
    radius = validate_radius(radius_km) / EARTH_RADIUS_KM
    lat, lon = math.radians(latitude), math.radians(longitude)
    points = []
    for degrees in range(0, 361, 3):
        bearing = math.radians(degrees)
        destination_lat = math.asin(math.sin(lat) * math.cos(radius) +
                                    math.cos(lat) * math.sin(radius) * math.cos(bearing))
        destination_lon = lon + math.atan2(math.sin(bearing) * math.sin(radius) * math.cos(lat),
                                           math.cos(radius) - math.sin(lat) * math.sin(destination_lat))
        points.append((math.degrees(destination_lat), math.degrees(destination_lon)))
    return points
