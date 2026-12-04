# Dashboard changes and local verification

The owner requested these additions in three small local commits, preserving the
existing GUI, keeping AI optional and initially avoiding pushes. The owner later
authorized committing and pushing the completed updates, including the extracted-data
workspace described below. OpenAI Codex generated the
implementation under the owner's direction. This session identifies Codex as
GPT-6-based; the exact deployed model identifier is unavailable.

## Parts and review boundaries

| Part | Commit | Main files and changes |
| --- | --- | --- |
| 1. Batches and progress | `964e9ea` | `desktop_gui/history.py`, `dashboard.py`, `telemetry.py`, `timefilter.py`, `runner.py`, `app.py`: sidecar history, unique new/existing listing membership, live committed-discovery notifications, job completion, batch and UTC discovery-time filters. |
| 2. Optional AI planning | `3ed2eaf` | `desktop_gui/planning.py`, `planner_ui.py`, `mcp_inbox.py`, `app.py`: strict search-only JSON, browser prompts, optional API requests, previews, queued searches, saved responses and assessments. |
| 3. MCP and completion checks | Find “Add local MCP planning bridge and document dashboard changes” in `git log` | `desktop_gui/mcp_server.py`, `requirements-mcp.txt`, `tests/test_mcp_server.py`, GUI refinements: local planning tools, shared inbox, incomplete-run handling and final documentation. |

Each part also includes matching tests, changelog/development-log updates, and
fictional screenshot updates where appearance changed. Only local commits were
requested during implementation; publication was authorized separately afterward.
There are no new workflows or hosted services.

## How the changes work

The GUI runner wraps existing engine/database calls in its child process to emit
JSON notifications after records/checkpoints are saved. The original scraper
source is unchanged. The dashboard consumes those notifications without reloading
the business/review tables. Job completion is distinct from enrichment and Maps
coverage. Failed jobs remain visibly incomplete, even with a zero process exit.
Successful retries clear their unfinished marker.

A GUI sidecar stores batch timestamps/status, encountered listing identities,
searches, planning intentions/responses and user assessments. Current business
fields remain in the scraper database. Batch-filtered views/exports include the
batch's businesses and associated reviews, combined with existing category and
other filters. UTC discovery-time bounds use the stored `added` field, with
unknown dates excluded only when a bound is active. Completed-job resume behavior
is unchanged; a skipped search may have an empty batch. Previous CLI runs are not
retroactively assigned batches. If the app is forcibly killed, a batch can retain
its last recorded Running status; history is not a process monitor.

AI input is parsed into a small data contract, never executable commands or extra
scraper flags. API calls use an explicit button, an in-memory/environment key,
background thread, timeout, `store: false` and no model tools. Browser copy/paste
and hand-written JSON work without the API. The **Start searches** action validates/saves the current pasted reply and starts
its queue; previewing is optional. Prompt tools and history are collapsed by
default, and copy/paste line continuations outside JSON strings are accepted. Stop, crashes, nonzero exits, halts and incomplete jobs cancel the remaining queue.
Settings otherwise remain the chosen Explore controls.

The MCP server uses local stdio and offers only `plan_contract`,
`check_search_plan`, and `save_search_plan`. It writes an inbox, with no tool to
read business data or start scraping. A user explicitly imports and reviews inbox
plans in the GUI. It is separate from the direct OpenAI API planner and does not
provide a remotely hosted MCP endpoint.

## Recheck locally

Normal installation:

```bash
python -m pip install -r requirements-gui.txt
QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v
```

To include the optional local MCP protocol test:

```bash
python -m pip install -r requirements-mcp.txt
QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v
```

Latest extracted-data checks on Linux: **28 passed, one optional skip** without
MCP (29 tests total). Historical part-3 checks on Linux/Python 3.14 had **24 passed,
one optional skip** without MCP and **25 passed** with MCP 1.30.0. Tests use temporary fictional databases, mocked
browser dispatch and stubbed API responses. The MCP test launches the real local
server and SDK client, checks tool discovery and invalid-plan errors, and verifies
the saved inbox state. No OpenAI account, Google scraping or browser launch was
validated. Windows/macOS and a particular third-party MCP host are unverified.
See [AI_DEVELOPMENT_LOG.md](AI_DEVELOPMENT_LOG.md) for exact run commands and limits.

Appearance checks:

```bash
QT_QPA_PLATFORM=offscreen python scripts/capture_screenshots.py
```

This script creates a temporary fictional dataset and captures all five pages in
Light and Dark. Settings captures replace local executable/project paths with
examples. Do not change the script to open a user's database. Inspect the images
before publishing them. System appearance continues to choose the OS light/dark
palette.

## Roll back code without deleting local records

First close the app and copy the scraper database, its `.explorer.sqlite3` sidecar
and any MCP inbox to your private backup location. Check `git status` for unrelated
work. To inspect or roll back, use the local history:

```bash
git log --oneline -3
git show --stat 964e9ea
git show --stat 3ed2eaf
```

