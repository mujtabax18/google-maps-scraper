# AI-assisted development record

This record distinguishes confirmed implementation work, human direction, and
verification limits. Dates use Asia/Karachi. Future agents must append accurate
entries and follow [AGENTS.md](../AGENTS.md).

## 2026-12-03 to 2026-12-04 — Desktop implementation and revisions

**Human role:** The repository owner requested and directed the GUI and subsequent
revisions. The owner did not manually write the generated implementation.

**AI tool:** OpenAI Codex, identified by its session instructions as based on GPT-6.
The exact deployed model identifier was not exposed. No more specific model version
is claimed. No independent human implementation review or security audit is claimed.

**Upstream baseline:** `sonagara-vashram/google-maps-scraper`, commit `53db41b`.
The original scraper modules, CLI entry points, license, and base dependency files
were preserved.

### Implemented behavior

- A separate `desktop_gui` frontend runs the original CLI through a child-process
  runner. The stop protocol requests cooperative interruption rather than replacing
  the original engine.
- A read-only SQLite adapter exposes stored business details and reviews. The GUI
  provides sorting, combined filters, CSV/JSON exports, and clipboard copying.
- System/light/dark themes use complete Qt palettes and consistent widget styling.
- At the owner's request, the initial embedded browser was removed. All web links
  use the OS browser; Linux uses the registered GIO MIME handler, with xdg-open as
  a fallback when GIO is missing. Browser-dispatch tests use mocks.
- Category discovery lists all individual categories and business counts. Matching
  is exact and case-insensitive; the category also filters associated reviews.
- A reproduced details-view regression showed that repeated HTML replacement reset
  scrolling and text selection. Unchanged details now skip replacement, changed
  details preserve scroll position, and active text selections defer replacement.
- At the owner's request, periodic refresh and completion-time reload were removed.
  Refresh selected reloads only the displayed business and its reviews; Refresh all
  reloads the database view. Neither action starts another scrape.

### Final local checks for the implementation

- `QT_QPA_PLATFORM=offscreen .venv/bin/python -m unittest discover -s tests -v`:
  **14 tests passed** before release-documentation preparation.
- Tests cover filters, numeric sorting, exact/multiple categories, scoped/manual
  refresh, scroll/selection and clipboard stability, CSV/JSON exports, read-only
  database access, CLI child-process invocation, cooperative stopping, and OS-browser
  dispatch decisions.
- Tests use temporary synthetic data and do not validate live Google responses,
  launch a real external browser, or establish Windows/macOS support.

## 2026-12-04 — Public fork preparation

**User instruction:** Fork the original project into the owner's GitHub account,
publish the GUI without personal data, provide professional documentation and
screenshots, preserve upstream license/attribution, disclose AI involvement, and
provide tracking instructions for future agents.

**AI identity:** Same qualified Codex/GPT-6 identification as above. Human direction
is credited separately from the generated implementation.

### Prepared artifacts

- Rewrote README.md with a separate everyday-user quick start, operating-system
  setup instructions, feature/control table, limitations, and developer guidance.
- Retained the original README unchanged in `docs/UPSTREAM_README.md` and preserved
  the original LICENSE verbatim.
- Added ATTRIBUTION.md, THIRD_PARTY_NOTICES.md, CONTRIBUTING.md, CHANGELOG.md, and
  AGENTS.md. Updated the detailed GUI guide to match the final controls.
- Added a screenshot script that creates a temporary fictional database, captures
  the actual light and dark GUI, masks its temporary path with a demonstration
  label, and does not save appearance preferences. No user database is opened.
- Broadened ignore rules for SQLite databases, CSV/JSON/spreadsheet exports,
  credentials, logs, environment files, and local agent configuration.
- Added a read-only-permission GitHub Actions workflow for Python 3.11 and 3.13.
  Official checkout v7.0.1 and setup-python v7.1.0 releases were resolved through the
  GitHub API and pinned to their immutable commit SHAs.
- Corrected a test harness warning by mocking log reading when simulating process
  completion without an actual child process. This does not change runtime behavior.

### Verification and publication boundary

- `QT_QPA_PLATFORM=offscreen .venv/bin/python scripts/capture_screenshots.py`:
  captured both screenshots successfully; both were visually inspected.
