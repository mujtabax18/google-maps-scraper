# Changelog

## 0.0.1-dev.1 — 2026-12-05 (desktop development release)

- Add per-user Linux and Windows installers with bundled Python and dependencies.
- Add local version preparation, platform build/smoke test and shared GitHub draft
  upload scripts. Publishing remains manual; no hosted workflows are added.
- Add background startup update checks/downloads, stable by default, opt-in
  development channel, SHA-256 verification and idle restart approval.
- Keep packaged user data outside the installation and support frozen scraper
  child processes and fictional demo launches without modifying the original CLI.
- Document build requirements, OS compatibility and unsigned installer limitations.


## 2026-12-04 — Filter and sort exported HTML on a phone

- Added offline search, exact category filtering, per-column text/numeric filters,
  matching counts, empty/invalid-range states and reset to standalone HTML exports.
- Added tappable sort headings and mobile sort/order controls, numeric ordering
  with missing values last, and stable navigation links while rows move or hide.
- Kept CSV/TSV/JSON and desktop filtering unchanged. No external scripts or services.
- Added opt-in headless Chromium interaction checks and fictional Light/Dark mobile
  HTML screenshots generated through `scripts/capture_screenshots.py --html-export`.

## 2026-12-04 — Mobile navigation from HTML exports

- Business HTML exports include tappable Open Google Maps and Navigate links,
  mobile viewport sizing, readable action buttons and light/dark browser colors.
- Preserve filtered/selected row order and chosen columns; link destinations use
  saved location fields even when those columns are hidden. No offline map download
  or direct PDF export is added. Documented phone transfer and browser print-to-PDF.

## 2026-12-04 — Optional Explore graphs

- Added a separate Graphs tab with four KPIs and eight filter-aware charts, including
  horizontal bars, columns, a donut, contact coverage bars, and selectable discovery
  area/line/column views. Existing Statistics and other workflows are unchanged.
- Uses native Qt painting with no additional dependencies or database access.
- Added aggregation tests, an offline GUI regression and fictional screenshot targets.
  Aggregation tests passed; GUI verification is blocked in the editing environment
  by missing PySide6.

## 2026-12-04 — Compact Statistics without comparisons

- Removed comparison controls, snapshots and the comparison table. The tab is now
  named Statistics, with one metrics line and a full-height category breakdown.
- Moved missing-value counts, rated sample size and map exclusions into hover
  details; removed repeated source, scope and explanatory text from Statistics.
- Retained provider attribution and limits in the separate provider listings view.
  Provider-loading controls now use provider-data wording rather than comparisons.
- Updated regressions, documentation and fictional Light/Dark screenshots.

## 2026-12-04 — Statistics follow Explore results and simpler browsing controls

- Statistics now summarize the exact filtered business-table membership, without
  requiring an area. Disabled map filtering includes ungeocoded/outside records;
  enabling the circle filters businesses, reviews, exports and statistics together.
  Density is unavailable without an active map filter. Optional provider listings
  remain separate and never replace saved-business statistics or comparisons.
- Moved minimum rating into Advanced filters alongside maximum rating, retaining
  active-filter summaries when collapsed. Removed the rating control from the top.
- Changed Explore refresh actions to distinct icons with descriptive tooltips and
  accessible names; retained scoped/manual loading.
- Business details now require a double-click with the mouse; single clicks select
  rows. Enter remains available for keyboard access. Review clicks are unchanged.
- Updated offline checks, user guides and fictional screenshots in both themes.

## 2026-12-04 — Area tools merged into Explore and easier filters

- Removed the separate Area research page. Explore's map-circle filter now applies
  to saved businesses, associated reviews, copies and exports; statistics and
  comparisons live inside Explore. Optional provider observations stay separate.
- Added large searchable category/neighborhood dropdowns, removable tags, Select
  all / Select none / Invert, and rating sliders with precise numeric inputs.
- Added calendar/time selectors and shared persistent date/time display preferences
  in Settings, with readable format examples and UTC instants preserved.
- Moved database identity/switching to Settings and export format beside Export.
  Retained explicit refresh, upstream CLI and scraper, and optional Qt.
- Updated offline regressions, documentation and fictional theme screenshots.

## 2026-12-04 — Encrypted API vault and local usage limits

- Added a password-protected local vault for OpenAI, Google Places and named
  additional providers, with explicit save, replace, delete, unlock and lock.
- Added persistent UTC-month request limits, OpenAI input/output token reporting,
  configurable output caps and conservative reservations for unknown usage.
  Calls blocked by local limits are not sent; environment keys use the same limits.
- Added offline persistence, tamper/password, concurrent-limit and request-accounting
  checks, user documentation and fictional Light/Dark Settings screenshots.
- This user-requested persistence replaces the earlier session-only key policy.
  Custom-provider storage does not add integrations; local estimates are not
  provider billing caps. Original scraper and CLI are unchanged.