To remove all additions using normal revert commits, revert part 3 first, then
part 2, then part 1. Substitute part 3's actual hash from `git log`:

```bash
git revert <part-3-hash>
git revert 3ed2eaf
git revert 964e9ea
```

Later parts depend on earlier parts; reverting in this order preserves that
boundary. Reverting part 3 alone keeps browser/API planning but removes its MCP
server, so do not use the MCP connection until it is restored. Git reverts do not
delete ignored runtime databases/inbox files or clear OS preferences. Keep your
private history backups; no runtime records should be staged to make a rollback.
Re-run the offline suite after any rollback. No push is needed.

## Paste-and-start follow-up

The owner subsequently requested a simpler flow after a GPT reply with trailing
backslashes failed parsing. The follow-up commit “Simplify planner to paste and
start searches” removes the mandatory preview/validation step, retains an optional
preview and collapses prompt/history controls. It does not run searches merely
because text was pasted, imported or generated: **Start searches** is still the
explicit execution action. To undo only this follow-up, find its hash in
`git log --oneline` and use `git revert <follow-up-hash>`; private history stays local.


## Extracted-data workspace follow-up

The owner requested a separate full data-viewing/filtering/export page while
keeping the existing interface. **Extracted data** uses the manually loaded snapshot
with independent table proxies, combined business filters and associated-review
membership. It supports multiple categories (any/all), locations and neighborhoods,
plus rating ranges, review counts, contacts, status, batch and UTC dates. Locations
match saved address/neighborhood text; they do not represent geographic boundaries.
Exports use the visible columns and current sort/selection in CSV, TSV, JSON or HTML.
See the [user guide](../GUI_README.md#explore-simple-browsing-and-advanced-options) for filter semantics.

Main files: `desktop_gui/extracted_data.py`, `app.py`, `data.py`, `themes.py`,
`tests/test_desktop_gui.py`, the screenshot script and documentation. New tests
exercise filter intersections, matching reviews, invalid ranges, sorting, columns,
scoped refresh, batch membership, export formats and database overwrite protection.
Light/Dark screenshots use fictional data. Existing refresh and extraction behavior
remains unchanged; the original scraper and CLI files are preserved.

To undo only this workspace, find the commit titled “Add extracted-data workspace
with combined filters and exports” in `git log` and use `git revert <commit-hash>`.
For a complete dashboard rollback, revert this workspace and the paste-and-start
follow-up before reverting the three earlier parts. Keep private database/history
backups and run the offline suite after any rollback.

## Unified Explore (2026-12-04)

The owner requested that Extracted data be merged into Explore, with simple controls
first and row details in a dialog. The earlier separate-workspace description is
historical. Current files are `desktop_gui/explore.py` and `desktop_gui/details.py`;
`desktop_gui/extracted_data.py` and its separate navigation tab have been removed.

Explore now provides basic search/category/rating with a large table. Advanced
filters and column/export options are collapsed by default, and hidden active
filters are summarized. Associated reviews inherit every business filter. Business
and review rows open details dialogs on click/Enter; Ctrl/Shift keeps multi-select.
Refresh remains manual/scoped, dialogs preserve scroll/copy selections, and exports
support CSV/TSV/JSON/HTML. See GUI_README.md for current controls and default fields.

Local verification is recorded in AI_DEVELOPMENT_LOG.md. The upstream scraper,
CLI entry points, optional-Qt boundary and no-hosted-automation rule are unchanged.


## Explore area/filter usability revision — 2026-12-04

The owner requested merging Area research into Explore and removing its navigation
page. Explore now applies a selected circle to its shared business/review/export
pipeline, with descriptive statistics and comparisons in an internal tab. Optional
provider observations remain separate from saved/exportable records. Searchable
facet dropdowns, selection tags, bulk actions, rating sliders and calendar/time
selectors replace cramped lists and free-text date entry. Settings holds database
identity/switching and persistent date/time presentation; Export type is beside
Export. Raw records/exports retain timestamps. See GUI_README.md for current controls
and AI_DEVELOPMENT_LOG.md for local test and screenshot evidence.


## Statistics follow the business table — 2026-12-04

Explore statistics now consume the business table's final filtered membership,
including records without coordinates when no map restriction is active. The map
selection is solely another filter for businesses, reviews, exports and statistics;
optional provider listings do not replace saved-business statistics. Counts and
comparisons work without an area, while density requires an active circle filter.
Rating controls are confined to Advanced filters. Refresh controls use icons with
tooltips and accessible names. Business dialogs open by double-click or Enter;
single clicks select rows, and review click behavior is unchanged.


## Compact Statistics — 2026-12-04

Comparison controls and saved comparison rows have been removed at the owner's
request. Statistics now shows one line of metrics and the category table. Hover
details hold sample size, missing-value and map-exclusion diagnostics. Scope/source
explanations are no longer repeated above the table. Required provider attribution
and sample limitations remain in the separate optional-provider listings view.
