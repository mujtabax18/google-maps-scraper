"""Explicit provider requests. No credentials, responses, or queries are logged."""
import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from .area_analysis import coordinates
from .area_geometry import validate_radius

USER_AGENT = 'MapsExplorer/1.0 (+https://github.com/mujtabax18/google-maps-scraper)'
OVERPASS_URL = 'https://overpass-api.de/api/interpreter'
GOOGLE_URL = 'https://places.googleapis.com/v1/places:searchNearby'
MAX_BYTES = 8 * 1024 * 1024


def request_json(request, opener=None):
    try:
        with (opener or urlopen)(request, timeout=35) as response:
            raw = response.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError('Response too large. Choose a smaller area.')
        return json.loads(raw)
    except HTTPError as exc:
        code = exc.code
        exc.close()
        raise ValueError(f'Provider returned HTTP {code}. Check access/quota and try again later.') from None
    except (URLError, TimeoutError, OSError):
        raise ValueError('Provider unavailable or timed out. Try again later; no automatic retry.') from None
    except (json.JSONDecodeError, UnicodeError):
        raise ValueError('Provider returned an invalid response. Previous results were cleared.') from None


def osm_businesses(area, opener=None):
    lat, lng = coordinates(area.latitude, area.longitude)
    radius = validate_radius(area.radius_km) * 1000
    around = f'(around:{radius:.0f},{lat:.7f},{lng:.7f})'
    # Narrow commercial tags; civic amenities and unnamed features are not businesses.
    query = ('[out:json][timeout:25][maxsize:8388608];('
             f'nwr["shop"]["name"]{around};nwr["office"]["name"]{around};'
             f'nwr["craft"]["name"]{around};'
             f'nwr["amenity"~"^(restaurant|cafe|bar|pub|fast_food|dentist|clinic|pharmacy|bank|fuel)$"]["name"]{around};'
             f'nwr["tourism"~"^(hotel|motel|guest_house|hostel)$"]["name"]{around};);out center tags;')
    request = Request(OVERPASS_URL, data=urlencode({'data': query}).encode(),
                      headers={'User-Agent': USER_AGENT, 'Content-Type': 'application/x-www-form-urlencoded'})
    data = request_json(request, opener)
    if not isinstance(data, dict) or data.get('remark') or not isinstance(data.get('elements'), list):
        raise ValueError('OpenStreetMap query incomplete or invalid. Try a smaller area later.')
    rows = []
    for item in data['elements']:
        tags, center = item.get('tags', {}), item.get('center', item)
        if not tags.get('name'):
            continue
        rows.append({'osm_id': f"{item.get('type')}/{item.get('id')}", 'name': tags['name'],
                     'categories': ','.join(dict.fromkeys(tags[key].replace('_', ' ') for key in ('shop', 'office', 'craft', 'amenity', 'tourism') if tags.get(key))),
                     'lat': center.get('lat'), 'lng': center.get('lon'),
                     'website': tags.get('website', tags.get('contact:website', '')),
                     'phone': tags.get('phone', tags.get('contact:phone', '')),
                     'source': 'OpenStreetMap / ODbL'})
    return rows


def google_businesses(area, key, place_type='', opener=None):
    lat, lng = coordinates(area.latitude, area.longitude)
    radius = validate_radius(area.radius_km) * 1000
    if not key.strip() or any(c in key for c in '\r\n'):
        raise ValueError('Enter a valid session-only Google Places API key.')
    if place_type and (not place_type.isascii() or not place_type.replace('_', '').isalpha()):
        raise ValueError('Use a Google place type such as restaurant or dentist, or leave it blank.')
    body = {'maxResultCount': 20, 'rankPreference': 'DISTANCE',
            'locationRestriction': {'circle': {'center': {'latitude': lat, 'longitude': lng}, 'radius': radius}}}
    if place_type:
        body['includedTypes'] = [place_type]
    request = Request(GOOGLE_URL, data=json.dumps(body).encode(), headers={
        'User-Agent': USER_AGENT, 'Content-Type': 'application/json', 'X-Goog-Api-Key': key.strip(),
        'X-Goog-FieldMask': 'places.id,places.displayName,places.primaryType,places.location,places.rating,places.userRatingCount,places.attributions'})
    data = request_json(request, opener)
    if not isinstance(data, dict) or 'error' in data or not isinstance(data.get('places', []), list):
        raise ValueError('Google Places returned an invalid response.')
    rows = []
    for item in data.get('places', []):
        location = item.get('location', {})
        rows.append({'place_id': item.get('id'), 'name': item.get('displayName', {}).get('text', ''),
                     'categories': item.get('primaryType', '').replace('_', ' '),
                     'lat': location.get('latitude'), 'lng': location.get('longitude'),
                     'rating': item.get('rating'), 'review_count': item.get('userRatingCount'),
                     'attributions': item.get('attributions', []), 'source': 'Google Maps'})
    return rows


# Small session cache; explicit searches only, no typeahead or batch geocoding.
_location_cache = {}


def find_locations(query, opener=None):
    query = query.strip()
    if not query or len(query) > 250:
        raise ValueError('Enter a city or neighborhood (up to 250 characters).')
    if query.casefold() in _location_cache:
        return _location_cache[query.casefold()]
    request = Request('https://photon.komoot.io/api/?' + urlencode({'q': query, 'limit': 5}),
                      headers={'User-Agent': USER_AGENT})
    data = request_json(request, opener)
    if not isinstance(data, dict) or not isinstance(data.get('features'), list):
        raise ValueError('Location provider returned an invalid response.')
    results = []
    for feature in data['features'][:5]:
        point = feature.get('geometry', {}).get('coordinates', [])
        properties = feature.get('properties', {})
        if len(point) < 2:
            continue
        lat, lng = coordinates(point[1], point[0])
        if abs(lat) > 85:
            continue
        label = ', '.join(dict.fromkeys(str(properties[key]) for key in ('name', 'city', 'state', 'country') if properties.get(key)))
        results.append((label or f'{lat:.5f}, {lng:.5f}', lat, lng))
    if len(_location_cache) >= 128:
        _location_cache.pop(next(iter(_location_cache)))
    _location_cache[query.casefold()] = results
    return results
