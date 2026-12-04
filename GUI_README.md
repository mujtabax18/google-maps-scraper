# Maps Explorer desktop GUI

The desktop app is an optional frontend. All original scraper modules, CLI commands,
configuration, and data files are preserved.

## Launch

On Linux, open a terminal in the project folder and run:

```bash
bash launch-gui.sh
```

Use that same command for the first launch and every later launch. The launcher
creates `.venv`, installs `requirements-gui.txt` once, and starts the app. It reuses
that environment without activation. Changed requirements or missing dependencies
trigger installation again. First setup requires internet access, Python 3.11+,
and your distribution's Python `venv` support. If installation fails, fix the
reported cause and rerun the same command. It also works when invoked by its full
path from another directory. No system Python packages are modified.

For a demo without scraping:

```bash
bash launch-gui.sh --demo
```

Choose **View fictional data** to browse eight invented businesses and one invented
review. The demo uses a temporary database, disables extraction/AI tools and database
switching, and removes its database on normal close. **Open fictional demo** on the
regular Start page opens this demo in a separate window. It never loads the regular
`state.sqlite3`. Demo links still use the OS browser only when explicitly opened.

For manual setup on other platforms (or an existing environment):

```bash
python -m pip install -r requirements-gui.txt
python gui.py
# Optional fictional demo:
python gui.py --demo
```

