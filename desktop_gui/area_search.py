"""GUI-only grid center adapter; original scraper sources and CLI stay untouched."""
from contextlib import contextmanager
import math


def selected_center(value, radius):
    try:
        lat, lng = map(float, value.split(','))
        radius = float(radius)
        if not all(math.isfinite(v) for v in (lat, lng, radius)) or not -85 <= lat <= 85 or not -180 <= lng <= 180 or not .1 <= radius <= 5:
            raise ValueError
        dlat = radius / 111.32
        dlng = radius / (111.32 * max(.1, math.cos(math.radians(lat))))
        if abs(lng) + dlng > 180 or abs(lat) + dlat > 85:
            raise ValueError
    except (ValueError, TypeError, OverflowError):
        raise ValueError('Choose a center below 85° latitude, away from the date line, with a radius of 0.1–5 km.') from None
    return lat, lng, [lat - dlat, lat + dlat, lng - dlng, lng + dlng]


@contextmanager
def grid_center(value=None, radius=None):
    if value is None:
        yield
        return
    from google_maps_scraper import grid
    result = selected_center(value, radius)
    original = grid.geocode
    grid.geocode = lambda location: result
    try:
        yield
    finally:
        grid.geocode = original


def runner_area(arguments):
    """Strip the optional GUI-only prefix before the original argparse sees it."""
    args = list(arguments)
    center = None
    if args and args[0].startswith('--gui-area='):
        center = args.pop(0).partition('=')[2]
    if center is not None:
        if '--all' not in args or '--radius-km' not in args or '--query' in args:
            raise ValueError('A selected area requires a category grid search and radius.')
        index = args.index('--radius-km')
        radius = args[index + 1] if index + 1 < len(args) else None
        selected_center(center, radius)
    else:
        radius = None
    return args, center, radius
