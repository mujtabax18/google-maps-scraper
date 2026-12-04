"""Fictional records shared by the offline demo and screenshot generator."""
from pathlib import Path
import sqlite3
import math

from .area_geometry import EARTH_RADIUS_KM
from google_maps_scraper.database import Database


def create_demo(path):
    database = Database(path)
    database.close()
    connection = sqlite3.connect(path)
    try:
        samples = [
            ('Example Dental Studio', 'Dentist,Dental clinic', 4.8, 120),
            ('Demo Family Dentistry', 'Dentist,Dental clinic', 4.6, 85),
            ('Sample Health Centre', 'Medical clinic', 4.7, 64),
            ('Example Coffee House', 'Cafe,Coffee shop', 4.5, 210),
            ('Demo Design Office', 'Design agency', 4.9, 42),
            ('Sample Bookshop', 'Book store', 4.8, 150),
            ('Example City Dental', 'Dentist', 4.4, 97),
            ('Demo Corner Cafe', 'Cafe', 4.6, 73),
        ]
        for index, (name, categories, rating, review_count) in enumerate(samples, 1):
            connection.execute('''INSERT INTO places
                (cid, name, categories, address, phone, phone_intl, email, website,
                 rating, review_count, business_status, hours, description,
                 neighborhood, owner_claimed, query, added)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''', (
                f'demo-{index}', name, categories,
                f'{index} Example Street, Example City',
                f'+1 202-555-{100 + index:04d}', f'+1202555{100 + index:04d}',
                f'demo{index}@example.com', f'https://example.com/business-{index}',
                rating, review_count, 'OPERATIONAL',
                'Monday–Friday: 09:00–17:00|Saturday: 10:00–14:00|Sunday: Closed',
                'Fictional listing created solely to demonstrate the interface. No real business or customer data is shown.',
                'Example District', 1, 'Demonstration dataset', '2026-12-04T12:00:00+00:00',
            ))
        # Synthetic coordinates belong to the fictional offline district only.
        for index, (east, north) in enumerate(((.3, .2), (-.5, .4), (1, -.4), (.6, 1.1), (-1.2, -.6), (2.5, 1), (-.8, -1), (1.6, .3)), 1):
            lat = math.degrees(north / EARTH_RADIUS_KM)
            lng = math.degrees(east / EARTH_RADIUS_KM)
            connection.execute('UPDATE places SET lat=?, lng=? WHERE cid=?', (lat, lng, f'demo-{index}'))
        connection.execute('''INSERT INTO reviews
            (place_cid, review_id, reviewer_name, rating, text, date, owner_reply, added)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)''', (
            'demo-1', 'demo-review-1', 'Demo reviewer', 5,
            'Fictional review for interface demonstration.', 'Demo date',
            'Fictional owner reply.', '2026-12-04T12:00:00+00:00',
        ))
        connection.commit()
    finally:
        connection.close()