## Unified Explore with optional advanced filters — 2026-12-04

- Merged Extracted data into Explore and removed the duplicate tab/filter pipeline.
  Kept basic search/category/rating visible, with advanced filters and export-column
  choices hidden until requested. Active advanced filters remain visible in a summary.
- Made the table occupy most of the page, with useful default columns. Business
  and review row clicks/Enter open separate details dialogs; Ctrl/Shift-click keeps
  multi-row selection. Details preserve scrolling and active copy selections.
- Preserved manual/scoped refresh, exact categories, associated-review filtering,
  combined filters, batch/date filters, sorting and CSV/TSV/JSON/HTML exports.
  All fields remain available in dialogs and optional column/export controls.
- Updated offline regressions, documentation and fictional Light/Dark screenshots.

## Browser link string compatibility — 2026-12-04

- Fixed an AttributeError when opening map attribution, policy, Settings or area
  result links emitted as strings. The shared browser helper now normalizes both
  strings and Qt URLs before validation and OS dispatch.
- Added mocked dispatch and GUI signal regressions; non-web links remain rejected.

## Simple Start map dialog and provider settings — 2026-12-04

- Added Choose area on map on Start: automatically loaded native OSM map,
  location search, click/drop or drag pin, map dragging, wheel/pointer zoom,
  double-click zoom, keyboard navigation and radius controls, with no coordinates.
- Map confirmation returns to Start without starting extraction; Cancel preserves
  the prior selection. Required attribution remains compact and visible, with a
  small lower-left information icon for policy/privacy tooltip and links.
- Moved optional OSM/paid Places source selection, keys and explicit provider-data
  requests into Settings. Area research now focuses on results/statistics; ordinary
  extraction continues through the existing scraper. No automatic paid requests.
- Updated offline interaction/regression tests, user guides and both theme captures.

## Remove fictional area picker — 2026-12-04

- Removed the dummy Area picker tab, fictional road-map fixture, obsolete tests,
  screenshots and current user-guide references at the owner's request.
- Retained Area research, real OSM maps, radius analysis, business pins and the
  separate fictional-data demo. Moved reusable radius geometry into its own module.

## Area research and optional paid Places — 2026-12-04

- Added a native OpenStreetMap view with explicit tile loading, bounded downloads,
  seven-day tile cache, clickable center/radius and business pins from OSM.
- Added explicit free Photon location lookup, bounded/cached session searches,
  and Overpass commercial-feature queries; no embedded browser or typeahead.
- Added saved-data distance filtering, stable-ID deduplication, missing-coordinate
  counts, exact categories, pin/row selection, descriptive statistics and ten
  in-memory comparison observations, with separate business/statistics views.
- Kept the existing scraper as default. A GUI-only grid-center adapter prepares
  extraction using the chosen circle; viewports may return outside-circle records.
- Added optional paid Nearby Search with session-only keys, explicit requests,
  attribution and a visible 20-result sample limit. Google results are separated
  from OSM maps, without persistence or exports.
- Preserved manual/scoped refresh, the offline fictional picker, themes, upstream
  sources/CLI and optional Qt. Added offline regressions and fictional screenshots.

## Offline native area picker — 2026-12-04

- Added Area picker with a bundled fictional district drawn entirely in Qt,
  click/keyboard center selection, radius in kilometres and a circle preview.
- Added inline radius validation, reset, a scale bar, equal map scale on resize,
  and an explicit notice when the preview extends beyond the fixture.
- Kept this selection separate from grid extraction and saved-data filters.
  Added no network provider, browser widget, dependency or core scraper change.
- Added offline input/geometry/integration tests and Light/Dark screenshots.
- Stopped at the picker milestone; business pins and area statistics remain pending.

## Simpler start and Linux launch — 2026-12-04

- Added Start with Category, Location, and Start extraction; existing extraction
  options are collapsed under Advanced with their defaults and behavior preserved.
- Added a Linux launcher that creates the optional GUI environment on first use
  and reuses it on later launches without activation or unnecessary installation.
- Added a temporary fictional demo shared with screenshot generation, with
  extraction and AI disabled. Kept the original scraper and Qt-free CLI unchanged.
- Updated launch/user guides, offline regressions and Light/Dark screenshots.
- Scoped this work to the requested first session; no map or later roadmap work.

## Legal and responsible-use documentation — 2026-12-04

- Linked source terms, software and data licenses, and user responsibilities for
  collection, privacy, exports, and redistribution from the README and GUI guide.
- Recorded the owner’s self-reported experience of extracting more than 600
  business listings in one day.

## Extracted data workspace — 2026-12-04

- Added a separate Extracted data page while preserving the existing pages.
- Combined multiple categories (any/all), address location terms, neighborhoods,
  rating range, review counts, contact requirements, status, batch and UTC dates.
- Associated reviews inherit all business filters. Added independent sorting,
  visible/exported column choices, selected/filtered export and clipboard copy.