See the [quick start](README.md#quick-start-for-everyday-users) for virtual environment
activation. Python 3.11+ and a desktop session are required. PySide6 Essentials
supplies the widgets. No Google Maps API key, paid API, or browser driver is needed.
The original CLI still works with just `requirements.txt`; the launcher is optional.
Linux clean setup and repeat demo startup were checked with Qt offscreen and Python
3.14. Windows/macOS setup and physical desktop interaction remain unverified.

## Appearance

Use the **Appearance** menu at the top right to choose **Light**, **Dark**, or
**System**. The app remembers your choice between launches. System follows your
operating system's color preference, including changes while the app is open.
The theme covers the desktop controls, tables, details, menus, and Qt dialogs.

## Extract and explore

Before starting, read [Legal and responsible use](LEGAL.md). Check that the
source permits your intended collection and reuse, including any export or sharing.

1. The app opens on **Start**. Enter a **category and location**. The primary
   action is **Start extraction**. Open **Advanced** for a **free search** instead.
2. **Advanced** contains full details and email extraction (both enabled by default).
   Enable reviews for review text and owner replies when Google provides them.
3. Under **Advanced**, enable **Wider coverage** with a category and location.
   Grid cell size and optional radius control the searched area. Free search
   cannot be combined with grid coverage.
4. Click **Start extraction**. Use **Refresh selected** to reload one business and
   its reviews, or **Refresh all** to reload all saved businesses, reviews, and
   categories. There is no automatic refresh, including when extraction finishes.
   Check **Activity** for progress, errors, rate limits, or a halted run.
5. Use **Stop and save progress**, then wait for requests to finish. The same
   search resumes unfinished jobs on the next run. Enable **Revisit completed
   searches** to run jobs the scraper already completed.

**Advanced** also contains pages per search (10 by default; 0 means unlimited),
workers (2), grid cell size (2 km), grid radius (0 uses the city boundary), language
(`en`), country (`us`), proxy file (blank uses a direct connection), and revisit
completed searches. These controls use the same scraper arguments as before.
Collapsing Advanced retains its current values, including a free search override.
**Settings** still holds optional AI/API/MCP configuration.

Open **Explore** to browse saved results. The app initially
reads the existing `state.sqlite3`. **Open database** lets you
choose another scraper database. Browsing uses a read-only connection; only the
original scraper writes data during extraction. Automatic scraper CSV outputs
are written beside the selected database as `businesses.csv` and `reviews.csv`.

The **Categories** dropdown lists every individual business category in the database,
alphabetically, with the number of businesses in each. Select one to filter the
businesses and their reviews, or choose **All categories** to show every category.
Businesses with multiple categories appear under each matching category. The list
updates when you refresh and keeps your selection while that category exists.
Category filters also apply to filtered exports and combine with the other filters.

Search matches saved business fields without special syntax. Business search,
category, rating and advanced filters also restrict associated reviews. Click
column headings to sort numerically/alphabetically. The table fills most of Explore;
only commonly useful columns are visible initially. More columns and all export
formats are available under **Advanced filters**.

Click a business or review row to open its details in a separate dialog. Enter on
a focused row also opens details. Ctrl/Shift-click selects several rows without
opening dialogs, for copying/exporting. Business dialogs provide **Open Google
Maps** and **Refresh saved details**; review dialogs refresh that review's business
and associated reviews from SQLite. No row click launches an external browser.

Details preserve unchanged content, scroll position and selected text during
manual refresh. Clear an active copy selection and refresh again to display
changed text. Refresh never re-scrapes Google. Website and Maps links use the OS
browser (GIO/xdg-open on Linux), with no embedded browser or hardcoded browser.
Opening the app or changing database loads saved data once; later reloads are manual.

## Choose an area on the map

On **Start**, enter a business category and click **Choose area on map** beside
Location. A large map dialog opens with OpenStreetMap already loading. No map key,
coordinate fields or provider choices are needed.

1. Search for a city, neighborhood or place and press Enter or **Search**. The
   first matching location is shown automatically; choose another result if needed.
2. Click the map to drop a pin, or drag the pin to adjust it. Drag elsewhere on
   the map to pan. Scroll to zoom around your pointer, double-click to zoom in,
   or use the +/− controls. Keyboard arrows pan; +/− zoom; Home returns to the
   selected pin; Enter/Space on the focused map selects the viewport center.
3. Increase or decrease **Radius** (0.1–5 km). The circle updates immediately.
4. Click **Use this area** to return to Start with a readable location name and
   radius summary. **Cancel** leaves Start's existing selection unchanged.
5. Click **Start extraction**. It uses the existing scraper. Choosing/searching
   on the map never starts extraction or makes a paid Places request.

The small **ⓘ** icon at the lower left has attribution, privacy and policy details
in its hover tooltip and links in its menu. A compact **© OpenStreetMap contributors**
credit stays visible beside it, as required by the tile provider. External links
open in the OS browser; the dialog uses native Qt, not an embedded browser.

Opening the dialog requests only visible map tiles, at most four concurrently;
these are cached for at least seven days in the OS cache directory. It does not
prefetch tiles or download cities for offline use. Explicit place searches use
Photon / komoot with OpenStreetMap data, return at most five results and use a
small session cache and one-second UI cooldown. There is no search-as-you-type or
background geocoding. Public services can be unavailable or rate limited. The
fictional demo keeps the dialog offline and disables online location searches.

Map selection sets the chosen center and radius for the GUI-only grid adapter.
The original scraper's viewports cover a square around the circle and may return
listings outside it; the radius is not a guarantee of Google coverage or strict
search boundaries. Centers near the poles/date line are rejected. The source
scraper and CLI are unchanged. **Start → Advanced → Use selected map area** shows
when this mode is active. Typing a new Location clears map mode; AI search plans
also clear it and use their own locations. No latitude/longitude is shown to users.

![Map selection dialog with fictional offline preview](docs/screenshots/light-map-dialog.png)
![Map selection dialog in Dark theme](docs/screenshots/dark-map-dialog.png)

## Area research: results, statistics and comparisons

Choose an area from Start, then open **Area research**. The default data source is
your already-loaded scraper database. Provider controls and keys are in Settings.

- **Businesses** lists the records inside the selected circle, ordered by distance.
  Select a row and use **Open selected listing** to open it in the OS browser.
  **Refresh all saved data** reads the complete database. **Refresh selected saved
  business** reads only that business and its reviews. Neither re-scrapes Google.
- The summary shows matching record count, records per km², mean business rating
  and rated sample size, total recorded reviews and missing-value counts. Missing
  or invalid coordinates and records outside the circle are excluded and counted.
  Stable IDs are deduplicated. Category matching is exact and case-insensitive;
  comma-separated categories each count a business once.
- **Statistics / compare areas** shows category counts/shares. Shares can sum to
  more than 100% because businesses can have several categories. Name an area and
  use **Keep comparison**, then choose another area from Start. The latest ten
  observations retain the area label, radius, source, category and provider-fetch
  time or saved-snapshot label. **Clear comparisons** clears these in-memory rows.
  Closing the window discards comparisons.

Counts describe observed records, not an exhaustive business census. They do not
measure demand, profitability, footfall or saturation, or tell you which business
to open. Compare equivalent sources/categories, radii and collection dates.
Changing the circle invalidates old provider results until explicitly loaded again.
Saved records can be filtered without any network calls or database reload. There
is no periodic or extraction-completion refresh.

### Optional providers in Settings

Open **Settings → Maps and optional data providers**. **Area research data** selects:

| Source | How it works |
| --- | --- |
| **Saved scraper data** | Default; uses the manually loaded database snapshot. No key or provider request. |
| **OpenStreetMap (free)** | **Load comparison data for selected area** makes one Overpass query for named shops, offices, crafts, selected commercial amenities and lodging. No key needed. |
| **Google Places API (paid)** | Enter a session-only key, optionally a supported place type such as `dentist`, then explicitly load the paid comparison data. |

Changing a provider or entering a key makes no request. Start's extraction button
always runs the existing scraper. The optional provider-loading button appears
only in Settings. **Save data-source preference** saves the selected source;
keys and provider responses are never written to preferences, history, SQLite or
exports. Google keys are masked and cleared when the window closes. Paid setup
requires Places API (New) and billing in Google Cloud; the setup-guide link opens
Google's documentation in the default browser.

Google Nearby Search (New) returns at most **20 results**, with no pagination here;
it is a limited sample, not the total number of businesses. Requested fields are
name, ID, primary type, coordinates, rating, review count and attribution. Charges
depend on your Google account and field selection. One click makes one request,
with a 35-second socket timeout and no automatic retry. Errors omit raw bodies
and keys. The app waits for provider/location workers before final shutdown.

Google records remain in tables and are never drawn on the OSM map. Previously
loaded OSM observations can be shown as business pins when reopening the dialog;
clicking one selects its business in Area research. Demo pins are fictional. OSM
ways/relations use representative centers, not building footprints, and distinct
OSM feature IDs can represent one real business. Coverage varies by source.

The map provider sees your IP and viewed tile coordinates; Photon receives the
search text, Overpass the requested circle, and Google the selected circle and
optional place type only when explicitly loading paid data. Review the
[OSM tile policy](https://operations.osmfoundation.org/policies/tiles/),
[Photon guidance](https://github.com/komoot/photon#demo-server),
[Overpass guidance](https://dev.overpass-api.de/overpass-doc/en/preface/commons.html),
[Google Places policy](https://developers.google.com/maps/documentation/places/web-service/policies),
and [Nearby Search limits](https://developers.google.com/maps/documentation/places/web-service/nearby-search).
OSM's ODbL does not grant permission to reuse Google's content; see [LEGAL.md](LEGAL.md).
Live services and paid API calls have not been validated by the offline tests.

![Area statistics with fictional data](docs/screenshots/dark-statistics.png)

## Explore: simple browsing and advanced options

Explore combines the former Extracted data workspace and basic browser into one
page with one snapshot and filter state. There is no separate Extracted data tab.
The inline details panel is replaced by dialogs, leaving most of the screen for
the table. **Businesses**, **Associated reviews** and **Activity** remain available.

Start with Search, the counted category dropdown and **Rating ≥**. Choose
**All categories** to clear category restrictions. All individual comma-separated
categories are discovered; matching is exact and case-insensitive. Counts include
each business only once per category. **Reset** clears basic and advanced filters.

Open **Advanced filters** only when needed. It reveals a scrollable sidebar:

- Check multiple categories and choose **Match any** or **Match all**. The basic
  dropdown mirrors a single checked category, or shows how many are selected.
  Choosing a basic category replaces the advanced category selection; choosing
  All categories clears it.
- Enter location terms separated by semicolons; matches any substring in the
  saved address or neighborhood. Check neighborhoods for exact matches.
- Set maximum business rating, minimum review count, required email/phone/website
  and operational status. The basic minimum rating combines with these filters.
- Choose an extraction batch and inclusive UTC discovery dates. Dates refer to
  business discovery, including when filtering associated reviews. A date without
  a time means midnight UTC. Missing dates are excluded when date limits are set.
- Groups combine with AND; all checked contact requirements must match. Missing
  ratings/review counts are treated as zero. Search refers to business fields;
  associated reviews belong to businesses matching every active business filter.
- Invalid dates or reversed rating/date ranges hide results and disable exports
  until corrected. A visible summary identifies active advanced filters even
  after the sidebar is collapsed. Collapsing preserves every filter value.

### Export and columns

Use **Export… → Export matching rows** or **Export selected rows**. CSV is the
default; **Advanced filters → Export format** offers CSV, TSV, JSON and HTML.
**Copy selected** copies a tab-separated table with headers. Exports and copies
follow the active table, current filters, sorting and selected export columns.
Ctrl/Shift selects several rows without opening detail dialogs.

The default business table shows name, categories, address, phone, email, rating
and review count. Reviews show business, reviewer, rating, text and date. Expand
**Choose visible / exported columns** to change the fields for each table, or use
**Use all fields for this table** for a complete export. Full saved fields remain
available in each row's details dialog regardless of visible columns. Activity
is diagnostic text and has no table export action.

CSV/TSV use UTF-8 with a BOM and neutralize spreadsheet formulas. JSON preserves
native types; HTML is an escaped standalone table. Exports protect source/history
databases and active scraper output paths, including resolved symlink destinations.
No local exports should be published in the source repository. Field availability
still depends on Google/business websites; coverage is not exhaustive.

![Explore with basic controls, fictional records](docs/screenshots/light-theme.png)
![Optional advanced filters, fictional records](docs/screenshots/dark-explore-advanced.png)
![Business details dialog, fictional record](docs/screenshots/light-details.png)

## Troubleshooting

- Linux launcher fails creating `.venv`: install your distribution’s `python3-venv`
  support and confirm `python3 --version` is at least 3.11, then rerun the launcher.
- First dependency download fails: check internet access and rerun the launcher.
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
scrape Google or require live network access. Demo launch checks use only temporary fictional data.

## Extraction overview and batch history

**Start** holds extraction controls; **Explore** keeps the tables, filters and details. **Extraction / batches**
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
**Start → Advanced** extraction settings. Stop cancels the remaining queue and cooperatively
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
under your control in **Start → Advanced**. Revisit completed searches still governs whether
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
