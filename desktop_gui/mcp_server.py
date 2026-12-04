"""Optional stdio MCP planning bridge. No scraper/database access or execution tools."""
from .planning import PLAN_SCHEMA, browser_prompt, validate_plan
from .mcp_inbox import inbox_history


def plan_contract() -> dict:
    """Get the JSON contract and instructions for translating intentions to Maps searches."""
    return {'schema': PLAN_SCHEMA, 'instructions': browser_prompt('Describe the requested business searches.'),
            'next_step': 'Validate the plan, then save it. The user reviews/runs it in the GUI.'}


def check_search_plan(plan_json: str) -> dict:
    """Validate 1–20 searches; reject commands, extra fields, invalid or ambiguous inputs."""
    return validate_plan(plan_json)


def save_search_plan(intention: str, plan_json: str) -> dict:
    """Save a validated search plan in the private local GUI inbox; never start extraction."""
    if not isinstance(intention, str) or not intention.strip() or len(intention) > 10000:
        raise ValueError('Intention must contain 1–10,000 characters.')
    plan = validate_plan(plan_json)
    key = inbox_history().save_plan('MCP', intention.strip(), plan_json, plan)
    return {'id': key, 'searches': len(plan['searches']), 'status': 'Awaiting user review in GUI',
            'next_step': 'AI planner → Load MCP inbox → Load saved response → Validate and save response → Run reviewed plan'}


def create_server():
    try:
        from mcp.server.fastmcp import FastMCP
        from mcp.types import ToolAnnotations
    except ImportError:
        raise SystemExit('Optional MCP support is missing. Install: python -m pip install -r requirements-mcp.txt') from None
    server = FastMCP('Maps Explorer Planner', instructions=(
        'Translate human intentions to search-plan JSON. Do not invent business data. '
        'Use plan_contract, check_search_plan and save_search_plan. '
        'The user reviews and starts extraction separately in the GUI.'))
    server.tool(annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False))(plan_contract)
    server.tool(annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False))(check_search_plan)
    server.tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=False))(save_search_plan)
    return server


if __name__ == '__main__':
    create_server().run(transport='stdio')
