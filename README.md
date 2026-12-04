# Maps Explorer — Google Maps Scraper with a Desktop GUI

A desktop interface for exploring, filtering, and exporting business data collected
by [Sonagara Vasram's Google Maps Scraper](https://github.com/sonagara-vashram/google-maps-scraper).
This fork adds a PySide6 interface while preserving the original scraper and command-line workflow.

[Quick start](#quick-start-for-everyday-users) · [User guide](GUI_README.md) ·
[Changes](CHANGELOG.md) · [Upstream documentation](docs/UPSTREAM_README.md) ·
[Attribution and AI disclosure](ATTRIBUTION.md) · [MIT license](LICENSE) ·
[Legal and responsible use](LEGAL.md)

![Light theme with fictional demonstration data](docs/screenshots/light-theme.png)

## Quick start for everyday users

> **Before extracting data:** Google Maps restricts copying, bulk downloading,
> and certain reuse of its content. Check your permissions, applicable laws, and
> provider terms before collecting, exporting, or sharing records. See
> [Legal and responsible use](LEGAL.md).

You need **Python 3.11 or newer**, an internet connection for extraction, and a desktop
session. You do not need a Google API key or a browser driver. The application has
no built-in service fee; your internet connection and any optional proxy service
are separate. Field availability and access depend on Google and business websites.

### 1. Download and install

Download this repository using **Code → Download ZIP** on GitHub, extract it, and
open a terminal in the extracted folder. Alternatively:

```bash
git clone https://github.com/mujtabax18/google-maps-scraper.git
cd google-maps-scraper
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it on **Windows PowerShell**:

```powershell
.venv\Scripts\Activate.ps1
```

Or on **Linux / macOS**:

```bash
source .venv/bin/activate
```

Install the GUI and launch it:

```bash
python -m pip install -r requirements-gui.txt
python gui.py
```

If your system uses `python3` instead of `python`, use that command to create the
virtual environment. On Windows, `py -3` may be available instead. If PowerShell
blocks activation, use `.venv\Scripts\python.exe` directly for installation and launch.

### 2. Find businesses

1. Enter a **category** and **location**, such as `dentists` and your city.
2. Keep **full business details** and **email extraction** enabled when you need them.
   Review text is optional and may be unavailable in some regions.
3. Click **Start extraction**. **Extraction / batches** shows job progress and
   newly found / already-saved listings. **Activity** retains diagnostic output.
4. Click **Refresh all** to display the results saved so far. The screen does not
   refresh automatically, including when an extraction finishes.
5. Click **Stop and save progress** when you want to stop; wait for the scraper to finish saving.

You can also enter a free search instead of category and location. **Wider coverage**
uses the upstream grid search and requires category and location. It increases
coverage but does not guarantee every listing.

### 3. Filter, inspect, and export

Open **Extracted data** for the full filtering workspace. Check multiple categories,
enter locations separated by semicolons, combine the other filters, then select
columns and export as CSV, TSV, JSON or HTML. Business filters also restrict the
associated reviews. The existing **Explore** controls below remain available.

| Action | How to use it |
| --- | --- |
| Browse categories | Choose a database category from **Categories**. Each entry shows its business count. |
| Show every category | Choose **All categories**. |
| Search | Type a name, address, phone number, email, or another value into the search field. |
| Refine results | Combine category, minimum rating, contact availability, and business status filters. |
| Sort | Click a column heading. Click again to reverse the order. Numeric fields sort numerically. |
| Read details | Select a business. Its available fields appear in the full-width details panel. |
| Refresh one business | Click **Refresh selected** to reload that business and its reviews from the database. |
| Refresh everything | Click **Refresh all** to reload businesses, reviews, and categories from the database. |
| Open Google Maps | Click **Open externally**, or double-click a business, to use the OS default browser. |
| Export matching rows | Choose **Export filtered** and save CSV or JSON. Current filters and sorting are respected. |
| Export specific rows | Select rows with Ctrl/Shift, then choose **Export selected**. |
| Copy | Use **Copy selected** for table rows, or select text in business details and copy normally. |

Refresh buttons read saved data; they do not run another Google search. To repeat
completed extraction jobs, enable **Revisit completed searches** before starting.
See the [complete GUI guide](GUI_README.md) for details and troubleshooting.

## What this fork adds

- A separate desktop launcher and GUI package; the original scraper modules remain unchanged.
- Light, dark, and system appearance settings, with a remembered preference.
- A business table, a reviews table, complete business details, and an activity log.
- A separate extraction dashboard with live listing notifications, job progress,
  dated batch history, UTC time filters, batch exports and result assessments.
- Optional AI search planning: browser copy/paste, OpenAI API, or a local MCP host.
  AI produces JSON search plans; the original scraper collects results.
- Database-wide category discovery, exact category filtering, search, and numeric sorting.
- A dedicated extracted-data workspace with multiple categories, locations and
  neighborhoods, combined filters, selectable columns, and CSV/TSV/JSON/HTML exports.
- Manual refresh controls and stable details scrolling/text selection.
- External links that follow the OS browser association. There is no embedded browser.
- Offline tests, reproducible screenshots, and contributor instructions.

![Dark theme with fictional demonstration data](docs/screenshots/dark-theme.png)

**Screenshot data is entirely fictional.** No personal databases, scraped business
records, account credentials, proxy credentials, or local exports are included in
this fork's additions. The screenshots show the actual desktop interface, rendered
with a temporary demonstration database.

## New dashboard pages

| Page | Purpose |
| --- | --- |
| **Extracted data** | Separate business/review workspace with multiple categories, locations, neighborhoods, combined filters, column selection and CSV/TSV/JSON/HTML exports. |
| **Explore** | Existing search controls, manually refreshed businesses/reviews, details and exports. Added UTC discovery-date filters. |
| **Extraction / batches** | Current search, job progress, new/existing listings, stop control, dated history and your result assessments. |
| **AI planner** | Translate a request into JSON, review its searches, run them sequentially, and save responses and ratings locally. |
| **Settings** | Optional API model/session key, browser AI URL and local MCP host configuration. |

Select a batch and choose **Show selected batch in Explore** to filter its saved
businesses, associated reviews and filtered exports. **Refresh all** still loads
saved results explicitly. Batch history starts with new GUI runs; old CLI runs
cannot be reconstructed. The progress bar measures completed search jobs, and
can reach 100% while details are still being enriched. It does not measure Maps
coverage. New/existing counts refer to unique listings encountered in that batch.

AI is optional. Already have GPT's JSON reply? Open **AI planner**, paste it, and
click **Start searches**. The app validates and saves it automatically, then runs
its searches. **Preview searches (optional)** lets you inspect the plan first.
Extra trailing backslashes from copied replies and JSON code fences are accepted.
You do not need to re-enter your original prompt. For prompt generation, open
**Prompt tools and saved plans**, describe your search, choose **Copy browser
prompt**, and paste it into your preferred browser AI. This needs no API key and
can use the browser service's available free tier. Manual JSON plans also work. AI does not import
business lists or replace extraction. Stop cancels the remaining plan queue.

For OpenAI API planning, enter your model and session-only API key in **Settings**
(or set `OPENAI_API_KEY`), then use **Generate with OpenAI API (paid)**. Only your
planning request and schema are sent. Review the response before running searches.
Model access and charges depend on your API account. Plans, responses, ratings and
notes stay in the private local history; do not enter secrets into planning text.

For a **local MCP host**, optionally install `requirements-mcp.txt`, copy the
configuration shown in Settings, and ask the host AI to prepare/save a search plan.
Back in the app, open **Prompt tools and saved plans** and use **Load MCP inbox**. This is a local stdio bridge;
it is not a hosted remote MCP endpoint for OpenAI's Responses API. The app's direct
OpenAI integration works separately. See the [full guide](GUI_README.md#local-mcp-connection)
for setup and the [change-by-change verification and rollback guide](docs/DASHBOARD_CHANGES.md).

![Extraction dashboard with fictional demonstration data](docs/screenshots/light-batches.png)

## Original command-line interface

For the original workflow without the desktop GUI:

```bash
python -m pip install -r requirements.txt
python main.py scrape --category "dentists" --location "your city"
```

The original entry points, engine, parser, configuration, and database implementation
are preserved. The [upstream README](docs/UPSTREAM_README.md) is retained unchanged as
an operations reference; its performance examples and claims belong to the original
project and are not independent validation of this fork.

## Data and local files

The scraper stores results locally in `state.sqlite3` and its output files. The GUI
can open another scraper database. GUI preferences are saved in the operating
system's application settings. Browsing uses a read-only database connection;
extraction writes data through the original scraper. GUI batch and planning history
is stored separately in `<database>.explorer.sqlite3`; back it up alongside your
database. The optional MCP inbox uses your OS application-data directory. Neither
history file should be committed or published.

Runtime databases, CSV exports, logs, proxy configuration, virtual environments,
and common secret files are ignored by Git. Ignore rules are a safeguard; review
files before publishing. JSON exports are ignored as well and must never be
staged for publication. The source repository is not a place to store collected data.

## Development and verification

Verification runs locally. GitHub Actions is disabled for this repository, and
no hosted workflow is required to install, use, or test the application.

Install the GUI dependencies, then run the offline suite:

```bash
QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v
```

For Windows PowerShell:

```powershell
$env:QT_QPA_PLATFORM = "offscreen"
python -m unittest discover -s tests -v
```

The tests use temporary synthetic databases and do not scrape Google or open a real
browser. The expanded offline suite was checked locally on Linux with Python 3.14.
The optional MCP protocol test requires `requirements-mcp.txt`; otherwise it is
explicitly skipped. See the development log for exact counts and commands. Windows
and macOS launch instructions are provided but have not been validated on those
systems. Historical verification results are recorded in the development log;
GitHub Actions workflows have been removed at the repository owner's request.

To regenerate the screenshots:

```bash
QT_QPA_PLATFORM=offscreen python scripts/capture_screenshots.py
```

See [CONTRIBUTING.md](CONTRIBUTING.md), [AGENTS.md](AGENTS.md), and
[the implementation record](docs/AI_DEVELOPMENT_LOG.md) before making changes.

## Attribution, AI assistance, and license

The original scraper was created by **Sonagara Vasram**. Its MIT copyright notice
and [LICENSE](LICENSE) are retained without modification. This fork does not claim
original authorship of the scraper or affiliation with its author or Google.

The repository owner supplied the requirements, guided revisions, and requested
publication. The GUI additions, accompanying tests, and fork documentation were
implemented with **OpenAI Codex, identified in this session as based on GPT-6**.
The exact deployed model identifier was not exposed and is not claimed here. The
owner does not claim to have manually written the AI-generated implementation.
See [ATTRIBUTION.md](ATTRIBUTION.md) for the contribution boundaries and
[the dated development record](docs/AI_DEVELOPMENT_LOG.md) for verification details.

This fork's additions are provided under the same MIT license. Third-party
packages, including PySide6/Qt, retain their own licenses; see
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

The original project's educational-use disclaimer is preserved in its
[upstream documentation](docs/UPSTREAM_README.md#-disclaimer-educational-purpose-only).
See [Legal and responsible use](LEGAL.md) for source permissions, privacy and
export responsibilities, and provider policies.

**Owner’s experience.** The repository owner reports personally using the
application to extract more than 600 business listings in one day without
encountering issues during that run. This is a self-reported result from one run.
Results, coverage, and access can vary.
