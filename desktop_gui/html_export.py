"""Standalone, offline HTML tables with local filtering and sorting."""
from __future__ import annotations

import html
from pathlib import Path

NUMERIC_FIELDS = {'rating', 'review_count', 'lat', 'lng'}

STYLE = '''
:root { color-scheme: light dark; --page: #fff; --text: #18283c; --border: #8793a2; --panel: #f1f5fa; --link: #0757ba; }
body { font: 16px system-ui, sans-serif; margin: 1rem; background: var(--page); color: var(--text); }
h1 { font-size: 1.5rem; } .toolbar, .filters { display: flex; gap: .75rem; flex-wrap: wrap; align-items: end; }
label { display: grid; gap: .3rem; } input, select, button { font: inherit; padding: .65rem; border: 1px solid var(--border); border-radius: .3rem; background: var(--page); color: var(--text); }
input { min-width: 0; } button, summary { cursor: pointer; } button:focus-visible, a:focus-visible, input:focus-visible, select:focus-visible { outline: 3px solid var(--link); outline-offset: 2px; }
.toolbar > label:first-child { flex: 1 1 14rem; } details { margin: 1rem 0; padding: .75rem; background: var(--panel); border-radius: .4rem; }
.filters { padding-top: .75rem; } .filters label { flex: 1 1 12rem; } .range { display: flex; gap: .5rem; } .range input { width: 7rem; flex: 1; }
.table-scroll { overflow-x: auto; } table { border-collapse: collapse; width: 100%; min-width: 56rem; }
th, td { border: 1px solid var(--border); padding: .65rem; text-align: left; vertical-align: top; }
th { background: var(--panel); min-width: 8rem; } th button { width: 100%; text-align: left; border: 0; padding: .25rem; background: transparent; }
th[aria-sort="ascending"] button::after { content: ' ▲'; } th[aria-sort="descending"] button::after { content: ' ▼'; }
td { white-space: pre-wrap; overflow-wrap: anywhere; } a { color: var(--link); }
.map-action { display: block; background: #0757ba; color: white; padding: .75rem; margin: .25rem 0; border-radius: .3rem; text-decoration: none; min-width: 9rem; }
[hidden] { display: none !important; } #status { margin: .75rem 0; } #empty { padding: 1rem; background: var(--panel); }
@media (prefers-color-scheme: dark) { :root { --page: #162131; --text: #edf3fa; --border: #8d9bab; --panel: #23344a; --link: #9ecbff; } }
@media (max-width: 600px) { body { margin: .65rem; } .toolbar > label { flex: 1 1 40%; } .toolbar > label:first-child, #category-filter, .toolbar > button { flex: 1 1 100%; } }
@media print { .toolbar, details, .instructions { display: none; } .table-scroll { overflow: visible; } }
'''

SCRIPT = r'''
(() => {
  'use strict';
  const table = document.querySelector('table');
  const body = table.tBodies[0];
  const rows = Array.from(body.rows);
  const headers = Array.from(table.querySelectorAll('th[data-column]'));
  const search = document.querySelector('#search');
  const category = document.querySelector('#category');
  const sort = document.querySelector('#sort');
  const direction = document.querySelector('#direction');
  const filters = Array.from(document.querySelectorAll('[data-filter]'));
  const normalize = value => value.trim().toLocaleLowerCase();
  const cell = (row, index) => row.querySelectorAll('td[data-value]')[index].textContent;
  const values = new Map(rows.map(row => [row, headers.map((_, i) => cell(row, i))]));
  const categoryColumn = headers.findIndex(header => header.dataset.field === 'categories');
  if (category) {
    const names = new Map();
    rows.forEach(row => values.get(row)[categoryColumn].split(',').forEach(part => {
      const name = part.trim();
      if (name && !names.has(normalize(name))) names.set(normalize(name), name);
    }));
    Array.from(names).sort((a, b) => a[1].localeCompare(b[1])).forEach(([key, name]) => {
      category.add(new Option(name, key));
    });
  }
  let invalidRange = false;
  function apply() {
    invalidRange = false;
    const ranges = headers.map((header, i) => {
      if (header.dataset.kind !== 'number') return null;
      const min = document.querySelector(`[data-filter="${i}"][data-bound="min"]`);
      const max = document.querySelector(`[data-filter="${i}"][data-bound="max"]`);
      const lo = min.value === '' ? -Infinity : Number(min.value);
      const hi = max.value === '' ? Infinity : Number(max.value);
      const invalid = min.validity.badInput || max.validity.badInput || lo > hi;
      min.setAttribute('aria-invalid', String(invalid));
      max.setAttribute('aria-invalid', String(invalid));
      invalidRange = invalidRange || invalid;
      return {lo, hi, active: min.value !== '' || max.value !== ''};
    });
    const query = normalize(search.value);
    let count = 0;
    rows.forEach(row => {
      const data = values.get(row);
      let visible = !invalidRange && (!query || data.some(value => normalize(value).includes(query)));
      if (visible && category && category.value) {
        visible = data[categoryColumn].split(',').some(value => normalize(value) === category.value);
      }
      if (visible) visible = headers.every((header, i) => {
        const range = ranges[i];
        if (range) {
          if (!range.active) return true;
          const value = data[i].trim() === '' ? NaN : Number(data[i]);
          return Number.isFinite(value) && value >= range.lo && value <= range.hi;
        }
        const input = document.querySelector(`[data-filter="${i}"]`);
        return normalize(data[i]).includes(normalize(input.value));
      });
      row.hidden = !visible;
      if (visible) count++;
    });
    document.querySelector('#status').textContent = invalidRange
      ? 'Minimum must not exceed maximum. Correct the numeric filters.'
      : `${count} of ${rows.length} places / records shown`;
    document.querySelector('#empty').hidden = count !== 0;
    const sorted = [...rows];
    const index = Number(sort.value);
    headers.forEach((header, i) => header.setAttribute('aria-sort', sort.value !== '' && i === index
      ? (direction.value === 'asc' ? 'ascending' : 'descending') : 'none'));
    if (sort.value !== '') {
      const numeric = headers[index].dataset.kind === 'number';
      const multiplier = direction.value === 'asc' ? 1 : -1;
      sorted.sort((a, b) => {
        const left = values.get(a)[index].trim(), right = values.get(b)[index].trim();
        const leftMissing = left === '' || (numeric && !Number.isFinite(Number(left)));
        const rightMissing = right === '' || (numeric && !Number.isFinite(Number(right)));
        if (leftMissing || rightMissing) return Number(leftMissing) - Number(rightMissing);
        return multiplier * (numeric ? Number(left) - Number(right)
          : left.localeCompare(right, undefined, {numeric: true, sensitivity: 'base'}));
      });
    }
    sorted.forEach(row => body.appendChild(row));
  }
  headers.forEach((header, i) => header.querySelector('button').addEventListener('click', () => {
    direction.value = sort.value === String(i) && direction.value === 'asc' ? 'desc' : 'asc';
    sort.value = String(i);
    apply();
  }));
  [search, ...filters].forEach(input => input.addEventListener('input', apply));
  [sort, direction, category].filter(Boolean).forEach(input => input.addEventListener('change', apply));
  document.querySelector('#reset').addEventListener('click', () => {
    search.value = '';
    filters.forEach(input => { input.value = ''; });
    if (category) category.value = '';
    sort.value = '';
    direction.value = 'asc';
    apply();
  });
  document.querySelector('#controls').hidden = false;
  apply();
})();
'''