- All 14 offline tests passed after screenshot/documentation preparation, with
  a final release audit recorded below before publication.
- Public screenshots contain only example.com addresses, reserved demonstration
  phone numbers, fictional businesses, and an explicit demonstration-data label.
- Commit staging uses an explicit source/documentation file list. Runtime databases,
  user records, proxies, virtual environments, credentials, and identifying local
  paths are excluded from the additions. Upstream Git history is preserved.
- Local environment: Linux, Python 3.14, PySide6 6.12.1. The CI matrix is configured
  separately; local success is not evidence that remote CI has already run.
- No live extraction or independent security audit was performed for this release.

### Final local release audit

- Re-ran the complete offline suite: **14 tests passed** in 2.976 seconds.
- Byte comparison confirmed that LICENSE and the preserved upstream README match
  their original Git blobs. No original scraper source/configuration/dependency
  files are staged as modifications.
- Checked every one of the **29 staged files** for runtime-data extensions, local
  configuration directories, identifying home-directory paths, common token/private
  key patterns, and non-example email addresses in the additions; no matches remained.
- Both staged PNGs contain no text, EXIF, or other textual metadata chunks. Their
  visible fictional records were reviewed separately.
- Verified local Markdown link targets and compiled the GUI, test, and screenshot
  Python sources successfully. `git diff --cached --check` passed.
- Publication target: `mujtabax18/google-maps-scraper`, a fork of the credited
  upstream repository. Git author identity uses the owner's public GitHub login
  and GitHub no-reply address, rather than a private email. The contribution
  disclosure above defines the human and AI roles.


## 2026-12-04 — Published fork and CI runtime correction

**AI identity and direction:** Same Codex/GPT-6-based session, with the exact
model identifier unavailable; this continues the owner's authorized publication task.

- Created the public fork at https://github.com/mujtabax18/google-maps-scraper.
- Published release commit `02d4305`. The original repository remains the local
  upstream remote, and the fork is the origin remote.
- Compared the published GitHub tree with local Git: all **54 files** and blob
  hashes matched. No runtime-data or credential file extensions were present.
- The first remote CI run failed during Qt import because the runner lacked
  `libEGL.so.1`; it did not reach the tests. The other matrix job was cancelled by
  the default fail-fast behavior. This was an environment/setup failure, not a
  successful test result.
- Added `libegl1`, `libopengl0`, `libxkbcommon0`, and `libdbus-1-3` installation to
  the workflow and disabled matrix fail-fast. Added the missing-library guidance
  to GUI_README.md and recorded the correction in CHANGELOG.md.
- Original failing-run evidence:
  https://github.com/mujtabax18/google-maps-scraper/actions/runs/47296446168
- The correction changes CI configuration and documentation only; the 14 local
  tests had already passed, and runtime source files remain unchanged.


### Confirmed remote verification

The corrected workflow at commit `2bebbcc` completed successfully:
https://github.com/mujtabax18/google-maps-scraper/actions/runs/47296661776

- Python **3.11**: all **14 tests passed** in 1.576 seconds.
- Python **3.13**: all **14 tests passed** in 1.032 seconds.
- Both jobs installed the GUI dependencies and ran on GitHub-hosted Linux.
- These are offline tests; they do not establish live extraction availability,
  actual browser launching, or Windows/macOS compatibility.

Updated README.md with a CI badge and this verified result. This final documentation
update introduces no runtime changes. The original source and MIT license remain
unchanged, and the only screenshots published are the reviewed fictional-data images.


## 2026-12-04 — Remove GitHub Actions; retain local verification

**User instruction:** Remove GitHub Actions and keep verification local, with no
hosted automation usage for this repository.

**AI identity:** OpenAI Codex, identified in this session as GPT-6-based; the exact
deployed model identifier remains unavailable. The owner directed this change.

- Disabled Actions for `mujtabax18/google-maps-scraper` through the repository's
  Actions permissions API and verified `enabled: false` before pushing the removal.
