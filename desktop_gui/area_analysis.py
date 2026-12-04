"""Source-independent, bounded geographic analysis of observed records."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import math

from .area_geometry import AreaSelection, EARTH_RADIUS_KM, validate_radius


def coordinates(lat, lng):
    try:
        if isinstance(lat, bool) or isinstance(lng, bool):
            raise ValueError
        lat, lng = float(lat), float(lng)
        if not math.isfinite(lat) or not math.isfinite(lng) or not -90 <= lat <= 90 or not -180 <= lng <= 180:
            raise ValueError
        return lat, lng
    except (ValueError, TypeError, OverflowError):
        raise ValueError('Enter valid latitude (−90 to 90) and longitude (−180 to 180).') from None


def distance_km(lat1, lon1, lat2, lon2):
    a, b = math.radians(lat1), math.radians(lat2)
    h = math.sin((b - a) / 2) ** 2 + math.cos(a) * math.cos(b) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(min(1, max(0, h))))


def categories(row):
    return {part.strip().casefold(): part.strip() for part in str(row.get('categories') or '').split(',') if part.strip()}


def number(value, low=0, high=math.inf):
    try:
        value = float(value)
        return value if math.isfinite(value) and low <= value <= high else None
    except (ValueError, TypeError, OverflowError):
        return None


@dataclass
class AreaReport:
    rows: list
    missing_coordinates: int
    duplicates: int
    outside: int
    category_counts: list
    density: float | None
    mean_rating: float | None
    rated_count: int
    review_total: int
    missing_ratings: int
    missing_review_counts: int


def analyze(rows, area, category=''):
    lat, lng = coordinates(area.latitude, area.longitude)
    radius = validate_radius(area.radius_km)
    seen, unique, duplicates = set(), [], 0
    for index, row in enumerate(rows):
        # IDs are source-scoped by the caller; unidentified records remain distinct.
        identity = next((f'{key}:{row[key]}' for key in ('cid', 'place_id', 'osm_id') if row.get(key)), f'row:{index}')
        if identity in seen:
            duplicates += 1
            continue
        seen.add(identity)
        unique.append(row)
    matches, missing, outside = [], 0, 0
    for row in unique:
        if category and category.casefold() not in categories(row):
            continue
        try:
            point = coordinates(row.get('lat'), row.get('lng'))
        except ValueError:
            missing += 1
            continue
        distance = distance_km(lat, lng, *point)
        if distance <= radius + 1e-8:
            matches.append(dict(row, distance_km=distance))
        else:
            outside += 1
    matches.sort(key=lambda row: (row['distance_km'], str(row.get('name') or '')))
    return summarize(matches, area=area, missing=missing, duplicates=duplicates, outside=outside)


def summarize(rows, *, area=None, missing=0, duplicates=0, outside=0):
    """Describe exactly the supplied business rows, including ungeocoded records."""
    counts, names = Counter(), {}
    ratings, reviews = [], []
    for row in rows:
        names.update(categories(row))
        counts.update(categories(row).keys())
        rating = number(row.get('rating'), 0, 5)
        if rating is not None and rating > 0:
            ratings.append(rating)
        review_count = number(row.get('review_count'))
        if review_count is not None:
            reviews.append(int(review_count))
    return AreaReport(rows, missing, duplicates, outside,
                      [(names[key], count) for key, count in sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))],
                      len(rows) / (math.pi * validate_radius(area.radius_km) ** 2) if area else None,
                      sum(ratings) / len(ratings) if ratings else None, len(ratings), sum(reviews),
                      len(rows) - len(ratings), len(rows) - len(reviews))
