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
reads the existing `state.sqlite3`. **Settings → Database → Open database…** lets you
choose another scraper database. Browsing uses a read-only connection; only the
original scraper writes data during extraction. Automatic scraper CSV outputs
are written beside the selected database as `businesses.csv` and `reviews.csv`.

The **Categories** dropdown lists individual categories and business counts, with
search and a large scrollable list. Select several entries; selected values appear
as removable **×** tags. **Select all**, **Select none** and **Invert** act on the
entire list, including entries hidden by search. Select none intentionally returns
no matches. **All categories** clears the restriction, including for records with
no category. Removing the final tag also clears the restriction. Counts include a
business once per comma-separated category, with exact case-insensitive matching.
Selections remain checked across refresh while their values still exist. These
filters also apply to associated reviews and filtered exports.

Search matches saved business fields without special syntax. Business search,
category, rating and advanced filters also restrict associated reviews. Click
column headings to sort numerically/alphabetically. The table fills most of Explore;
only commonly useful columns are visible initially. More columns are available under **Advanced filters**; export format is beside
**Export…**.

Double-click a business row to open its details in a separate dialog; a single
click only selects it. Review rows open with a click. Enter on a focused row also
opens details. Ctrl/Shift-click selects several rows without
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

## Area filtering and statistics in Explore

Area research has been merged into **Explore**; there is no separate area page.
Choose **Explore → Choose area on map**, select a center/radius, and confirm. This
stays in Explore, enables **Within selected area**, and filters the loaded saved
businesses, their associated reviews, copies and exports. Other filters combine
with the circle. No database reload or extraction occurs. Cancel preserves the
previous selection. Uncheck **Within selected area** to browse beyond the circle;
**Reset** also disables this restriction. Start's map choice also sets this filter,
while choosing an Explore circle leaves Start's extraction inputs unchanged.

- Saved business rows use the existing Explore table and double-click details dialogs. Missing
  or invalid coordinates and records beyond the circle are excluded when enabled.
  **Refresh selected** reads only the selected business and its reviews; **Refresh
  all** reads the complete saved dataset. Both actions are icon-only buttons at
  the top of Explore, with descriptive hover tooltips and accessible names.
  Neither re-scrapes Google.
- **Statistics** shows one compact line: business count, average rating, recorded
  review total and density when a map filter is enabled. The category table fills
  the remaining space. Hover over the summary for rated sample size, missing values
  and map exclusions; hover over the category table for the multi-category note.
  Statistics always follow the filtered business table, including ungeocoded and
  outside-circle records when the map restriction is disabled. There are no
  comparison controls or saved comparison rows.
- Optional providers remain under Settings. Their observations appear in
  **Explore → Statistics → Optional provider listings**, separate
  from saved business/review tables and exports. Changing the provider never
  substitutes its results into your saved dataset.

Counts describe observed records, not an exhaustive business census. They do not
measure demand, profitability, footfall or saturation, or tell you which business
to open. Compare equivalent sources/categories, radii and collection dates.
Changing the circle invalidates old provider results until explicitly loaded again.
Saved records can be filtered without any network calls or database reload. There
is no periodic or extraction-completion refresh.

### Optional providers in Settings

Open **Settings → Maps and optional data providers**. **Area provider data** selects:

| Source | How it works |
| --- | --- |
| **Saved scraper data** | Default; uses the manually loaded database snapshot. No key or provider request. |
| **OpenStreetMap (free)** | **Load provider data for selected area** makes one Overpass query for named shops, offices, crafts, selected commercial amenities and lodging. No key needed. |
| **Google Places API (paid)** | Enter a key or unlock your local vault, optionally a supported place type such as `dentist`, then explicitly load the paid provider data. |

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
clicking one selects its business in the area results. Demo pins are fictional. OSM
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

## Explore graphs

Open **Explore → Graphs** for a scrollable analytics dashboard alongside the
unchanged Statistics tab. Four KPI cards distinguish matching businesses, average
rating among rated businesses, reported listing review counts, and locally saved
individual reviews. Eight charts show categories, status, rating distribution,
contact coverage, discovery activity, neighborhoods, reported review volume, and
saved review ratings. Choose Area, Line, or Columns for discovery activity; hover
bars, timeline points or donut legend entries for exact counts. The discovery
chart groups saved discovery dates into UTC days, months or years as appropriate;
this is not a timeline of business openings or revenue. Unknown values are
identified separately; top category and neighborhood charts show up to seven rows.