- Added TSV and escaped standalone HTML alongside CSV and JSON exports.
- Kept explicit refresh controls, read-only browsing and external Maps opening.
- Added offline regressions, fictional-data screenshots and workspace documentation.

## Local verification only — 2026-12-04

- Removed the GitHub Actions workflow and README CI badge at the owner's request.
- Disabled GitHub Actions at the repository level; no active runs remained.
- Kept the offline tests and documented how to run them locally.
- Updated agent/contributor instructions to prevent hosted automation from being
  reintroduced without an explicit user request.
- GUI behavior, the original scraper, licensing, screenshots, and user data are unchanged.

## Desktop GUI release — 2026-12-04

Built on upstream commit `53db41b` from
[sonagara-vashram/google-maps-scraper](https://github.com/sonagara-vashram/google-maps-scraper).
The original scraper implementation is unchanged.

### Added

- Optional PySide6 desktop frontend and `gui.py` launcher.
- Extraction controls that call the existing CLI in a child process, with activity
  output, cooperative stopping, and the original resume behavior.
- Business/review tables, full-width business details, and numerical sorting.
- Category discovery with per-category counts, an All categories option, and
  combined category/text/rating/contact/status filters.
- CSV and JSON exports for filtered or selected rows, with spreadsheet formula
  neutralization in CSV and native values preserved in JSON.
- Light, dark, and system themes with saved appearance preferences.
- Manual Refresh selected and Refresh all controls that read the saved database.
- External Maps and website links using the OS browser association; Linux prefers
  the current GIO MIME association, with xdg-open as an availability fallback.
- Offline regression tests, fictional-data screenshots and a reproducible capture
  script, contributor guidance, and dated AI contribution records.

### Refined during development

- Replaced the embedded browser with external opening and expanded the details panel.
- Fixed mixed system/widget colors, low-contrast controls, and narrow sidebar layout.
- Removed periodic automatic refresh and automatic reloading after extraction ends.
- Prevented unchanged details from being rebuilt; preserved scrolling on updates
  and deferred text replacement while a copy selection is active.

### Publication preparation

- Rewrote the main README with a separate everyday-user quick start and developer notes.
- Preserved the upstream README and MIT license; documented original and AI contributions.
- Added broader ignore rules for runtime data and credentials.
- Kept collected records, user databases, proxy credentials, and local exports out of
  the new release files. Screenshots contain only fictional records.

See [docs/AI_DEVELOPMENT_LOG.md](docs/AI_DEVELOPMENT_LOG.md) for validation evidence.

### CI runner correction — 2026-12-04

- Added the Linux EGL/OpenGL, XKB, and D-Bus runtime libraries required by Qt on
  minimal GitHub runners, including offscreen tests.
- Disabled matrix fail-fast so Python 3.11 and 3.13 report their results independently.
- Documented the shared-library requirement in GUI troubleshooting.

## Dashboard additions, part 1 — 2026-12-04

- Kept the existing workflow on Explore and added Extraction / batches with live
  discovery notifications, job progress, cooperative stop and persistent batch history.
- Added batch/date-time filtering, new/existing counts and user result assessments.
- Kept core scraper files, manual refresh, category semantics and themes intact.

## Dashboard additions, part 2 — 2026-12-04

- Added optional AI planner and Settings pages, browser prompt/copy-paste planning,
  strict JSON validation, previews and sequential searches through the original runner.
- Added optional OpenAI Responses API planning with session-only keys, background
  requests, sanitized errors and locally saved responses/assessments.
- Added private MCP inbox import; the optional server is delivered in part 3.

## Dashboard additions, part 3 — 2026-12-04

- Added the optional local stdio MCP planning server, separate dependency file,
  host configuration instructions and a real protocol/inbox test.
- Marked unfinished jobs incomplete even when the upstream process exits zero;
  cancel remaining planned searches on these incomplete runs.
- Preserved plan-history selection when saving assessments, displayed zero counts,
  refreshed fictional screenshots, and added a change/verification/rollback guide.
- Final local result: 25 tests pass with MCP installed; the default installation
  passes 24 tests and explicitly skips the optional MCP test. No live paid/API or
  Google extraction calls, real browser launches, pushes or hosted automation.

## Simpler paste-and-start planning — 2026-12-04

- Simplified AI planner to one reply box and **Start searches**. That action
  validates/saves the pasted reply automatically and starts its search queue;
  the original intention and a separate preview step are no longer required.
- Kept **Preview searches (optional)** and tucked prompt/API/inbox/history tools
  under **Prompt tools and saved plans**.
- Accepted copied line-continuation backslashes and whitespace entities outside
  JSON strings, plus a single JSON code block with surrounding explanation.
  Preserved string escapes and strict plan limits; malformed replies still stop
  before extraction and show a specific parsing hint.
- Updated guides, MCP handoff text, fictional screenshots and offline regressions.