def write_html(path: Path, rows: list[dict], fields: tuple[str, ...], links=None):
    """Only escaped text enters markup; JavaScript reads values from table cells."""
    esc = html.escape
    labels = [field.replace('_', ' ').capitalize() for field in fields]
    with path.open('w', encoding='utf-8') as stream:
        stream.write('<!doctype html><html lang="en"><head><meta charset="utf-8">'
                     '<meta name="viewport" content="width=device-width, initial-scale=1">'
                     '<title>Extracted data</title><style>' + STYLE + '</style></head><body><h1>Extracted data</h1>')
        if links is not None:
            stream.write('<p class="instructions">Tap Open Google Maps to view a place, or Navigate for directions. Check the destination before travelling.</p>')
        stream.write('<noscript>Enable JavaScript in your browser to filter and sort. All exported records and Maps links remain available below.</noscript><section id="controls" hidden aria-label="Table controls"><div class="toolbar">'
                     '<label>Search all columns<input id="search" type="search" placeholder="Name, address, phone…"></label>')
        if 'categories' in fields:
            stream.write('<label id="category-filter">Category<select id="category"><option value="">All categories</option></select></label>')
        stream.write('<label>Sort by<select id="sort"><option value="">Export order</option>')
        for index, label in enumerate(labels):
            stream.write(f'<option value="{index}">{esc(label)}</option>')
        stream.write('</select></label><label>Order<select id="direction"><option value="asc">Ascending</option><option value="desc">Descending</option></select></label><button id="reset" type="button">Reset filters and sort</button></div><details><summary>Column filters</summary><div class="filters">')
        for index, (field, label) in enumerate(zip(fields, labels)):
            if field in NUMERIC_FIELDS:
                stream.write('<div><span>' + esc(label) + '</span><div class="range">')
                for bound in ('min', 'max'):
                    stream.write(f'<label>{bound.capitalize()}<input type="number" step="any" data-filter="{index}" data-bound="{bound}" aria-label="{esc(label)} {bound}"></label>')
                stream.write('</div></div>')
            else:
                stream.write(f'<label>{esc(label)}<input type="search" data-filter="{index}" placeholder="Contains…"></label>')
        stream.write('</div></details><p id="status" role="status" aria-live="polite"></p><p id="empty" hidden>No matching records. Change your filters or choose Reset.</p></section><div class="table-scroll"><table><thead><tr>')
        if links is not None:
            stream.write('<th scope="col">Location</th>')
        for index, (field, label) in enumerate(zip(fields, labels)):
            kind = 'number' if field in NUMERIC_FIELDS else 'text'
            stream.write(f'<th scope="col" data-column="{index}" data-field="{esc(field)}" data-kind="{kind}" aria-sort="none"><button type="button" title="Sort by {esc(label)}">{esc(label)}</button></th>')
        stream.write('</tr></thead><tbody>')
        for index, row in enumerate(rows):
            stream.write('<tr>')
            if links is not None:
                stream.write('<td>' + (''.join('<a class="map-action" href="' + esc(url, quote=True) + '">' + esc(label) + '</a>' for url, label in links[index]) or 'Location unavailable') + '</td>')
            for field in fields:
                value = row.get(field)
                stream.write('<td data-value>' + esc(str(value) if value is not None else '') + '</td>')
            stream.write('</tr>')
        stream.write('</tbody></table></div><script>' + SCRIPT + '</script></body></html>')
