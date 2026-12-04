# Changelog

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
