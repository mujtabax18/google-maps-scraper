"""Read-only browsing and lossless exports independent of the scraper."""
from __future__ import annotations

import csv
import json
import math
import sqlite3
from pathlib import Path
from urllib.parse import urlencode

BUSINESS_FIELDS = (
    'name', 'categories', 'address', 'phone', 'phone_intl', 'email',
    'website', 'rating', 'review_count', 'business_status', 'hours',
    'description', 'neighborhood', 'price_level', 'lat', 'lng', 'plus_code',
    'owner_claimed', 'place_id', 'cid', 'ftid', 'reviews_url', 'query', 'added',
    'google_maps_url',
)
REVIEW_FIELDS = (
    'business_name', 'place_cid', 'review_id', 'reviewer_name', 'rating', 'text', 'date',
    'owner_reply', 'added',
)


def maps_url(row: dict) -> str:
    if row.get('cid'):
        return 'https://maps.google.com/?' + urlencode({'cid': row['cid']})
    params = {'api': '1', 'query': ' '.join(str(row.get(k) or '') for k in ('name', 'address'))}
    if row.get('place_id'):
        params['query_place_id'] = row['place_id']
    return 'https://www.google.com/maps/search/?' + urlencode(params)


def read_data(path: Path, cid: str | None = None) -> tuple[list[dict], list[dict]]:
    """Never create, migrate or write the selected state database."""
    if not path.exists():
        return [], []
    connection = sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True, timeout=2)
    connection.row_factory = sqlite3.Row
    try:
        connection.execute('BEGIN')
        tables = {r[0] for r in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if 'places' not in tables:
            raise ValueError('This file has no places table. Select a current scraper state database.')
        params = (cid,) if cid is not None else ()
        places_query = 'SELECT * FROM places' + (' WHERE cid = ?' if cid is not None else '') + ' ORDER BY name, cid'
        reviews_query = 'SELECT * FROM reviews' + (' WHERE place_cid = ?' if cid is not None else '') + ' ORDER BY place_cid, added'
        businesses = [dict(row) for row in connection.execute(places_query, params)]
        reviews = [dict(row) for row in connection.execute(reviews_query, params)] if 'reviews' in tables else []
        names = {row.get('cid'): row.get('name') for row in businesses}
        for row in businesses:
            row['google_maps_url'] = maps_url(row)
        for row in reviews:
            row['business_name'] = names.get(row.get('place_cid')) or ''
        return businesses, reviews
    finally:
        connection.close()


def navigation_url(row: dict) -> str:
    """Request navigation from the phone's current location, with text fallback."""
    destination = ' '.join(str(row.get(k) or '').strip() for k in ('name', 'address')).strip()
    try:
        lat, lng = float(row.get('lat')), float(row.get('lng'))
        if (math.isfinite(lat) and math.isfinite(lng) and -90 <= lat <= 90
                and -180 <= lng <= 180 and (lat, lng) != (0, 0)):
            destination = f'{lat},{lng}'
    except (TypeError, ValueError):
        pass
    if not destination:
        return ''
    params = {'api': '1', 'destination': destination, 'dir_action': 'navigate'}
    if row.get('place_id'):
        params['destination_place_id'] = str(row['place_id'])
    return 'https://www.google.com/maps/dir/?' + urlencode(params)


def export_rows(path: Path, rows: list[dict], fields: tuple[str, ...], *, navigation_rows: list[dict] | None = None) -> None:
    """JSON keeps native types; CSV/TSV are spreadsheet-safe; HTML is escaped."""
    if path.suffix.lower() == '.json':
        with path.open('w', encoding='utf-8') as stream:
            json.dump(rows, stream, ensure_ascii=False, indent=2)
    elif path.suffix.lower() == '.html':
        from .html_export import write_html
        links = None
        if navigation_rows is not None:
            links = []
            for location in navigation_rows:
                actions = []
                if any(location.get(field) for field in ('cid', 'place_id', 'name', 'address')):
                    actions.append((maps_url(location), 'Open Google Maps'))
                navigate = navigation_url(location)
                if navigate:
                    actions.append((navigate, 'Navigate'))
                links.append(actions)
        write_html(path, rows, fields, links)
    else:
        with path.open('w', encoding='utf-8-sig', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=fields, extrasaction='ignore', delimiter='\t' if path.suffix.lower() == '.tsv' else ',')
            writer.writeheader()
            for row in rows:
                # Prevent scraped text becoming executable spreadsheet formulas.
                writer.writerow({key: "'" + value if isinstance(value, str) and value.lstrip().startswith(('=', '+', '-', '@')) else value for key, value in row.items()})
