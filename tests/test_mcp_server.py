"""Real local stdio MCP handshake and tool calls; optional SDK, no HTTP/provider."""
from datetime import timedelta
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest


@unittest.skipUnless(importlib.util.find_spec('mcp'), 'Optional MCP SDK not installed; install requirements-mcp.txt')
class MCPProtocolTests(unittest.IsolatedAsyncioTestCase):
    async def test_stdio_contract_validation_and_private_inbox(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client
        from desktop_gui.history import History
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as temp:
            inbox = Path(temp) / 'inbox.sqlite3'
            env = dict(os.environ, MAPS_EXPLORER_INBOX=str(inbox))
            params = StdioServerParameters(command=sys.executable,
                args=['-m', 'desktop_gui.mcp_server'], cwd=str(root), env=env)
            async with stdio_client(params) as streams:
                async with ClientSession(*streams, read_timeout_seconds=timedelta(seconds=10)) as session:
                    initialized = await session.initialize()
                    self.assertEqual(initialized.serverInfo.name, 'Maps Explorer Planner')
                    listed = await session.list_tools()
                    self.assertEqual({t.name for t in listed.tools},
                                     {'plan_contract', 'check_search_plan', 'save_search_plan'})
                    contract = await session.call_tool('plan_contract', {})
                    self.assertFalse(contract.isError)
                    text = '\n'.join(c.text for c in contract.content if c.type == 'text')
                    self.assertIn('category', text)
                    self.assertIn('rationale', text)
                    self.assertFalse(inbox.exists())
                    invalid = await session.call_tool('save_search_plan', {'intention': 'Example request', 'plan_json': '{"command":"echo"}'})
                    self.assertTrue(invalid.isError)
                    self.assertFalse(inbox.exists())
                    plan = {'searches': [{'category': 'Dentists', 'location': 'Example City', 'query': ''}], 'rationale': 'Fictional test'}
                    checked = await session.call_tool('check_search_plan', {'plan_json': json.dumps(plan)})
                    self.assertFalse(checked.isError)
                    saved = await session.call_tool('save_search_plan', {'intention': 'Example request', 'plan_json': json.dumps(plan)})
                    self.assertFalse(saved.isError)
                    rows = History(inbox, sidecar=False).plans()
                    self.assertEqual(len(rows), 1)
                    self.assertEqual(json.loads(rows[0]['plan']), plan)
                    self.assertEqual(rows[0]['request'], 'Example request')
                    self.assertEqual(list(Path(temp).iterdir()), [inbox])