- Checked the repository's recent runs; none were active or queued at that point.
- Deleted `.github/workflows/gui-tests.yml` and removed the README's status badge.
- Updated README.md and CONTRIBUTING.md to describe local-only verification.
- Updated AGENTS.md to prohibit adding/re-enabling hosted workflows without an
  explicit user request, and recorded the change in CHANGELOG.md.
- Preserved earlier verification entries as historical records. They do not mean
  the repository currently has an active CI workflow.
- Validation: checked the patch for whitespace errors and verified no workflow
  definitions remain. No runtime code changed, so the previously passing local
  14-test suite was not rerun for this configuration/documentation-only change.
- Personal data, runtime databases, credentials, the original scraper implementation,
  screenshots, and the original MIT license were not changed or added to the commit.

## 2026-12-04 — Dashboard additions, part 1 (local only)

**Direction:** Owner requested incremental, reversible local commits, no push,
existing behavior preserved, batch/date-time history and visible extraction progress.
**AI:** OpenAI Codex, session identified as GPT-6-based; exact deployed identifier
unavailable. Human requirements and generated implementation are separate roles.

- Added private GUI sidecar history, UTC filters and a dedicated extraction page.
  GUI child-process wrappers emit committed discovery/checkpoint notifications;
  original scraper files and CLI entry points remain untouched. No polling or
  automatic dataset reload was introduced. Batch membership includes re-encounters.
- Files: desktop_gui/{app,runner,history,telemetry,dashboard,timefilter}.py,
  tests/test_desktop_gui.py, scripts/capture_screenshots.py, theme/batch PNGs,
  GUI_README.md, CHANGELOG.md and this log.
- `QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v`: 17 tests
  passed, including batch isolation, UTC bounds, deduplication, chunked notifications
  and unchanged database results through telemetry. An initial test run exposed
  a QWidget event-name collision; renamed the notification method and reran.
- `QT_QPA_PLATFORM=offscreen python scripts/capture_screenshots.py`: generated
  Explore/batch screenshots in both themes with temporary fictional data; inspected
  all four. No user database, scraped data or credentials used in screenshots.
- Limits: offline Linux checks only; no live extraction, browser launch or other
  platform verification. History starts with new GUI runs and is not a full
  result snapshot. Job completion does not imply exhaustive Maps coverage.

## 2026-12-04 — Optional planning, part 2 (local only)

**Direction/identity:** Continues the owner's request for optional AI used only to
translate intentions into JSON. OpenAI Codex, session identified as GPT-6-based;
exact model identifier unavailable. No independent audit or manual authorship claimed.

- Added planning.py, planner_ui.py and mcp_inbox.py; wired new pages and sequential
  plan execution into app.py. Preserved original scraper, command entry points,
  optional Qt boundary, explicit refresh and existing extraction controls.
- A strict 1–20-search JSON contract permits only category/location/query and
  rationale. Browser prompts require no API account. API uses the Responses
  endpoint, structured output and store:false; only entered intention/schema are
  sent, keys remain in session memory/environment. No paid/live calls performed.
- Saved local intentions/responses (including invalid responses and error
  summaries), plan-to-batch links and human assessments. No AI quality verdicts
  or fabricated business imports. Stop/error/halts cancel queued searches.
- Added tests/test_planning.py and planner/queue/inbox integration tests.
  `QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v`: 23 passed.
  API tests stub the HTTP boundary, covering schema/request serialization, timeout,
  refusal/incomplete results, 429/network errors and redacted error messages. These
  checks do not establish real provider compatibility or network behavior.
- Read OpenAI first-integration guidance and Postman simulation skill; chose
  existing unittest checks for local contract logic, without creating/uploading a
  simulation or claiming simulated HTTP transport verification.
- Official contract references inspected: https://developers.openai.com/api/reference/resources/responses/methods/create
  and https://developers.openai.com/api/docs/guides/structured-outputs .
- `QT_QPA_PLATFORM=offscreen python scripts/capture_screenshots.py`: generated
  fictional Explore/batches/planner/settings images in both themes. Inspected new
  planner/settings images; screenshot settings replace machine paths with examples.
- Affected: GUI planning/inbox/app modules, GUI/planning tests, screenshot script
  and PNGs, GUI_README.md, CHANGELOG.md and this log. MCP installation and protocol
  verification are the next separate part. No push or hosted automation.

