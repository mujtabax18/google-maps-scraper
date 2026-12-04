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

Before starting, read [Legal and responsible use](LEGAL.md). Check that the
source permits your intended collection and reuse, including any export or sharing.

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

## Extracted data workspace

Open **Extracted data** for a separate browsing and export page. Explore, extraction,
batches and planning remain available. Both browsing pages use the same saved
snapshot; their filters and column choices are independent. **Refresh all** reads
all saved businesses and reviews. **Refresh selected** reads only the business
selected on this page and its reviews. Extraction completion does not reload data.

- Check multiple **Categories**. Choose **Match any** (OR) or **Match all** (AND).
  Names match exactly, ignoring case; counts include each business once per category.
  **All categories** clears category restrictions.
- Enter multiple **Locations**, separated by semicolons, for example
  `Example City; Another City`. Any term can match within the saved address or
  neighborhood, ignoring case. These are text matches, not geographic boundaries:
  the source database has no dedicated city/country columns.
- Check multiple **Neighborhoods** to match any selected neighborhood exactly.
- Combine search, minimum/maximum business rating, minimum review count, required
  email/phone/website, status, extraction batch, and UTC discovery bounds. Different
  filter groups combine with AND. Multiple checked contact requirements all apply.
  Missing ratings/review counts are treated as zero. Date bounds are inclusive;
  a date without a time means midnight UTC, including the Until field.
- **Associated reviews** shows reviews belonging to businesses matching every
  business filter. Rating, dates and search on this page refer to businesses.
- Click column headers to sort. Ctrl/Shift selects multiple rows. Business details
  preserve unchanged text, scrolling and active text selections during refresh.
- **Choose visible / exported columns** controls table visibility and exports,
  separately for businesses and reviews. **Export filtered** exports all matching
  rows; **Export selected** exports the highlighted rows, in displayed order.
- Choose **CSV**, **TSV**, **JSON**, or **HTML**. CSV/TSV work with spreadsheets,
  JSON retains native values, and HTML produces an escaped, standalone table.
  CSV/TSV neutralize potential spreadsheet formulas. All formats use UTF-8.
- **Reset filters** restores all businesses. Invalid dates or reversed ranges
  hide results and disable exporting until corrected.

![Extracted data in Light theme, fictional records](docs/screenshots/light-data.png)
![Extracted data in Dark theme, fictional records](docs/screenshots/dark-data.png)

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

Already have a JSON search reply from GPT? Open **AI planner**, paste it in the
large box and click **Start searches**. That single click validates the reply,
saves it to private local history and starts the search queue. No original prompt
or separate validation step is required. **Preview searches (optional)** remains
available if you want to check the searches and rationale first.

The app accepts JSON code fences (including a single fenced reply with surrounding
explanation), extra backslashes at the ends of lines outside JSON strings, and
copied whitespace entities outside strings. Escaped quotes/backslashes inside
values are preserved. Arbitrary broken JSON is still rejected with a line/column
hint; no searches start when validation fails.

For browser planning without an API key:

1. Expand **Prompt tools and saved plans** and describe what you want.
2. Choose **Copy browser prompt**, then **Open AI in browser**. Paste the prompt
   yourself and copy the AI's JSON reply.
3. Paste the reply into the main box and click **Start searches**.

Searches run sequentially as separate batches, linked to the saved plan, using
Explore's extraction settings. Stop cancels the remaining queue and cooperatively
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
Expand **Prompt tools and saved plans** to reload a saved response or assess it;
click **Start searches** to validate and run the loaded reply automatically. Do not put secrets in your prompt or pasted replies: that text is saved
locally. Batch records link to plans, while scraped details stay in the original
scraper database. There is no automatic AI judgment of business quality; assessments
are yours to make after inspecting results.

## Local MCP connection

MCP is an optional way for a compatible desktop AI host to prepare a plan in the
app's inbox. It provides no scraping tool, database-reading tool or API key access.
Your host's AI generates JSON; the server only gives the contract, validates and
saves it. Install separately from the GUI:

```bash
python -m pip install -r requirements-mcp.txt
```

**Settings** displays a local configuration using your current Python executable
and project directory. Copy it to your MCP host, adjusting its configuration
format if required. Start/restart the connection in that host. Generic example:

```json
{
  "mcpServers": {
    "maps-planner": {
      "command": "/path/to/project/.venv/bin/python",
      "args": ["-m", "desktop_gui.mcp_server"],
      "cwd": "/path/to/project"
    }
  }
}
```

On Windows, use the virtual environment's `Scripts/python.exe` path. The server
needs the repository as its working directory (or on PYTHONPATH). A host that
ignores `cwd` can set `PYTHONPATH` to the project directory in its environment.
The server uses the official Python MCP SDK's v1 maintenance API, pinned below v2.

Ask the host AI: “Use plan_contract to prepare searches for dentists and bookshops
in Example City, check_search_plan to validate the JSON, then save_search_plan
with my original intention.” Each tool name is exposed exactly as shown. The save
tool returns an inbox identifier; it does not begin extraction. In **AI planner**,
expand **Prompt tools and saved plans**, choose **Load MCP inbox**, select the
imported response and **Load saved response**, then click **Start searches**.
Repeated inbox loads do not duplicate identical intention/response pairs.

The inbox is `maps-explorer/planner-inbox.sqlite3` under `$XDG_DATA_HOME` (or
`~/.local/share`) on Linux, `~/Library/Application Support` on macOS, and
`%LOCALAPPDATA%` on Windows. To use another location, set `MAPS_EXPLORER_INBOX`
to the same SQLite filename in both the GUI and host environments. Inbox and
sidecar files contain private planning text; they are not public export artifacts.
Plans are imported only when you press the inbox button, with no polling.

This stdio connection works with local MCP hosts. OpenAI's hosted remote MCP tool
requires a reachable server and is a separate integration; no public HTTP server
is deployed here. Use the app's direct API planner for OpenAI requests.

To verify the optional bridge locally after installing its dependencies:

```bash
QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v
```

The MCP test starts the real stdio server, initializes a client session, checks
its tool inventory, rejects an invalid plan and saves a fictional plan to a
shared temporary inbox. It does not connect a particular third-party AI host.
