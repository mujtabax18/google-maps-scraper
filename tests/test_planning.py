"""Offline planner validation, provider-boundary and saved-response checks."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, MagicMock
from urllib.error import HTTPError, URLError
from desktop_gui.planning import browser_prompt, validate_plan, openai_response

PLAN = {'searches': [{'category': 'Dentists', 'location': 'Example City', 'query': ''},
                     {'category': '', 'location': '', 'query': 'bookshops in Example City'}],
        'rationale': 'Two specific searches. Coverage depends on Maps.'}


class PlanningTests(unittest.TestCase):
    def test_schema_rejects_extra_fields_and_ambiguous_or_oversized_searches(self):
        self.assertEqual(validate_plan('```json\n' + json.dumps(PLAN) + '\n```'), PLAN)
        for bad in [None, [], {'searches': []}, dict(PLAN, command='echo'),
                    dict(PLAN, searches=PLAN['searches'] * 11)]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                validate_plan(bad)
        for item in [dict(PLAN['searches'][0], query='also free'),
                     dict(PLAN['searches'][0], query='', location=''),
                     dict(PLAN['searches'][0], category='--fresh'),
                     dict(PLAN['searches'][0], category='line\nbreak'),
                     dict(PLAN['searches'][0], category=True),
                     dict(PLAN['searches'][0], path='private')]:
            with self.subTest(item=item), self.assertRaises(ValueError):
                validate_plan(dict(PLAN, searches=[item]))
        with self.assertRaises(ValueError):
            validate_plan(dict(PLAN, searches=[PLAN['searches'][0]] * 2))
        with self.assertRaises(ValueError):
            validate_plan('x' * 100001)
        with self.assertRaises(ValueError):
            browser_prompt(' ')

    def test_browser_copy_formatting_preserves_string_escapes(self):
        plan = {'searches': [{'category': 'Example "Cafe"', 'location': 'Example City', 'query': ''}],
                'rationale': 'Quoted "text", backslash \\, and line break\nremain intact.'}
        text = json.dumps(plan, indent=2)
        for slash_count in (1, 3):
            pasted = (chr(92) * slash_count + '\n').join(text.splitlines())
            self.assertEqual(validate_plan(pasted), plan)
            self.assertEqual(validate_plan('Here is your plan:\n```json\n' + pasted + '\n```\nDone.'), plan)
        entities = text.replace('\n  ', '\n&#x20; ')
        self.assertEqual(validate_plan(entities), plan)
        # Do not repair arbitrary invalid JSON or add executable fields.
        for raw in ('{"searches": [}', '{"command": "echo"}', text.replace('"Example City"', '"Example\nCity"')):
            with self.assertRaises(ValueError):
                validate_plan(raw)

    def test_openai_boundary_sends_only_intention_schema_and_transient_key(self):
        opener = MagicMock()
        response = opener.open.return_value.__enter__.return_value
        response.read.return_value = json.dumps({'status': 'completed', 'output': [
            {'type': 'message', 'content': [{'type': 'output_text', 'text': json.dumps(PLAN)}]}]}).encode()
        with patch('desktop_gui.planning.request.build_opener', return_value=opener):
            self.assertEqual(validate_plan(openai_response('Find dentists', 'example-model', 'example-test-key')), PLAN)
        args, kwargs = opener.open.call_args
        req = args[0]
        body = json.loads(req.data)
        self.assertEqual(req.full_url, 'https://api.openai.com/v1/responses')
        self.assertEqual(body['input'], 'Find dentists')
        self.assertFalse(body['store'])
        self.assertNotIn('tools', body)
        self.assertNotIn('example-test-key', req.data.decode())
        self.assertEqual(kwargs['timeout'], 45)
        self.assertTrue(body['text']['format']['strict'])

    def test_provider_failures_are_actionable_without_leaking_response_bodies(self):
        for failure in [HTTPError('https://example.com', 429, 'private details', {}, None),
                        URLError('private details'), TimeoutError('private details')]:
            opener = MagicMock()
            opener.open.side_effect = failure
            with patch('desktop_gui.planning.request.build_opener', return_value=opener), self.assertRaises(ValueError) as caught:
                openai_response('Example request', 'example-model', 'example-test-key')
            self.assertNotIn('private details', str(caught.exception))
        with patch.dict(os.environ, {'OPENAI_API_KEY': ''}), self.assertRaises(ValueError):
            openai_response('Example request', 'example-model')
        for payload in [{'status': 'incomplete'}, {'status': 'completed', 'output': [
                {'type': 'message', 'content': [{'type': 'refusal', 'refusal': 'No'}]}]}]:
            opener = MagicMock()
            opener.open.return_value.__enter__.return_value.read.return_value = json.dumps(payload).encode()
            with patch('desktop_gui.planning.request.build_opener', return_value=opener), self.assertRaises(ValueError):
                openai_response('Example request', 'example-model', 'example-test-key')

    def test_private_plan_history_keeps_response_reviews_and_link(self):
        from desktop_gui.history import History
        with tempfile.TemporaryDirectory() as temp:
            history = History(Path(temp) / 'example.sqlite3')
            key = history.save_plan('Browser', 'Example request', json.dumps(PLAN), PLAN)
            history.review('plans', key, 'Good', 'Useful searches')
            batch = history.start('Dentists in Example City', key)
            history.found(batch, [{'cid': 'example-id', 'name': 'Example Clinic', 'is_new': False}], 'Later worker')
            history.found(batch, [{'cid': 'example-id', 'name': 'Example Clinic', 'is_new': True}], 'Earlier worker')
            self.assertEqual(history.rows()[0]['new'], 1)
            self.assertEqual(history.rows()[0]['existing'], 0)
            history.finish(batch, 'Stopped')
            reopened = History(Path(temp) / 'example.sqlite3')
            self.assertEqual(reopened.plans()[0]['quality'], 'Good')
            self.assertEqual(reopened.plans()[0]['notes'], 'Useful searches')
            self.assertEqual(reopened.rows()[0]['plan_id'], key)