## 2026-12-04 — MCP and final local checks, part 3

**User direction:** Finish the dashboard/batches/optional AI features in local,
reversible parts, update the README and verification instructions, commit locally
and do not push. Same confirmed OpenAI Codex/GPT-6-based session identification;
exact deployed model identifier unavailable. No independent review/audit claimed.

- Added a local stdio MCP planning server and separate requirements-mcp.txt
  (`mcp>=1.28,<2`, official v1 maintenance API). Tools expose the contract, validate
  and save a plan; they cannot scrape, read business records or access API keys.
  GUI inbox import remains an explicit action. No HTTP MCP endpoint was deployed.
- Fixed incomplete-job handling where the original engine exits zero after failed
  jobs; remaining plans now cancel. Successful retries clear the marker. Preserved
  selected plan-history rows after reviews and made zero counts visible.
- Updated README.md, GUI_README.md, THIRD_PARTY_NOTICES.md, CHANGELOG.md and added
  docs/DASHBOARD_CHANGES.md with implementation boundaries, recheck/rollback steps.
  Other affected files: desktop_gui/{mcp_server,mcp_inbox,history,dashboard,app,
  planner_ui}.py, tests/{test_mcp_server,test_desktop_gui,test_planning}.py and PNGs.
- Read MCP testing guidance. `postman mcp -h` exposed no MCP subcommand in installed
  Postman CLI 1.74.0; `postman update --check` failed. Used the official MCP SDK
  client for repeatable local protocol tests instead, with no Postman uploads or
  workspace changes. Reference: https://py.sdk.modelcontextprotocol.io/v1/ .
- `python -m pip install --target /tmp/maps-explorer-mcp-deps -r requirements-mcp.txt`:
  installed MCP 1.30.0 and dependencies in a temporary test-only directory. GUI and
  base CLI dependency files were not changed.
- `QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v`: ran 25 tests
  in 16.029 seconds, **24 passed, optional MCP test explicitly skipped**.
- `QT_QPA_PLATFORM=offscreen PYTHONPATH=/tmp/maps-explorer-mcp-deps python -m unittest discover -s tests -v`:
  **25 passed in 17.403 seconds**, run outside the restricted sandbox. Initial stdio
  attempts stalled in sandboxed async thread wakeups; diagnostic runs isolated this
  to the execution environment, and the same protocol test passed outside it.
  Added a 10-second client timeout; interrupted earlier stalled test processes.
- Real MCP checks initialize a local stdio session, verify exactly three tools,
  reject an invalid plan with isError, validate a fictional plan, save it and verify
  its temporary inbox row. This establishes local protocol behavior, not a specific
  AI host integration. API tests remain HTTP-boundary stubs, not live calls.
- `QT_QPA_PLATFORM=offscreen python scripts/capture_screenshots.py`: regenerated
  eight fictional-data PNGs. Both themes of Explore/batches and planner/settings
  were inspected across the final preparation. No user database was opened by the
  capture script; machine paths in Settings are replaced with examples.
- `python -m compileall -q desktop_gui tests scripts/capture_screenshots.py` passed.
  A CLI import/argument parse with Qt and MCP deliberately blocked succeeded.
  `git diff 964e9ea^ -- google_maps_scraper main.py gui.py LICENSE requirements.txt pyproject.toml config .github`
  was empty, confirming those preserved files had no changes from this work.
- Final limitations: no live extraction, paid OpenAI call, actual browser launch,
  hosted remote MCP, Windows/macOS check or security audit. History records only
  new GUI runs; forced application termination may leave last-known Running state.
  Screenshots and tests contain fictional data; runtime files and private paths
  are excluded from explicit commit staging. No push or hosted automation used.

### Final review before part 3 commit

- Corrected the sidecar upsert so out-of-order worker notifications cannot turn
  a listing first inserted in this batch into an existing-only count. Added an
  offline reversed-notification case to the history test. Re-ran the full suite
  using the same MCP-enabled command above: **25 passed in 17.198 seconds**.
