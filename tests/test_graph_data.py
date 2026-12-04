import unittest
from datetime import date

from desktop_gui.graph_data import build_graph_data, discovery_series


class GraphDataTests(unittest.TestCase):
    def test_matching_data_and_missing_values(self):
        businesses = [
            {'categories': 'Cafe,cafe, Bakery', 'rating': 4.8, 'review_count': 100,
             'email': 'demo@example.com', 'phone': ' ', 'website': 'https://example.com',
             'business_status': 'OPERATIONAL', 'neighborhood': 'Example District',
             'added': '2026-12-03T23:00:00-02:00'},
            {'categories': 'CAFE', 'rating': 3.5, 'review_count': 0,
             'phone': '555-0100', 'business_status': 'CLOSED_TEMPORARILY',
             'neighborhood': 'example district', 'added': '2026-12-02'},
            {'rating': 0, 'review_count': None, 'added': 'invalid'},
        ]
        data = build_graph_data(businesses, [{'rating': 5}, {'rating': None}])
        self.assertEqual(data['business_count'], 3)
        self.assertAlmostEqual(data['average_rating'], 4.15)
        self.assertEqual(data['rated_count'], 2)
        self.assertEqual(data['reported_reviews'], 100)
        self.assertEqual(data['known_review_counts'], 2)
        self.assertEqual(data['saved_reviews'], 2)
        self.assertEqual(data['categories'], [('cafe', 2), ('Bakery', 1)])
        self.assertEqual(dict(data['districts']), {'Example District': 2})
        self.assertEqual(data['district_missing'], 1)
        self.assertEqual(dict(data['contacts']), {'Email': 1, 'Phone': 1, 'Website': 1})
        self.assertEqual(dict(data['ratings'])['Unknown'], 1)
        self.assertEqual(dict(data['volumes'])['0'], 1)
        self.assertEqual(dict(data['volumes'])['Unknown'], 1)
        self.assertEqual(dict(data['statuses'])['Unknown'], 1)
        self.assertEqual(dict(data['review_stars'])['5 ★'], 1)
        self.assertEqual(data['trend'], [('2026-12-02', 1), ('2026-12-03', 0), ('2026-12-04', 1)])
        self.assertEqual(data['missing_dates'], 1)

    def test_empty_and_bad_numeric_values(self):
        empty = build_graph_data([], [])
        self.assertIsNone(empty['average_rating'])
        self.assertEqual(empty['trend'], [])
        bad = build_graph_data([{'rating': float('nan'), 'review_count': -1}], [{'rating': 3.5}])
        self.assertIsNone(bad['average_rating'])
        self.assertEqual(dict(bad['volumes'])['Unknown'], 1)
        self.assertEqual(dict(bad['review_stars'])['Unknown'], 1)

    def test_timeline_preserves_counts_and_bounds(self):
        for dates in ([date(2026, 1, 1), date(2026, 6, 1)],
                      [date(1990, 1, 1), date(2026, 12, 1)],
                      [date(1, 1, 1), date(9999, 12, 31)]):
            series, _ = discovery_series(dates)
            self.assertLessEqual(len(series), 12)
            self.assertEqual(sum(v for _, v in series), len(dates))
            self.assertTrue(any(v == 0 for _, v in series))