All charts use the same filtered saved businesses and associated reviews as Explore.
They update on filter changes or explicit refresh, with no new network requests,
database writes, or scraping. Graphs support the existing Light/Dark/System themes
and adapt to the available width. Optional provider observations are not included.

## Explore: simple browsing and advanced options

Explore combines the former Extracted data workspace and basic browser into one
page with one snapshot and filter state. There is no separate Extracted data tab.
The inline details panel is replaced by dialogs, leaving most of the screen for
the table. **Businesses**, **Associated reviews** and **Activity** remain available.

Start with Search and the counted searchable category selector. Rating controls
are available only in **Advanced filters**. Both rating sliders have exact numeric
inputs in 0.1 steps.
Use **All categories** to clear the category restriction. Neighborhoods have the
same searchable multi-selection dropdown, bulk actions and removable tags.

Open **Advanced filters** for a scrollable sidebar:

- Choose **Match any** or **Match all** for the selected categories.
- Enter location terms separated by semicolons (any address/neighborhood substring)
  or select neighborhoods (exact names, case-insensitive).
- Adjust the minimum and maximum rating sliders, minimum review count, required email/phone/
  website, operational status and extraction batch.
- Enable **From** or **Until**, use the calendar to choose a date and edit its time.
  Bounds are inclusive and use UTC. Unchecked bounds are unrestricted. Dates refer
  to business discovery; associated reviews inherit their business's filters.
  Missing dates are excluded when a bound is enabled.
- Groups combine with AND; all checked contact requirements must match. Missing
  ratings/review counts count as zero. Reversed rating/time ranges hide results
  and disable exports until corrected. Collapsing retains filters and shows an
  active-filter summary. **Reset** clears all filters, including the circle.

### Database and date/time settings

**Settings → Database** shows the current database and **Open database…**. These
controls no longer occupy Explore. Switching datasets loads the selected database
once; later data reloads remain manual. Switching is disabled during extraction.

**Settings → Date and time display** offers date formats with readable examples,
24-hour or 12-hour time, optional seconds and a live UTC preview. Changes save
immediately and apply to business/review tables, details, batch and planner history,
provider-fetch timestamps and date/time selectors. Changing format preserves the
filter instants and does not reload scraper data. Relative/unparseable review dates
remain as supplied. Storage, raw exports and copied raw table values retain their
original timestamps for reuse; the preference changes presentation only.

### Export and columns

Use **Export… → Export matching rows** or **Export selected rows**. CSV is the
default; the **Export type** selector beside **Export…** offers CSV, TSV, JSON and HTML.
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
native types; HTML is an escaped standalone table. Business HTML exports include
large **Open Google Maps** and **Navigate** links, even when location columns are
hidden. Links use saved business identity/coordinates, falling back to name and
address when coordinates are missing. These destination details are included in
the links even if their columns are hidden. Review exports have no navigation links.

HTML exports also work as an offline table in a browser with JavaScript enabled:

- **Search all columns** searches the exported values, case-insensitively.
- **Category** matches an individual comma-separated category exactly; **All
  categories** removes the restriction. It appears when categories are exported.
- **Column filters** offers text searches and minimum/maximum values for rating,
  review count and coordinates when those columns are exported. Filters combine;
  numeric filters exclude missing values. Reversed numeric bounds show a correction
  message and no matches.
- Tap a column heading to alternate ascending/descending sorting, or use **Sort
  by** and **Order** on your phone. Numeric columns sort numerically, with missing
  values last. **Reset filters and sort** restores the original export order.
- The matching count and empty-results message update as you filter. Swipe the
  table horizontally to see more columns. Navigation stays attached to each place.

These controls only filter records already present in that file. Export the fields
you want to filter; omitted columns cannot be searched. No internet, external
scripts, provider requests or database changes are needed. If JavaScript is blocked
by a file preview, open the file in a browser; the plain table and links still work.
Browser printing includes the currently matching rows. PDF copies are static.

To use places on your phone: filter/select businesses in Explore, choose **HTML**,
export, transfer the `.html` file to your phone, then open it in a web browser
(some file previews disable links). Tap **Open Google Maps** to verify a place,
or **Navigate** for directions from your current location. Depending on phone and
browser settings, Google Maps opens in the app or browser; navigation can show a
route preview if current location is unavailable. The list opens offline, but does
not include offline maps or routes. Use Google Maps' own offline downloads for
supported offline navigation. You can print the HTML to PDF from a browser;
whether links survive depends on the PDF tool/viewer. There is no direct PDF export.