- Local Markdown link targets resolve, Python compilation passes, and all eight
  screenshot PNGs lack textual/EXIF metadata. Whitespace checks pass. Explicit
  staging excludes databases, exports, credential/configuration files and private
  machine paths; commit identity uses the existing GitHub no-reply address.

## 2026-12-04 — Simplify pasted GPT replies (local only)

**Human direction:** Owner reported an unnecessarily difficult planner flow and a
GPT JSON reply rejected after copying with trailing backslashes. Requested a page
where pasting the reply is enough to start through a simple action.
**AI identity:** OpenAI Codex, identified by this session as GPT-6-based; exact
model identifier unavailable. No independent review or manual authorship claimed.

- Replaced mandatory validate/preview/run steps with **Start searches**, which
  validates and saves the current pasted reply before emitting the search plan.
  The original prompt is optional. Kept preview optional and collapsed prompt,
  API, MCP inbox, saved-plan and assessment tools. Importing/pasting/generating a
  reply alone never begins extraction. This intentionally changes the earlier
  mandatory preview behavior at the owner's request; all other manual-refresh,
  category/theme and original scraper boundaries are preserved.
- Added parsing for extra end-of-line backslashes and copied whitespace entities
  only outside JSON strings. Preserved quote/backslash/newline escapes within
  values, schema/size limits and invalid-input rejection. Syntax errors report a
  line/column hint instead of incorrectly describing the reply as business results.
- Offline regressions cover a fictional 20-search pasted reply with three trailing
  backslashes per line, no original prompt or preview, automatic local response
  saving, subsequent invalid edits, escaped string preservation, and actual
  two-search runner queue execution using the offline report command. Importing
  inbox plans still waits for Start. No user-supplied location or screenshots were
  copied into fixtures, public screenshots or logs.
- `QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v`: 27 tests ran
  in 19.148 seconds, **26 passed, optional MCP protocol test skipped** because its
  SDK is absent in the normal Python environment. API and browser boundaries are
  mocked. No live scraping, browser launch, API call or MCP host integration tested.
- `QT_QPA_PLATFORM=offscreen python scripts/capture_screenshots.py`: regenerated
  fictional screenshots; inspected the simplified planner in Light and Dark.
  Kept unchanged batch screenshots at their previous demonstration timestamps.
- `python -m compileall -q desktop_gui tests scripts/capture_screenshots.py` and
  `git diff --check` passed. Documentation now describes paste → Start searches.
- Affected: desktop_gui/{planning,planner_ui,app,mcp_server}.py, planning/GUI tests,
  scripts/capture_screenshots.py, planner PNGs, README.md, GUI_README.md,
  docs/DASHBOARD_CHANGES.md, CHANGELOG.md and this log. One follow-up local commit;
  no push, hosted automation, core scraper changes or private runtime files.

## 2026-12-04 — Separate extracted-data workspace (local only)

**Human direction:** Keep the existing interface and add a separate full page for
viewing extracted data, combining multiple categories/locations and other filters,
and exporting different formats.
**AI identity:** OpenAI Codex, identified by this session's instructions as based
on GPT-6; exact deployed model identifier unavailable. The user supplied direction;
implementation and checks were AI-assisted, without independent review claims.

- Added Extracted data as a separate page, sharing the explicitly loaded business
  and review models while keeping its own filters, selection, sorting and columns.
  Existing pages and the original scraper/CLI remain intact. No periodic or
  completion-time reload, live scraping or embedded browser was added.
- Added exact case-insensitive counted categories with any/all selection, multiple
  address/neighborhood location substrings, exact neighborhood selection, rating
  range, minimum review count, simultaneous contact requirements, status, batch
  and inclusive UTC discovery bounds. Reviews inherit all matching business IDs.
  Location terms are text matches because upstream has no city/country columns.
- Added selected/filtered CSV, TSV, JSON and escaped standalone HTML exports, with
  independent visible/exported columns for businesses/reviews. Spreadsheet formats
  neutralize formulas. Export guards protect source/history databases and active
  scraper outputs, including resolved symlink destinations. Invalid ranges hide
  results and disable exporting. Details defer changes under active text selection.
