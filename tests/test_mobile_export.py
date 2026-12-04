"""Offline destination accuracy and HTML escaping checks using fictional places."""
import tempfile
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from desktop_gui.data import export_rows, navigation_url


class MobileExportTests(unittest.TestCase):
    def test_destination_fallbacks_and_place_identity(self):
        row = {'name': 'Example Clinic', 'address': '1 Fictional Road',
               'place_id': 'fictional-place', 'lat': 0, 'lng': 12}
        params = parse_qs(urlparse(navigation_url(row)).query)
        self.assertEqual(params['destination'], ['0.0,12.0'])
        self.assertEqual(params['destination_place_id'], ['fictional-place'])
        self.assertNotIn('origin', params)
        for lat, lng in [(None, None), (0, 0), ('nan', 2), (91, 2), (1, 181)]:
            row.update(lat=lat, lng=lng)
            params = parse_qs(urlparse(navigation_url(row)).query)
            self.assertEqual(params['destination'], ['Example Clinic 1 Fictional Road'])
        self.assertEqual(navigation_url({}), '')

    def test_html_links_are_safe_and_independent_of_displayed_columns(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / 'places.html'
            locations = [{'name': '<script>Example</script>', 'address': 'A & B',
                          'place_id': '\" onclick=\"bad', 'cid': 'fictional-1'}, {}]
            export_rows(path, [{'rating': 4}, {'rating': 3}], ('rating',),
                        navigation_rows=locations)
            result = path.read_text()
            self.assertIn('Navigate</a>', result)
            self.assertIn('Open Google Maps</a>', result)
            self.assertIn('Location unavailable', result)
            self.assertNotIn('<script>Example', result)
            self.assertNotIn(' onclick="bad', result)
            self.assertIn('&amp;destination=', result)
            self.assertIn('name="viewport"', result)
            export_rows(path, [{'business_name': 'Example Clinic'}], ('business_name',))
            self.assertNotIn('Navigate</a>', path.read_text())

    @unittest.skipUnless(__import__('os').environ.get('MAPS_HTML_BROWSER_TESTS') == '1',
                         'Optional headless Chromium checks; set MAPS_HTML_BROWSER_TESTS=1')
    def test_filters_sorting_and_navigation_in_browser(self):
        import json
        import re
        import shutil
        import subprocess
        from html import unescape
        browser = shutil.which('chromium')
        self.assertIsNotNone(browser, 'Chromium is required for this opt-in check')
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / 'places.html'
            rows = [
                {'name': 'Example Alpha', 'categories': 'Cafe, Bakery', 'rating': 4.5, 'review_count': 10},
                {'name': 'Example Beta', 'categories': 'Cafe', 'rating': 4.8, 'review_count': 2},
                {'name': 'Example Gamma', 'categories': 'Cafe supplies', 'rating': None, 'review_count': 100},
            ]
            export_rows(path, rows, ('name', 'categories', 'rating', 'review_count'), navigation_rows=rows)
            harness = r'''
<script>
try {
 const checks = [];
 const assert = (ok, label) => { if (!ok) throw Error(label); checks.push(label); };
 const set = (selector, value, event='input') => {
   const el = document.querySelector(selector); el.value=value; el.dispatchEvent(new Event(event));
 };
 const visible = () => Array.from(document.querySelectorAll('tbody tr')).filter(row => !row.hidden);
 const names = () => visible().map(row => row.querySelector('td[data-value]').textContent).join(',');
 const reset = () => document.querySelector('#reset').click();
 assert(!document.querySelector('#controls').hidden && visible().length === 3, 'initial records');
 set('#category', 'cafe', 'change');
 assert(names() === 'Example Alpha,Example Beta', 'exact comma-separated categories');
 set('[data-filter="2"][data-bound="min"]', '4.6');
 assert(names() === 'Example Beta', 'combined category and minimum rating');
 set('[data-filter="2"][data-bound="max"]', '4.0');
 assert(visible().length === 0 && document.querySelector('#status').textContent.includes('Minimum'), 'invalid range');
 reset(); set('#sort', '3', 'change');
 assert(names() === 'Example Beta,Example Alpha,Example Gamma', 'numeric ascending sort');
 set('#direction', 'desc', 'change');
 assert(names() === 'Example Gamma,Example Alpha,Example Beta', 'numeric descending sort');
 set('#sort', '2', 'change');
 assert(names() === 'Example Beta,Example Alpha,Example Gamma', 'missing numeric values last');
 reset();
 const header = document.querySelector('th[data-column="0"]');
 header.querySelector('button').click(); header.querySelector('button').click();
 assert(header.getAttribute('aria-sort') === 'descending' && names().startsWith('Example Gamma'), 'tap header toggles sort');
 set('#search', 'alpha');
 assert(names() === 'Example Alpha', 'case insensitive global search');
 const link = visible()[0].querySelector('a[href*="/dir/"]');
 assert(new URL(link.href).searchParams.get('destination') === 'Example Alpha', 'navigation remains attached after sorting');
 set('[data-filter="0"]', 'beta');
 assert(visible().length === 0 && !document.querySelector('#empty').hidden, 'combined text filters and no matches');
 reset(); assert(names() === 'Example Alpha,Example Beta,Example Gamma', 'reset restores original order');
 document.body.dataset.testResult = JSON.stringify({checks});
} catch (error) { document.body.dataset.testResult = JSON.stringify({error: String(error)}); }
</script>
'''
            path.write_text(path.read_text().replace('</body>', harness + '</body>'))
            result = subprocess.run([browser, '--headless', '--no-sandbox', '--disable-gpu',
                '--disable-background-networking', '--no-first-run',
                '--host-resolver-rules=MAP * ~NOTFOUND',
                '--user-data-dir=' + str(Path(temporary) / 'profile'), '--dump-dom', path.as_uri()],
                capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr[-1000:])
            match = re.search(r'data-test-result="([^"]+)"', result.stdout)
            self.assertIsNotNone(match, result.stdout[-2000:])
            report = json.loads(unescape(match.group(1)))
            self.assertNotIn('error', report)
            self.assertEqual(len(report['checks']), 12)
