"""Optional AI translates intentions into a restricted search plan, never commands."""
import json
import os
import re
from urllib import request, error

PLAN_SCHEMA = {
    'type': 'object', 'additionalProperties': False,
    'properties': {
        'searches': {'type': 'array', 'minItems': 1, 'maxItems': 20, 'items': {
            'type': 'object', 'additionalProperties': False,
            'properties': {k: {'type': 'string'} for k in ('category', 'location', 'query')},
            'required': ['category', 'location', 'query']}},
        'rationale': {'type': 'string'}},
    'required': ['searches', 'rationale'],
}
INSTRUCTIONS = '''Convert the user's request into a Google Maps search plan, not business results.
Return only JSON matching the schema below. Include 1 to 20 distinct searches.
Each search must have either category AND location with query empty, OR a free query
with category and location empty. Do not invent business listings, URLs, credentials,
commands, file paths or scraper flags. Use precise search phrases and locations.
Explain limitations or ambiguous assumptions in rationale. Do not claim to have searched.
Schema: ''' + json.dumps(PLAN_SCHEMA)


def browser_prompt(text):
    if not text.strip():
        raise ValueError('Describe the businesses and locations you want first.')
    return INSTRUCTIONS + '\n\nUser request:\n' + text.strip()


def clean_pasted_json(text):
    """Remove copy/paste line continuations only outside JSON strings.

    Keep escapes inside values intact, including quoted text and backslashes.
    This accepts the extra trailing slashes sometimes copied with browser replies.
    """
    result, quoted, escaped, i = [], False, False, 0
    while i < len(text):
        char = text[i]
        if quoted:
            result.append(char)
            if escaped:
                escaped = False
            elif char == chr(92):
                escaped = True
            elif char == '"':
                quoted = False
            i += 1
            continue
        if char == '"':
            quoted = True
        elif char == chr(92):
            end = i
            while end < len(text) and text[end] == chr(92):
                end += 1
            tail = end
            while tail < len(text) and text[tail] in ' \t':
                tail += 1
            if tail == len(text) or text[tail] in '\r\n':
                i = end
                continue
        elif text.startswith('&#x20;', i) or text.startswith('&nbsp;', i):
            result.append(' ')
            i += 6
            continue
        result.append(char)
        i += 1
    return ''.join(result)


def validate_plan(raw):
    if isinstance(raw, str):
        if len(raw) > 100_000:
            raise ValueError('Plan is too large (maximum 100,000 characters).')
        text = raw.strip()
        fences = re.findall(r'```(?:json)?[ \t]*\r?\n(.*?)```', text, re.DOTALL | re.IGNORECASE)
        if len(fences) == 1:
            text = fences[0].strip()
        text = clean_pasted_json(text)
        try:
            raw = json.loads(text)
        except json.JSONDecodeError as exc:
            raise ValueError(f'Could not read the reply near line {exc.lineno}, column {exc.colno}. Paste the complete JSON reply from GPT, including its opening and closing braces.') from None
        except RecursionError:
            raise ValueError('The pasted reply is too deeply nested. Paste a search plan with searches and rationale.') from None
    if not isinstance(raw, dict) or set(raw) != {'searches', 'rationale'}:
        raise ValueError('Plan must contain only searches and rationale.')
    if not isinstance(raw['rationale'], str) or len(raw['rationale']) > 5000:
        raise ValueError('Rationale must be text of at most 5,000 characters.')
    searches = raw['searches']
    if not isinstance(searches, list) or not 1 <= len(searches) <= 20:
        raise ValueError('A plan needs 1–20 searches.')
    clean, seen = [], set()
    for item in searches:
        if not isinstance(item, dict) or set(item) != {'category', 'location', 'query'}:
            raise ValueError('Each search must contain only category, location and query.')
        if any(not isinstance(v, str) or len(v) > 500 or any(ord(c) < 32 for c in v) for v in item.values()):
            raise ValueError('Search values must be single-line text of at most 500 characters.')
        item = {k: v.strip() for k, v in item.items()}
        if not ((item['query'] and not item['category'] and not item['location']) or
                (not item['query'] and item['category'] and item['location'])):
            raise ValueError('Use category + location OR a free query for each search.')
        if any(v.startswith('-') for v in item.values() if v):
            raise ValueError('Search text cannot start with a command-line option.')
        key = tuple(item[k].casefold() for k in ('category', 'location', 'query'))
        if key in seen:
            raise ValueError('Remove duplicate searches.')
        seen.add(key)
        clean.append(item)
    return {'searches': clean, 'rationale': raw['rationale'].strip()}


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def openai_response(text, model, api_key='', timeout=45, usage_store=None):
    """No tools/web access; transmit only the entered request and plan schema."""
    browser_prompt(text)
    key = api_key.strip() or os.environ.get('OPENAI_API_KEY', '').strip()
    if not key:
        raise ValueError('Enter an API key in Settings or set OPENAI_API_KEY. Browser planning needs no key.')
    if not model.strip():
        raise ValueError('Enter a structured-output capable OpenAI model in Settings.')
    body = {'model': model.strip(), 'store': False, 'instructions': INSTRUCTIONS,
            'input': text, 'max_output_tokens': 4000,
            'text': {'format': {'type': 'json_schema', 'name': 'maps_search_plan',
                                'strict': True, 'schema': PLAN_SCHEMA}}}
    if usage_store is not None:
        body['max_output_tokens'] = usage_store.limits('openai')[2]
        # Byte-based allowance includes schema and framing headroom; not a tokenizer.
        allowance = len(json.dumps(body).encode()) + 4096 + body['max_output_tokens']
        reservation = usage_store.reserve('openai', allowance)
    req = request.Request('https://api.openai.com/v1/responses',
                          data=json.dumps(body).encode(), method='POST',
                          headers={'Content-Type': 'application/json', 'Authorization': 'Bearer ' + key})
    try:
        with request.build_opener(NoRedirect).open(req, timeout=timeout) as response:
            data = json.loads(response.read(1_000_001))
    except error.HTTPError as exc:
        exc.close()
        # Never show provider bodies or headers, which can contain request data.
        raise ValueError(f'OpenAI returned HTTP {exc.code}. Check the model, account, key or quota; no search was started.') from None
    except (error.URLError, TimeoutError, OSError, ValueError):
        raise ValueError('OpenAI request failed or returned an unreadable response. No search was started.') from None
    if usage_store is not None:
        usage_store.complete(reservation, data.get('usage'))
    if data.get('status') != 'completed':
        raise ValueError('OpenAI did not complete the plan. Try again or use browser planning.')
    content = [c for item in data.get('output', []) if item.get('type') == 'message'
               for c in item.get('content', [])]
    if any(c.get('type') == 'refusal' for c in content):
        raise ValueError('OpenAI declined this request. Edit your request or plan manually.')
    return ''.join(c.get('text', '') for c in content if c.get('type') == 'output_text')