- Offline regressions cover combined filters, category counting/any/all, associated
  reviews, independence from Explore, invalid/reset filters, sorting/column export,
  scoped refresh, batch membership, all four export dialogs, HTML escaping, TSV
  multiline/formula handling, and a source-database symlink overwrite attempt.
  An initial run exposed incorrect Counter mapping input in category discovery;
  changed it to count category keys and reran the suite successfully.
- `QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v`: 29 tests
  ran, 28 passed and the optional MCP SDK protocol test was explicitly skipped.
- `QT_QPA_PLATFORM=offscreen python scripts/capture_screenshots.py`: regenerated
  ten screenshots using a temporary fictional database; inspected the new page
  in Light and Dark. Adjusted sidebar wrapping and themed facet checkboxes after
  inspection. Existing screenshot navigation now includes the additional tab.
- `python -m compileall -q desktop_gui tests scripts/capture_screenshots.py` and
  `git diff --check` passed. Local checks only: no live Google, browser launching,
  paid API, MCP host, Windows or macOS verification. No hosted workflows, commits
  or push performed. No user database was opened for tests or screenshots.
- Affected: desktop_gui/{extracted_data,app,data,themes}.py,
  tests/test_desktop_gui.py, scripts/capture_screenshots.py, screenshot PNGs,
  README.md, GUI_README.md, CHANGELOG.md and this log.


## 2026-12-04 — Extracted-data publication preparation

**Human direction:** Owner explicitly requested a Git commit and push, with
documentation and related records updated accordingly. This supersedes the earlier
local-only publication boundary for these completed GUI changes.
**AI identity:** OpenAI Codex, session identified as GPT-6-based; exact deployed
model identifier unavailable. Human direction remains separate from generated work.

- Updated the README quick start and feature list, detailed GUI guide, changelog
  and dashboard implementation/rollback guide for the new extracted-data page.
  Distinguished current offline counts from historical MCP-enabled checks and
  documented all five page captures. Added TSV export ignore rules.
- Publication includes the extracted-data implementation, regressions and ten
  fictional-data screenshots. It excludes runtime records, databases, exports,
  credentials and local agent settings. Git uses the configured GitHub no-reply
  email. The upstream scraper, CLI entry points and complete MIT license remain
  unchanged. No GitHub Actions workflows are added or enabled.
- Final `QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v`:
  29 tests ran in 43.306 seconds; 28 passed, one optional MCP SDK test skipped.
  Compilation and `git diff --cached --check` passed. Local documentation links
  resolve; all ten screenshot PNGs lack text/EXIF metadata chunks.
- Reviewed all 22 explicitly staged paths and their added text for runtime-data
  extensions, local configuration directories, identifying home paths, common
  credential patterns and non-example email addresses; no matches found.
  The original scraper, CLI, license and workflow paths have no staged changes.
- Fetched the configured fork and confirmed its main branch matched the local
  parent commit before creating this feature commit. Publication target:
  `origin/main` at `mujtabax18/google-maps-scraper`; use a normal fast-forward
  push. The session reports the resulting commit and remote verification.

## 2026-12-04 — Legal and responsible-use documentation

**Human direction:** The owner requested repository notices covering licensing,
provider terms, and user responsibilities. The owner also supplied a personal
account of extracting more than 600 business listings in one day without issues.
**AI implementation:** OpenAI Codex (gpt-6.2-sol) drafted the documentation.

- Added LEGAL.md covering the MIT software license, dependency notices, Google,
  Nominatim, optional AI providers, user data handling, and Pakistani legal
  references. Linked it from README.md, GUI_README.md, and THIRD_PARTY_NOTICES.md.
  Updated CHANGELOG.md. The performance wording in the README is
  attributed to the owner and limited to the reported run.
- `git diff --check` passed. `git diff --exit-code HEAD -- LICENSE google_maps_scraper main.py desktop_gui gui.py`
  passed. A Perl link-target check across LEGAL.md, README.md, GUI_README.md, and
  THIRD_PARTY_NOTICES.md found all 32 local targets. The initial Node.js check
  could not run because Node.js was unavailable.
- Documentation only. No runtime tests, live extraction, independent verification
  of the owner's account, or legal review was performed.
- The owner subsequently requested a local commit of these documentation changes
  and explicitly excluded the roadmap PDF. No publication was requested.