Exports protect source/history
databases and active scraper output paths, including resolved symlink destinations.
No local exports should be published in the source repository. Field availability
still depends on Google/business websites; coverage is not exhaustive.

![Explore with basic controls, fictional records](docs/screenshots/light-theme.png)
![Optional advanced filters, fictional records](docs/screenshots/dark-explore-advanced.png)
![Searchable category dropdown](docs/screenshots/light-filter-picker.png)
![Selected categories and neighborhoods as removable tags](docs/screenshots/dark-filter-tags.png)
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

Batch search and UTC start-date/time selectors are on the history page. Explore has
separate **Discovered from / until** selectors for business first-discovery times;
associated reviews follow those business bounds. Enable a bound, choose its date
from the calendar and edit its time. Bounds are inclusive; unchecked means
unrestricted. **Settings → Date and time display** controls presentation across
both pages. Unknown record dates are excluded when a bound is active. Choose
**Show all batches in Explore** to clear the batch restriction. Rate a batch
Good / Needs work and save notes to assess your results later.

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

For **OpenAI API** planning, enter your structured-output-capable model and an
API key in **Settings**, or set `OPENAI_API_KEY` outside the app.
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


## Local API vault and limits

In **Settings → Local API vault, usage and limits**, enter a password of at least
12 characters and choose **Create / unlock vault**. Select `openai` or
`google_places`, enter a key in the vault or the provider's key field, and choose
**Save encrypted key**. Keys are saved only by this explicit action. On later
launches, unlock with the same password to load them. Use a strong, unique password;
there is no password recovery. The vault uses Scrypt-derived Fernet authenticated
encryption. The password and derived encryption key are not saved to disk.

Choose **Delete saved key for provider** to remove it from the vault and its active
field, or **Lock vault and clear key fields** to clear unlocked credentials.
Clearing a session field alone does not delete its saved key. Locking does not
cancel an in-flight request or disable `OPENAI_API_KEY`; remove that environment
variable separately if needed. Keys necessarily exist in process memory while in
use. Backups can retain older encrypted keys.

You may enter another provider name and save/delete its key through the same vault.
Only OpenAI and Google Places currently have request integrations: storing another
key does not add API support or track calls made outside this app.

Choose a provider, set limits, and click **Save limits for provider**. Defaults are
100 attempts/month and 100,000 tokens/month, with at most 4,000 output tokens per
OpenAI call. Zero requests blocks calls; zero tokens blocks OpenAI. Google Places
uses request counts, not tokens. Limits and statistics persist independently of
the vault; environment/session keys follow the same app limits. No call occurs
when you save keys or change limits.

**Read saved usage / limits** shows the UTC calendar month's request attempts,
reported input/output tokens, and tokens reserved or unknown. Attempts include
failed calls. OpenAI reserves a byte-based input allowance plus framing headroom
and the configured output cap before sending, then replaces that allowance with
reported usage, including incomplete responses. Missing usage, timeouts and crashes
retain the allowance. A request is blocked if its allowance would exceed the local
budget. This is a conservative estimate, not a model-specific tokenizer or a
guaranteed billing cap; actual tokens can exceed the estimate. Use provider-side
billing controls too. Provider charges and calls from other apps are not measured.
There is no currency conversion or automatic retry. New UTC months start fresh
without deleting old usage. Limits do not cover the original scraper or free maps.

The encrypted `api-keys.vault` and private `api-usage.sqlite3` live in Qt's OS
application-local-data directory, outside the repository. Usage contains provider
names, month and counts, without keys, prompts or response bodies. Do not publish
these private files. To update an existing installation, reinstall
`requirements-gui.txt` for the GUI-only cryptography dependency. CLI dependencies
and the original scraper are unchanged.

## Installers and application updates

See [Desktop installers and releases](docs/RELEASING.md) for bundled Linux/Windows
installation without Python setup. Settings → Application updates checks and
downloads published stable releases by default. Development releases are an opt-in
channel and may be buggy. Updates validate SHA-256 and ask you to close the idle
app for installation; reopen it afterwards. Source checkouts update through Git.
Databases and preferences are retained outside packaged installation directories.
