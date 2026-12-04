# Maps Explorer desktop GUI

The desktop app is an optional frontend. All original scraper modules, CLI commands,
configuration, and data files are preserved.

## Launch

From the project directory:

```bash
python -m pip install -r requirements-gui.txt
python gui.py
```

After activating a virtual environment, use `python gui.py` on any platform.
For step-by-step Windows and Linux/macOS setup, see the [quick start](README.md#quick-start-for-everyday-users).

Python 3.11+ and a desktop session are required. PySide6 Essentials supplies the widgets. No Google Maps API key, paid API, or browser driver is needed.
The original CLI still works with just `requirements.txt`.

## Appearance

Use the **Appearance** menu at the top right to choose **Light**, **Dark**, or
**System**. The app remembers your choice between launches. System follows your
operating system's color preference, including changes while the app is open.
The theme covers the desktop controls, tables, details, menus, and Qt dialogs.

## Extract and explore

1. Enter a **category and location**, or enter a **free search** instead.
2. Keep full details and email extraction enabled to collect the rich fields.
   Enable reviews for review text and owner replies when Google provides them.
3. For broader coverage, enable **Wider coverage** with a category and location.
   Grid cell size and optional radius control the searched area. Free search
   cannot be combined with grid coverage.
4. Click **Start extraction**. Use **Refresh selected** to reload one business and
   its reviews, or **Refresh all** to reload all saved businesses, reviews, and
   categories. There is no automatic refresh, including when extraction finishes.
   Check **Activity** for progress, errors, rate limits, or a halted run.
5. Use **Stop and save progress**, then wait for requests to finish. The same
   search resumes unfinished jobs on the next run. Enable **Revisit completed
   searches** to run jobs the scraper already completed.

The app initially reads the existing `state.sqlite3`. **Open database** lets you
choose another scraper database. Browsing uses a read-only connection; only the
original scraper writes data during extraction. Automatic scraper CSV outputs
are written beside the selected database as `businesses.csv` and `reviews.csv`.

The **Categories** dropdown lists every individual business category in the database,
alphabetically, with the number of businesses in each. Select one to filter the
businesses and their reviews, or choose **All categories** to show every category.
Businesses with multiple categories appear under each matching category. The list
updates when you refresh and keeps your selection while that category exists.
Category filters also apply to filtered exports and combine with the other filters.

Search matches every displayed field without requiring a special syntax. Business
filters include minimum rating, contact availability, and operational status.
The Reviews tab shares text search and minimum rating; business contact/status
filters apply only to Businesses. Click a column heading to sort ascending or
descending; ratings, review counts, and coordinates sort numerically. Drag column
edges to resize. Scroll horizontally to see all fields.

Select a business to see its complete details across the full width below the table.
Manual refresh preserves your scroll position. While detail text is selected for
copying, updates to that detail text are deferred; clear the selection and click
refresh again to display them. Refresh reads saved data, without re-scraping Google.
Opening the app or choosing a database loads its data once.
Double-click it, or click **Open externally**, to open that exact Google Maps listing
in your OS default browser. On Linux, the app uses `gio open` to honor the current
HTTP/HTTPS MIME associations (with `xdg-open` as a fallback when GIO is unavailable).
Website and Maps links in the details use the same launcher. No browser is hardcoded.

## Export

- **Export filtered** exports every matching row, in the current sort order.
- **Export selected** exports only highlighted rows; Ctrl/Shift allow multiple selection.
- Choose CSV for Excel/Sheets or JSON for native numeric types and exact raw values.
- The Businesses and Reviews tabs export separately with all of their fields.
- **Copy selected** puts tab-separated values on the clipboard.

Business exports include all stored business fields, including description,
neighborhood, IDs, review URL, owner-claimed marker, discovery query and timestamp,
plus the exact Maps link. Review exports include all stored review fields plus the associated business name.
CSV uses UTF-8 with a BOM and prefixes potential spreadsheet formulas with an
apostrophe. International phone numbers therefore retain their leading `+` as
spreadsheet text. JSON preserves the original values.

Google does not provide every field on every business. Email extraction depends
on a reachable business website, and review text may be restricted. Grid coverage
and unlimited pages increase discovery, but cannot guarantee every listing or review.

## Troubleshooting

- Missing PySide6: install `requirements-gui.txt` using the same Python used to launch.
- Linux Qt platform errors: check that a desktop session and your distribution's
  Qt/XCB and graphics system libraries are installed. On minimal Debian/Ubuntu
  installations, the Qt runtime may need `libegl1`, `libopengl0`, `libxkbcommon0`,
  and `libdbus-1-3`. In particular, a missing `libEGL.so.1` requires `libegl1`.
  Offscreen testing still requires these shared libraries.
- A completed search returns no new results: enable **Revisit completed searches**.
- Extraction halts or returns an error: inspect **Activity**. Stored data remains browsable.

## Offline verification

```bash
QT_QPA_PLATFORM=offscreen .venv/bin/python -m unittest discover -s tests -v
```

The checks use temporary databases and exercise sorting, filters, exports,
read-only loading, original CLI invocation, and the stop protocol. They do not
scrape Google or require live network access. A headless Qt window was also
checked against the existing database.

## Extraction overview and batch history

**Explore** keeps the original search, tables and details. **Extraction / batches**
shows job completion and listing notifications as the child process saves pages.
The progress bar measures completed search jobs, not a percentage of all possible
Google listings. Details/email/review enrichment can continue after discovery.
Before the engine has planned its jobs, the bar is indeterminate.

Each GUI extraction creates a dated batch with its query, status and unique new /
already-saved listing counts. Select a batch and choose **Show selected batch in
Explore**, then manually **Refresh all** if needed. Category filters and filtered
exports respect that batch; associated reviews follow its businesses. Results
retain the scraper's first discovery timestamp, even when encountered again.

Batch search and UTC start-date/time filters are on the history page. Explore has
separate **Added from / until** UTC filters for first-discovery timestamps (review
rows use their own stored added timestamp). Enter ISO dates/times; bounds are
inclusive, a date alone means midnight, and blank means unrestricted. Unknown
record dates are excluded when a date bound is set. Choose **Show all batches in
Explore** to clear the batch restriction. Rate a batch Good / Needs work and save
notes to assess your results later.

History is private local state in `<database>.explorer.sqlite3` beside each scraper
database. It records GUI runs from this version onward; it cannot reconstruct
previous runs or CLI-only run membership. It stores listing identities and names,
not a second full copy of scraped details. Back it up with your database; do not
commit it. The original scraper database is still read-only when browsing.

## Optional AI planner and browser workflow

AI converts your intentions into JSON searches. It does not scrape Maps, invent
business records, choose executable commands or replace the scraper. The app works
without AI, an OpenAI account, or the optional MCP dependencies.

For browser planning without an API key:

1. On **AI planner**, describe the businesses and locations you want.
2. Choose **Copy browser prompt**. Open your preferred AI website with **Open AI
   in browser**, then paste the prompt yourself. Settings defaults to ChatGPT.
3. Ask the browser AI for the JSON response, then paste it back into the app.
   Use **Validate and save response**. Replies wrapped in a JSON code fence work.
4. Read the preview and rationale. Check your extraction settings on Explore.
5. Choose **Run reviewed plan**. Searches run sequentially as separate batches,
   linked to the saved plan. Stop cancels the remaining queue and cooperatively
   stops the current search. Failures/halts also cancel the remaining queue.

You can use a browser service's available free tier; its account rules and usage
limits still apply. Copying a prompt does not send it anywhere automatically.
The app accepts search-plan JSON, rather than browser-generated business lists.
A manually written plan works too:

```json
{
  "searches": [
    {"category": "Dentists", "location": "Example City", "query": ""},
    {"category": "", "location": "", "query": "bookshops in Example City"}
  ],
  "rationale": "Two focused Maps searches; review the results for relevance."
}
```

Use either category + location or a free query per search, with 1–20 distinct
searches. Plans reject unknown fields, missing values, command flags and oversized
text. Free-query plans require Wider coverage to be off. Extraction options remain
under your control in Explore. Revisit completed searches still governs whether
upstream search jobs are skipped. A completed batch can therefore find zero listings.

For **OpenAI API** planning, enter your structured-output-capable model and a
session-only API key in **Settings**, or set `OPENAI_API_KEY` outside the app.
Choose **Generate with OpenAI API (paid)** to send the entered planning request and
JSON schema to OpenAI's Responses API. No saved business data is included and the
request sets `store: false`. Your provider's data policies still apply. The key
is never written to settings or history. Network calls run in a background thread
with a 45-second timeout and no automatic retry. The UI remains available; closing
or changing databases waits for the planning request to finish.

Browser/manual replies (including invalid replies), API planning replies and API
error summaries are kept in the private sidecar, alongside the original intention,
validated plan, UTC timestamp, source and your Good / Needs work rating and notes.
Use the plan-history controls to reload a response; validate it again before
running. Do not put secrets in your prompt or pasted replies: that text is saved
locally. Batch records link to plans, while scraped details stay in the original
scraper database. There is no automatic AI judgment of business quality; assessments
are yours to make after inspecting results.
