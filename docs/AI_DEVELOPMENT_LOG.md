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


## 2026-12-04 — Session 1: simpler entry and Linux launch

**Human direction:** Implement the simple category/location/action entry, move
technical extraction controls under Advanced without changing their behavior,
verify setup and repeat launch on one platform, keep Qt optional, use fictional
demo records, update docs, and stop after this session. The supplied roadmap PDF
was read as context, not as authorization to implement its later sessions.
**AI identity:** OpenAI Codex, identified by this session's instructions as based
on GPT-6; exact deployed model identifier unavailable. Human direction and
AI-generated implementation remain separate; no independent review is claimed.

- Added Start as the initial page with Category, Location and Start extraction.
  Free search, coverage, enrichment, repeat-search, worker/page/grid/language/
  country/proxy controls now live under collapsed Advanced. Defaults, validation,
  free-query override, CLI arguments, stop/resume and manual refresh are retained.
  Hiding Advanced does not reset values. Existing browsing/planning pages remain;
  navigation uses page objects to avoid shifted tab-index errors.
- Added optional Linux `launch-gui.sh`: create `.venv`, install GUI requirements
  on first use, reuse it on repeat launch, retry after failed installation, and
  reinstall when requirements change or dependency imports fail. Base CLI
  dependencies, entry points and scraper source were not changed.
- Added `gui.py --demo` via the GUI main function, sharing fictional fixture
  generation with screenshots. Eight businesses and one review live in temporary
  SQLite files; extraction/AI/database switching are disabled in this mode.
  The normal Start page can open it in a separate process. No user database was
  opened for tests, screenshots or launch verification.
- `QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v`:
  final run **31 tests in 55.956 seconds; 30 passed, one optional MCP SDK test
  skipped**. The first 29-test run exposed the scroll test's assumption that
  Explore was initially visible; it now opens Explore before checking scrolling.
  One overlapping intermediate run ended with exit 143 and was superseded by
  the complete final run. New regressions cover initial controls, collapsing
  Advanced without changing defaults/custom arguments, and the demo's data and
  extraction guards. Existing tests still cover manual refresh and stop behavior.
- `QT_QPA_PLATFORM=offscreen ./launch-gui.sh --demo --smoke-test` passed on Linux
  with Python 3.14.10 using the existing environment; a second invocation passed
  without installing packages. The smoke option loads the demo, checks eight
  businesses/one review, closes the window and exits zero.
- For clean setup, copied only launcher, GUI/scraper source and requirements into
  a new temporary checkout without a virtual environment. Ran
  `QT_QPA_PLATFORM=offscreen bash "$(cat /tmp/maps-clean-launch-location)/launch-gui.sh" --demo --smoke-test`.
  Initial sandboxed downloads failed DNS; rerunning with network permission
  installed dependencies into the isolated `.venv` and reported
  `Fictional demo startup: OK` (exit 0). Then
  `QT_QPA_PLATFORM=offscreen PIP_NO_INDEX=1 bash "$(cat /tmp/maps-clean-launch-location)/launch-gui.sh" --demo --smoke-test`
  passed (exit 0), with no installation message. These checks invoked the launcher
  from outside its copied project directory.
- `QT_QPA_PLATFORM=offscreen python scripts/capture_screenshots.py` regenerated
  fourteen fictional-data screenshots. Inspected Start, expanded Advanced and
  Explore in Light and Dark. The other pages include the updated navigation.
- `python -m compileall -q desktop_gui tests scripts/capture_screenshots.py`,
  `bash -n launch-gui.sh`, and `git diff --check` passed. A Python import/argument
  parsing check with PySide6 and MCP deliberately blocked passed without running
  extraction. `git diff --exit-code -- google_maps_scraper main.py requirements.txt pyproject.toml LICENSE config .github`
  passed, confirming no changes to these preserved paths.
- Affected: desktop_gui/{app,planner_ui,demo}.py, launch-gui.sh,
  tests/test_desktop_gui.py, scripts/capture_screenshots.py, fourteen screenshot
  PNGs, README.md, GUI_README.md, CHANGELOG.md and this log. No commit, push,
  hosted automation or roadmap PDF changes/staging were requested or performed.
- Limits: startup and widgets checked with Qt offscreen on Linux, not physical
  desktop interaction, Windows/macOS, live Google extraction, paid API calls,
  actual OS-browser launching or an AI host. Browser/API checks remain mocked.

**Handoff:** Session 1 is complete. Later roadmap work (native map/radius picker,
distance-filtered pins and statistics/comparison) remains pending and requires a
new user request. Suggested next prompt: “Follow AGENTS.md. Implement Session 2
only: a native Qt map picker with clickable center, radius and circle preview,
using an offline fixture. Keep external links in the OS browser. Verify invalid
inputs and radius changes. Stop after that session.” No continuation is scheduled.

## 2026-12-04 — Session 2: offline native Qt area picker

**Human direction:** Add a native Qt map picker with clickable center, radius in
kilometres and circle preview, starting with an offline fixture. Add a provider
seam only if needed for the next milestone, preserve external OS-browser links,
verify radius changes/invalid inputs, follow AGENTS.md and stop after this session.
**AI identity:** OpenAI Codex, identified by this session's instructions as based
on GPT-6; exact deployed model identifier unavailable. The user directed the work;
implementation and verification were AI-assisted, without an independent review
or audit claim.

- Preserved the uncommitted Session 1 implementation, documentation and screenshots
  found at the start of this session. The untracked roadmap PDF remains untouched.
- Added Area picker in both normal and demo windows, using QWidget/QPainter and
  bundled, original fictional roads/park/lake geometry under the repository's MIT
  license. No browser widget, tile download, geocoder, provider, dependency or
  upstream scraper/CLI change. No provider abstraction is needed for the next
  milestone's local record filtering; the page exposes a small AreaSelection value
  and selection_changed signal for reuse.
- Left-click selects a center; arrows move it 0.25 km and Home recenters it.
  Reset restores the center and 2 km radius. Center coordinates are synthetic
  latitude/longitude around 0°, 0°; the 24 × 16 km schematic is not a real-world map.
  A spherical constant-distance ring is projected locally with equal east/north
  display scale, a north indicator and 2 km scale bar. Edge overflow is clipped
  with an explicit summary notice; resizing preserves the selected geometry.
- Radius accepts 0.1–5 km with live validation. Empty/nonnumeric/nonfinite/zero/
  negative/out-of-range input hides the ring and emits no valid selected area,
  preserving the chosen center. Correcting the value restores the preview.
  Invalid direct center/radius setters reject changes. Keyboard focus is visible.
- Picker changes do not start extraction, reload or filter business data, alter
  Start's grid radius, or dispatch external links. Existing Maps/website dispatch
  remains unchanged through the OS browser. Added no periodic data refresh.
- `QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v`:
  final run **39 tests in 64.299 seconds; 38 passed, one optional MCP SDK test
  skipped**. New checks cover clicks, ignored margin/right clicks, keyboard/bounds,
  radius changes and signals, invalid values/recovery, spherical ring distance,
  resize scale, both theme renderings, and separation from extraction/data refresh.
- The initial full-suite attempt was interrupted with exit 143 before completion.
  It also exposed an overly strict exact-equality assertion for a pixel round trip
  (residual about 9e-16 km); changed it to a floating-point tolerance. The focused
  `QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -p test_area_picker.py -v`
  then passed all seven picker tests in 0.133 seconds. The complete final run above
  supersedes that incomplete attempt and includes the subsequent center-preservation
  assertion and focus/fixture-bounds refinements.
- `QT_QPA_PLATFORM=offscreen python scripts/capture_screenshots.py`: regenerated
  sixteen screenshots using a temporary fictional database, including Area picker
  in Light and Dark; inspected both new map screenshots. Existing captures include
  the new navigation tab. PNGs contain no text/EXIF metadata chunks.
- `QT_QPA_PLATFORM=offscreen python gui.py --demo --smoke-test`: exit 0,
  `Fictional demo startup: OK`. This uses only the temporary demo database.
- `python -m compileall -q desktop_gui tests scripts/capture_screenshots.py` and
  `git diff --check` passed. Local Markdown link targets resolve. A Python CLI
  import/argument parsing check with PySide6/MCP deliberately blocked passed,
  without extraction. `git diff --exit-code -- google_maps_scraper main.py gui.py requirements.txt requirements-gui.txt pyproject.toml LICENSE config .github`
  passed, confirming those preserved paths are unchanged.
- Affected this session: desktop_gui/{area_picker,map_fixture,app}.py,
  tests/{test_area_picker,test_desktop_gui}.py, scripts/capture_screenshots.py,
  sixteen screenshot PNGs, README.md, GUI_README.md, CHANGELOG.md and this log.
  No user database, scraped data, exports, credentials or private machine paths
  were added. No staging, commit, push or hosted automation was performed.
- Limits: offline Linux/Python 3.14.10/Qt offscreen verification only, not physical
  desktop interaction or Windows/macOS. No live scraping, actual browser launch,
  API/provider call or third-party AI host verification. The fixture is fictional,
  the spherical circle is a preview, and no real map source has been selected.

**Handoff:** Session 2 is complete. Business pins, distance-filtered matching rows,
missing-coordinate handling, statistics and comparison remain pending. Suggested
next prompt: “Follow AGENTS.md. Implement Session 3 only: use fictional or authorized
local records with source information; filter by distance, deduplicate stable IDs,
show matching pins/table and a missing-coordinates count, and synchronize pin/row
selection. Test inside, boundary, outside, duplicate and missing-coordinate cases.
Stop after that session.” No continuation is scheduled.

## 2026-12-04 — Area research, source separation and optional paid Places

**Human direction:** Make location/radius selection easier; add free OpenStreetMap
viewing, business pins and descriptive area statistics/comparisons for users to
interpret. The owner clarified: keep the existing scraper as default and also
provide an easy optional paid Google Places connection. This authorizes connecting
the chosen area to extraction, superseding the earlier picker-only stopping point.
**AI identity:** OpenAI Codex, identified by these session instructions as based on
GPT-6; exact deployed model identifier unavailable. Requirements and direction are
human; implementation and checks are AI-assisted. No independent review claimed.

- Preserved the existing uncommitted Start/launcher/demo/offline-picker work and
  the untracked roadmap PDF. Added Area research with separate Businesses / map
  and Statistics / compare areas views, without replacing the old fictional picker.
- Native Qt Mercator map supports center clicks, zoom/pan, spherical radius ring,
  OSM pins and synchronized pin/row selection. Real tiles require explicit Load
  OpenStreetMap; only visible tiles are requested, at most four concurrently,
  with a seven-day disk cache under the OS cache directory and bounded memory cache.
  No embedded browser, tile prefetch or offline pack. Attribution remains visible.
- Added explicit bounded Photon city/neighborhood lookup with session caching,
  one-second UI cooldown and no typeahead. Added an explicit Overpass commercial
  feature query with bounded radius/time/response size; partial responses fail
  rather than appearing as complete counts. Queries/responses stay out of logs.
- Added analysis of the manually loaded SQLite snapshot: spherical distance with
  inclusive boundary, stable-ID deduplication, missing/invalid-coordinate and
  outside counts, exact case-insensitive comma-separated categories, density,
  mean business rating/sample size, review total and missing-value counts.
  Statistics/comparisons describe observations; no automatic opportunity,
  saturation, demand or profitability verdict. Ten comparison summaries stay in
  memory, retaining source/category/area and provider fetch time or snapshot label.
- Added GUI-only area_search adapter and runner prefix, supplying chosen center
  bounds to upstream grid planning without modifying any original scraper source.
  Preparing an area only fills Start. Starting extraction remains explicit;
  upstream viewports cover a square and can return records outside the circle.
  Ordinary CLI/grid behavior remains unchanged when no GUI area prefix is used.
  AI plans clear area mode to use their own locations. Manual/scoped refresh and
  the absence of completion-time/periodic database reload are preserved.
- Added optional Google Nearby Search (New), session-only masked key, setup link,
  optional place type, explicit paid request and visible 20-result sample limit.
  Google records never appear on the OSM map; paid responses/keys are not persisted
  or exported. Google and provider attribution accompany results. Error messages
  omit raw bodies/keys. Closing waits for provider/location workers before release.
  Demo mode disables both free/paid provider requests and extraction.
- Read the Postman API simulation skill; chose unittest checks of local request,
  response, error and GUI behavior using HTTP-boundary doubles. No Postman service,
  workspace upload or transport simulation was created or claimed. Consulted
  primary provider documentation for Nearby Search/attribution, OSM tile policy,
  Photon service/API and Overpass limits. References are linked in GUI_README.md.
- Initial focused geographic tests exposed a Mercator longitude round-trip error;
  corrected it before the complete test run. An initial CLI import check used the
  wrong argparse attribute (`cmd` rather than `command`); corrected the check and
  verified optional Qt/MCP imports remain unnecessary for CLI parsing.
- Initial complete `QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v`:
  **50 tests in 102.376 seconds; 49 passed, one optional MCP SDK test skipped**.
  Subsequent location-lookup/refresh regressions and attribution refinements are
  covered by the final full run recorded below.
- `QT_QPA_PLATFORM=offscreen python scripts/capture_screenshots.py`: regenerated
  twenty fictional-data screenshots (including both new research/statistics views).
  Inspected the final Light and Dark research/statistics images; changed the first
  crowded layout into separate business/statistics views. Demo coordinates are
  synthetic points belonging to the fictional fixture; no real provider tiles,
  personal database, scraped record or paid response enters screenshots.
- `QT_QPA_PLATFORM=offscreen python gui.py --demo --smoke-test`: exit 0,
  `Fictional demo startup: OK`. Python compilation, local README/guide/changelog
  target checks and `git diff --check` passed. CLI parsing with Qt/MCP blocked
  passed. Preserved-path diff for google_maps_scraper, main.py, gui.py, base/GUI
  requirements, pyproject.toml, LICENSE, config and .github is empty.
- Affected: desktop_gui/{area_analysis,area_search,area_workspace,geographic_map,
  map_providers,runner,app,demo}.py; tests/{test_area_research,test_desktop_gui}.py;
  scripts/capture_screenshots.py; fictional screenshot PNGs; README.md,
  GUI_README.md, CHANGELOG.md and this log. No staging, commit, push or hosted
  automation performed. Existing unrelated edits and roadmap PDF remain intact.
- Limitations: Linux/Qt offscreen only. No physical desktop, Windows/macOS, live
  scraping, live tiles/geocoding/Overpass, actual browser launch or paid Google
  request tested. Mocked tests establish local contracts, not provider availability
  or permissions. OSM coverage is selective; distinct OSM feature IDs can represent
  one real business, and way/relation centers are representative points. No feature
  guarantees complete business counts. Provider terms and ODbL remain applicable.

Final verification for this change:

- `QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v`:
  **52 tests in 106.909 seconds; 51 passed, one optional MCP SDK test skipped**.
  This run includes the final location lookup, attribution and refresh changes.
- Focused area suite: `QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -p test_area_research.py -v`:
  **12 tests passed in 0.246 seconds**. HTTP/provider boundaries remain mocked.
- All twenty screenshot PNGs contain no text/EXIF metadata chunks. Final
  `git diff --check` passed. No staging or publication was performed.

## 2026-12-04 — Remove the dummy Area picker

**Human direction:** After confirming that Area picker was the fictional offline
preview, the owner requested its removal. Area research remains the real map,
location/radius selection, business-pin and statistics workspace.
**AI identity:** OpenAI Codex, identified by this session's instructions as based
on GPT-6; exact deployed model identifier unavailable. Human direction is separate
from generated implementation; no independent review or audit claimed.

- Removed the Area picker tab/Window attribute, its native fictional road-map UI,
  map_fixture.py, obsolete picker interactions/integration tests and the two
  dedicated picker screenshots. Removed its current README/user-guide references
  and screenshot-generation entry. Preserved historical changelog/log entries.
- Moved reusable AreaSelection, radius validation and spherical ring coordinates
  into desktop_gui/area_geometry.py. Updated Area research, analysis, providers,
  geographic map, demo and tests to import the shared geometry. The separate
  fictional-data demo remains available for safe screenshots and exploration.
- Retained a geometry regression for invalid radii and spherical ground distance;
  added assertions that the dummy tab and Window attribute are absent. Kept all
  real-map/provider/analysis and original-scraper behavior unchanged.
- `QT_QPA_PLATFORM=offscreen python scripts/capture_screenshots.py`: regenerated
  eighteen screenshots with the temporary fictional database; inspected Area
  research in both Light and Dark with the dummy navigation tab absent. All
  eighteen PNGs contain no text/EXIF metadata chunks.
- `python -m compileall -q desktop_gui tests scripts/capture_screenshots.py` and
  `git diff --check` passed. README/guide/changelog local link targets resolve.
  Searches found no remaining runtime imports or current-guide references to the
  removed picker. The preserved scraper/CLI/license/dependency/config/workflow
  paths have no diff. No live services, user records or credentials were used.
- Affected: desktop_gui/{app,area_geometry,area_analysis,area_workspace,
  geographic_map,map_providers,demo}.py; removed desktop_gui/{area_picker,
  map_fixture}.py and tests/test_area_picker.py; tests/{test_area_research,
  test_desktop_gui}.py; scripts/capture_screenshots.py; screenshots; README.md,
  GUI_README.md, CHANGELOG.md and this log. Existing unrelated work and roadmap
  PDF are preserved. No staging, commit, push or hosted automation performed.
- Final `QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v`:
  **45 tests in 95.298 seconds; 44 passed, one optional MCP SDK test skipped**.
  Offline Linux/Qt checks only; no live scraping, provider calls, browser launch
  or Windows/macOS validation. Final `git diff --check` passed.

## 2026-12-04 — Simple Start map dialog and provider controls in Settings

**Human direction:** Make the flow user friendly: open a full interactive
OpenStreetMap dialog from Start, search/zoom/place a pin, adjust kilometres without
coordinate fields, and return to the existing scraper. Remove front-page OSM and
paid API controls; configure provider choices and keys in Settings. Use a small
left-side information icon with a hover tooltip for policies and attribution.
**AI identity:** OpenAI Codex, identified by this session's instructions as based
on GPT-6; exact deployed model identifier unavailable. Requirements are human;
implementation and recorded checks are AI-assisted, without an independent review.

- Added map_selection.py with a window-modal native Qt dialog opened by Start's
  Choose area on map button. Opening it loads visible OSM tiles automatically;
  this changes the earlier separate Load map step as explicitly requested.
  The dialog offers explicit location search/results, map zoom, pin and radius,
  Cancel and Use this area. No coordinate, provider, API-key or business-fetch
  fields/buttons appear there. Confirmation fills a human-readable location and
  radius on Start, without starting extraction or querying paid/OSM business APIs.
  Cancel preserves previously accepted Start state. Invalid pole/date-line areas
  cannot be confirmed. The fictional demo remains offline.
- Separated the geographic map viewport from its selected pin. Added drag-to-pan
  without moving the pin, pin dragging/click placement, mouse-wheel zoom anchored
  at the pointer, double-click zoom, +/− controls and keyboard pan/zoom/select/home.
  Search centers the map and selects the first result, with alternatives available.
  Public location lookups remain explicit, bounded/cached and outside the UI thread;
  canceled/hidden-dialog results do not change the selected pin. Dialog shutdown
  stops tile downloads; final app shutdown waits for outstanding location workers.
- Added a small lower-left information icon with hover details and a policy/privacy
  menu. Retained compact, linked, visible OpenStreetMap attribution beside it:
  the provider policy requires visible attribution and prohibits hiding it behind
  toggles. This limited departure from icon-only attribution was stated in the
  initial progress update. Reference checked:
  https://operations.osmfoundation.org/policies/tiles/ . Link colors are adapted
  to Light/Dark palettes. External links still use the OS browser.
- Reworked Area research into result/category/statistics/comparison views only.
  It uses Start's selected area, with no coordinate inputs or provider-choice or
  fetch buttons. Kept saved/scoped refresh, source-aware statistics, provider limits,
  stale-request rejection and ten in-memory comparisons. OSM/demo business pins
  can be passed into the map dialog; Google records are never plotted on OSM.
- Moved optional source selection, Google session key/type, provider setup links
  and explicit comparison-data requests into a scrollable Settings page. Saved
  source remains the default. Selecting/changing a provider or entering a key
  makes no request. Start always runs the existing scraper. Only the source choice
  may be saved as a preference; keys/responses remain in memory and keys clear on
  close. AI plans clear map mode and its Start hint before using their own locations.
- Replaced obsolete workspace-control tests with dialog interaction, source/key
  settings, cancellation, stale-results and no-front-page-provider regressions.
  Focused `QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -p test_area_research.py -v`:
  **16 tests passed in 0.163 seconds**. Initial desktop-only regression run:
  `QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -p test_desktop_gui.py -v`:
  **22 passed in 80.183 seconds** before the final dialog-routing test was added.
- `QT_QPA_PLATFORM=offscreen python scripts/capture_screenshots.py`: regenerated
  twenty fictional-data captures including both map dialog themes. Inspected Light
  and Dark dialog captures, Start and Settings. No user database, live map tiles,
  live geocoding, scraped record or paid API response is used in captures.
- `QT_QPA_PLATFORM=offscreen python gui.py --demo --smoke-test`: exit 0,
  `Fictional demo startup: OK`. `python -m compileall -q desktop_gui tests scripts/capture_screenshots.py`
  and `git diff --check` passed. Current documentation links resolve. CLI parsing
  with Qt/MCP imports deliberately blocked passed; preserved scraper/CLI/license/
  dependency/config/workflow paths have no diff.
- Affected: desktop_gui/{map_selection,geographic_map,area_workspace,planner_ui,
  app}.py; tests/{test_area_research,test_desktop_gui}.py;
  scripts/capture_screenshots.py; fictional screenshots; README.md, GUI_README.md,
  CHANGELOG.md and this log. Existing unrelated work and roadmap PDF are preserved.
  No staging, commit, push or hosted automation performed.
- Limits: Linux/Qt offscreen only. Provider contracts and browser dispatch are
  mocked; no live tiles/geocoding/Overpass, Google extraction, paid Google request,
  physical desktop, Windows/macOS or actual browser launch was validated. The
  dialog uses OSM raster tiles and Photon search, not Google Maps' full feature set.
  Scraper viewports can still return listings beyond the selected circle.

Final full verification:

- `QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v`:
  **49 tests in 92.772 seconds; 48 passed, one optional MCP SDK test skipped**.
  Includes dialog acceptance/cancellation, readable Start state, no automatic
  extraction/database reload, provider routing solely through Settings, and
  existing extraction/refresh/export/theme regressions.
- All twenty screenshot PNGs lack text/EXIF metadata chunks. Final
  `git diff --check` passed. No staging or publication performed.

## 2026-12-04 — Fix string URLs in browser dispatch

**Human direction:** Fix the reported AttributeError caused by calling scheme()
when a map/settings link reaches the browser helper as a string.
**AI identity:** OpenAI Codex, identified by this session's instructions as based
on GPT-6; exact deployed model identifier unavailable. The owner reported and
requested the fix; implementation and verification are AI-assisted.

- The new map, Settings and area-result signals emit strings, while the original
  browser helper expected QUrl. Normalize either supported input to QUrl at the
  helper boundary before checking its scheme and invoking OS dispatch. Retained
  the existing GIO/xdg-open/native Qt choices and rejection of non-web schemes.
- Added string-input checks for Linux/native dispatch and rejection, plus a GUI
  regression that emits attribution, policy-menu, Settings and area-result links
  through Window.open_url and confirms QUrl reaches the mocked browser boundary.
- `QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -p test_browser.py -v`:
  **5 tests passed in 0.013 seconds**. No actual browser was opened.
- `python -m compileall -q desktop_gui/browser.py tests/test_browser.py tests/test_desktop_gui.py`
  and `git diff --check` passed. No appearance change, so screenshots were not
  regenerated. User documentation controls/behavior are unchanged.
- Affected: desktop_gui/browser.py, tests/{test_browser,test_desktop_gui}.py,
  CHANGELOG.md and this log. Preserved existing uncommitted work, original scraper,
  CLI, private local data and roadmap PDF. No staging, commit, push or hosted
  automation performed. Checks are Linux/Qt offscreen with mocked browser dispatch;
  no physical browser launch or Windows/macOS validation is claimed.
- Final `QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v`:
  **51 tests in 106.351 seconds; 50 passed, one optional MCP SDK test skipped**.
  The map/Settings/area string-signal regression passed with all four links
  reaching the mocked native browser handler as QUrl objects. Final
  `git diff --check` passed. Actual browser launching remains untested.

## 2026-12-04 — Merge Extracted data into Explore; on-demand details dialogs

**Human direction:** Merge Extracted data into Explore, present simple controls
before advanced options, make the table occupy most of the screen, and open
record details in a dialog when the user clicks a row. This explicitly replaces
previously separate browsing pages and the inline full-width details panel.
**AI identity:** OpenAI Codex, identified by this session's instructions as based
on GPT-6; exact deployed model identifier unavailable. Human direction is separate
from generated implementation and verification; no independent review claimed.

- Replaced the two browsing/filter pipelines with desktop_gui/explore.py and one
  Explore tab over the same manually loaded models. Removed extracted_data.py,
  its navigation entry and its two dedicated screenshots. Start's fictional-demo
  action now opens Explore. Updated batch navigation and database switching to
  use the unified filter state; there are no hidden duplicate browsing models.
- Basic controls show business search, exact counted category and minimum rating.
  Advanced filters are hidden initially and expand into a scrollable sidebar:
  multiple categories/any/all, location/neighborhood, maximum rating, review count,
  contact requirements, status, batch, UTC discovery dates and column/export
  options. Collapsing retains values, with active advanced filters summarized.
  Single/multiple category controls synchronize; All categories remains available.
  Associated reviews inherit every business filter from the merged workspace,
  replacing the legacy Explore's independent review-filter interpretation.
- The table uses more than 70% of the page height in the default regression case.
  A few useful columns appear initially, with address/review text stretching into
  available space. All fields remain in details dialogs and optional column
  choices; Use all fields for this table restores full exports. Export menu keeps
  matching/selected actions together; CSV is default, with TSV/JSON/HTML available
  in advanced options. Preserved sorting, clipboard, export escaping/spreadsheet
  protection and database/history/active-output overwrite guards.
- Added details.py with business and review dialogs. Click/Enter opens the selected
  row; Ctrl/Shift selection does not open dialogs. Row activation no longer opens
  a browser automatically; Maps/website opening remains explicit. Dialog refresh
  reads only its business and associated reviews. Unchanged text is not rebuilt;
  updates preserve scrolling/cursor and defer under active copy selections. Rich
  links use explicit palette colors for legibility in Light and Dark themes.
- Removed the unused legacy FilterModel and replaced its old isolated test with
  a regression against the live Explore filters/numeric sort. Added checks for
  merged navigation/model identity, a table-first layout, collapsed/retained
  filters, business/review dialogs, Ctrl-click, keyboard activation, dialog link
  colors, review-scoped refresh, stable unchanged review documents and disabled
  Activity export. Existing combined-filter/export/selected-refresh/scroll/copy
  tests now exercise the single Explore page.
- First desktop regression command:
  `QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -p test_desktop_gui.py -v`:
  **25 tests passed in 79.535 seconds**. Initial full command:
  `QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v`:
  **52 tests in 90.702 seconds; 51 passed, one optional MCP SDK test skipped**.
  Added a final palette-color/review-refresh check after screenshot inspection;
  its focused run passed, and the final full run below supersedes these counts.
- `QT_QPA_PLATFORM=offscreen python scripts/capture_screenshots.py`: regenerated
  twenty-two captures using the temporary fictional dataset, including basic and
  advanced Explore and business details in both themes. Inspected the final Light
  and Dark table/advanced/dialog captures; corrected low-contrast default HTML
  link colors exposed by Dark inspection. Removed the obsolete data-page PNGs.
  All twenty-two PNGs lack text/EXIF metadata chunks; no user database, scraped
  data, provider requests, credentials or identifying paths enter captures.
- `QT_QPA_PLATFORM=offscreen python gui.py --demo --smoke-test`: exit 0,
  `Fictional demo startup: OK`. Python compilation and `git diff --check` passed.
  Current documentation file targets resolve; updated the old workspace-guide
  anchor to the merged Explore section. Original scraper, CLI entry points,
  dependency/config/license/workflow paths have no diff.
- Affected: desktop_gui/{app,explore,details}.py and removed extracted_data.py;
  tests/test_desktop_gui.py; scripts/capture_screenshots.py; fictional screenshots;
  README.md, GUI_README.md, CHANGELOG.md, docs/DASHBOARD_CHANGES.md and this log.
  Preserved all other ongoing work, the browser fix, area features and roadmap PDF.
  No staging, commit, push or hosted automation performed.
- Limits: Linux/Qt offscreen only. Tests use temporary databases and mock browser
  dispatch; no live extraction, external browser, paid API/provider request,
  physical desktop or Windows/macOS validation is claimed. Manual/scoped refresh,
  no periodic/completion reload, OS-browser links, optional Qt and original scraper
  behavior remain intact. Changed navigation, default columns and dialog behavior
  are explicitly authorized by the owner's merge/simplification request.

Final full verification:

- `QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v`:
  **53 tests in 108.373 seconds; 52 passed, one optional MCP SDK test skipped**.
  Includes the final palette-color, review-scoped refresh, click/Enter/Ctrl-click,
  merged filters/exports, stable scroll/copy and existing area/browser regressions.
- Final `git diff --check` passed. No staging or publication performed.

## 2026-12-04 — Local commit preparation

**Human direction:** Create a local commit for the completed GUI changes. No push
was requested. **AI identity:** OpenAI Codex, identified by this session's
instructions as based on GPT-6; exact deployed model identifier unavailable.

- Commit scope includes the simpler Start/launcher/demo, interactive map dialog,
  optional provider settings and area statistics, string-URL browser fix, merged
  Explore with details dialogs, supporting tests/docs and fictional screenshots.
  The unrelated roadmap PDF is excluded. Runtime databases, scraped records,
  exports, credentials, environment files and local agent settings are excluded.
- Confirmed Git author identity uses the existing public GitHub no-reply email.
  The complete original MIT license and original scraper/CLI/config/dependency
  paths remain unchanged. No hosted automation or remote publication is included.
- Latest behavior verification remains the full offline suite: 53 tests in
  108.373 seconds, 52 passed and one optional MCP SDK test skipped. This commit
  preparation changes only this record; no additional behavior changes or test
  rerun. Whitespace, preserved-path and current local documentation checks pass.
- Staging uses an explicit source/documentation/screenshot file list, followed by
  review of staged filenames and text before the local commit. Screenshots were
  generated with the fictional-data capture script and inspected in both themes.
- Staged review covered 49 explicitly listed paths (including deleted paths),
  added source/documentation text and 22 fictional PNGs. No identifying home paths,
  common credential patterns, unexpected email domains or PNG text/EXIF metadata
  were found. The initial staged whitespace check caught extra final blank lines
  in two new GUI modules; removed those without behavior changes and reran the
  staged check successfully. The roadmap PDF remains unstaged.

## 2026-12-04 — Encrypted API credentials, usage and local limits

**Human direction:** Save OpenAI and other API keys locally encrypted, show token
usage statistics, and provide configurable limits. This explicitly authorizes
replacing the previous session-only credential policy. **AI identity:** OpenAI
Codex, identified by this session as based on GPT-6; exact deployed model identifier
unavailable. Requirements are human-directed; implementation and checks are
AI-assisted. No independent security audit or manual authorship is claimed.

- Added a Scrypt-derived Fernet vault in Qt's application-local-data directory.
  Users explicitly create/unlock, save/replace/delete provider keys, and lock/clear
  active key fields. Passwords/derived keys are never saved. Vault writes use a
  private temporary file and atomic replacement; changed vault snapshots require
  unlocking again. Generic provider names support encrypted storage without
  implying that a new provider integration exists. Closing the app locks it.
- Added separate SQLite counters and per-provider limits, transactionally reserved
  before calls: UTC-month attempts, OpenAI input/output tokens, output cap and
  conservative byte-based input/framing/output allowances. Failures count as
  attempts; absent usage/timeouts retain allowances. Incomplete/refused replies
  still record valid returned usage. Environment keys follow the same app limits.
  Google Places counts requests; free map services and upstream scraping are not
  covered. Counters contain no keys, prompts or raw responses.
- Added scrollable Settings controls and documentation covering defaults, explicit
  key persistence, forgotten passwords, lock/environment/in-flight behavior,
  unknown reservations and the distinction between app estimates and provider
  billing controls. Added GUI-only cryptography dependency and third-party notice;
  excluded encrypted vault files from Git as private artifacts.
- Applied the Postman api-simulation skill's verification-selection guidance.
  Existing mocked HTTP boundaries suffice for the changed local accounting and
  dispatch-prevention behavior; no Postman simulation or remote workspace was
  created. No live API, scraping or browser call was performed. References checked:
  https://developers.openai.com/api/reference/resources/responses/methods/create
  and https://cryptography.io/_/downloads/en/46.0.6/pdf/ .
- Focused final command:
  `QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -p test_api_accounts.py -v`:
  **6 tests passed in 0.956 seconds**. Includes encrypted reopen/deletion,
  password/tamper rejection, private file permissions, month/provider isolation,
  concurrent budget enforcement, OpenAI returned/unknown usage and no dispatch
  after limits, Google worker blocking, and Settings save/unlock/lock.
- An initial full run exposed SQLite ResourceWarnings; added explicit connection
  closing and verified the focused suite without warnings. Updated the existing
  GUI routing assertion for the shared usage store. The final full run is recorded
  below; its result supersedes the initial exploratory run.
- `QT_QPA_PLATFORM=offscreen python scripts/capture_screenshots.py`: regenerated
  fictional captures and added Light/Dark API Settings views; inspected both.
  All screenshot PNGs lack text/EXIF metadata. No user database or actual key was
  used. `python -m compileall -q desktop_gui tests scripts/capture_screenshots.py`
  and `git diff --check` passed.
- Affected: desktop_gui/{api_accounts,api_settings,planner_ui,planning,
  area_workspace,map_providers,app}.py; tests/{test_api_accounts,test_desktop_gui}.py;
  requirements-gui.txt, .gitignore, scripts/capture_screenshots.py, fictional
  screenshots, README.md, GUI_README.md, THIRD_PARTY_NOTICES.md, CHANGELOG.md and
  this log. Original scraper/CLI/license unchanged; unrelated roadmap PDF retained.
  No staging, commit, push, hosted automation or external publication performed.
- Limits: local token allowances are estimates rather than model-specific counts
  and cannot guarantee a provider billing cap. Other apps/account usage is not
  included. Custom provider keys have storage only. Vault encryption does not
  protect keys in a compromised running process; lost passwords cannot recover
  existing keys. Verification is offline Linux/Qt; live APIs, physical browser,
  Windows/macOS and independent cryptographic review are unverified.

Final verification:

- `QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v`:
  **59 tests in 116.677 seconds; 58 passed, one optional MCP SDK test skipped**.
  No SQLite ResourceWarnings in this run. The earlier exploratory full process
  ended with exit 143 before completion; no full-suite pass is claimed for it.
- Focused six-test run covers the final redundant-lock cleanup, which has no
  behavioral effect. Final `git diff --check` passed. No changes to original
  scraper, CLI, original requirements, license or hosted workflows.

## 2026-12-04 — Merge area tools into Explore and improve filter usability

**Human direction:** Merge area searching/filtering with Explore's saved data and
remove the separate area page. Replace cramped category/neighborhood lists with
searchable dropdowns, removable tags and select all/none/inverse; add rating sliders,
calendar/time selectors and app-wide date/time display preferences; place export
format beside Export and move database information/switching into Settings.
**AI identity:** OpenAI Codex, identified by this session's instructions as based
on GPT-6; exact deployed model identifier unavailable. Human requirements are
separate from generated implementation and verification; no independent audit or
manual authorship is claimed.

- Removed the Area research navigation tab and embedded descriptive statistics /
  comparisons in Explore. The selected map circle combines with existing business
  filters and propagates to associated reviews, copied selections and exports.
  Missing/invalid coordinates and records outside the circle are excluded when
  enabled. Reset disables the circle; Start selection also sets it. Explore's map
  confirmation stays in Explore without changing Start extraction inputs, starting
  extraction or reading the database. Cancel preserves the accepted selection.
- Saved data uses the existing tables/details dialogs. Area statistics describe
  the circle plus other Explore filters, with an explicit explanation when table
  radius restriction is unchecked. Comparisons retain filter descriptions and
  source/fetch context; long descriptions use tooltips so numeric columns remain
  visible. Optional provider observations remain separate, in an internal area
  tab; provider selection never replaces saved business/review/export records.
- Added filter_widgets.py: large searchable facet popups, horizontally scrollable
  removable selection tags, full-list Select all / Select none / Invert, explicit
  unrestricted category/neighborhood actions and rating sliders synchronized with
  precise 0.1 numeric inputs. Select none deliberately matches nothing; removing
  the last tag clears the restriction. Exact case-insensitive comma-separated
  category semantics and counts are preserved.
- Added date_display.py: persistent readable date/time format choices and UTC
  presentation shared by tables, details, batch/planner history, provider fetch
  times, comparison fetch times and calendar/time filter widgets. Bounds are
  explicitly enabled, inclusive and independent of display format. Raw timestamps
  remain in storage, exports and copied raw values; relative review dates remain
  as supplied. Details still preserve unchanged content, scroll and copy selections.
- Moved current database/switching to Settings and export type beside Export.
  No original scraper/CLI change, hosted automation, periodic/completion refresh,
  embedded browser, staging, commit, push or publication. Existing unrelated
  uncommitted API-vault work and roadmap PDF are preserved.
- Initial `QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v`:
  59 tests in 141.744 seconds, four failures, one error and one optional skip.
  Corrected a Python-datetime/Qt conversion that discarded timezone information;
  use UTC epoch milliseconds instead. Updated tests for the replacement facet API
  and table space now shared with the circle controls (still over 65% of the page).
- Second full run: 65 tests in 187.540 seconds, one failure and one optional skip.
  The new slider-driven filter regression exposed a missing signal when the user
  moved the slider rather than its numeric input. Fixed its independent previous
  value tracking and added signal assertions. Focused command:
  `QT_QPA_PLATFORM=offscreen PYTHONPATH=tests python -m unittest test_desktop_gui.DesktopTests.test_area_filters_the_shared_business_review_export_snapshot test_desktop_gui.DesktopTests.test_global_date_format_updates_all_views_without_reloading_saved_data test_filter_widgets -v`:
  **5 tests passed in 1.617 seconds**. Final full result follows below.
- `QT_QPA_PLATFORM=offscreen python scripts/capture_screenshots.py`: regenerated
  fictional captures, removed the two obsolete research-page images and added
  searchable-picker and selected-tag captures. Inspected Light/Dark Explore,
  advanced/tag controls, popup, Settings and statistics; also inspected batch
  selectors. The 26 PNGs contain no text/EXIF chunks. Captures use only a temporary
  fictional database and offline map demo, with no user database or provider call.
- `QT_QPA_PLATFORM=offscreen python gui.py --demo --smoke-test`: exit 0,
  `Fictional demo startup: OK`. `python -m compileall -q desktop_gui tests scripts/capture_screenshots.py`
  and `git diff --check` passed. Preserved scraper/CLI/license/base requirements/
  config/workflow paths have no diff.
- Affected: desktop_gui/{app,explore,filter_widgets,date_display,area_workspace,
  dashboard,details,planner_ui,themes}.py; tests/{test_desktop_gui,test_filter_widgets}.py;
  scripts/capture_screenshots.py; fictional screenshots; README.md, GUI_README.md,
  CHANGELOG.md, docs/DASHBOARD_CHANGES.md and this log.
- Limits: Linux/Qt offscreen only, temporary synthetic records and mocked browser /
  provider boundaries. No live Google scraping, provider/API request, real browser
  launching, physical desktop interaction, Windows/macOS or independent review was
  validated. The separate page/control changes are explicitly user-authorized;
  manual/scoped refresh, provider separation, optional Qt and upstream behavior
  remain intact. Format settings change presentation, not raw export timestamps.

Additional final checks:

- The first post-fix full process ended with exit 143 before completion, after
  passing the new integration checks. No complete-suite pass is claimed for that
  interrupted run. Repeated the exact full-suite command with output captured via
  `tee` to obtain a completion result below.
- Original CLI argument parsing succeeded with PySide6/MCP imports deliberately
  blocked. Current README/guide/changelog/workspace-guide file targets resolve.
  Final screenshot generation includes 26 fictional PNGs, with both themes of
  selection tags and dropdowns inspected. No private data or credentials used.

Final complete verification:

- `QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v` (captured
  with `2>&1 | tee /tmp/explore-complete-tests.log`, with shell pipefail enabled):
  **65 tests in 187.150 seconds; 64 passed, one optional MCP SDK test skipped**.
  Exit 0. Includes the final slider signal correction, shared area/review/export
  filtering, map acceptance/cancellation, global UTC format/instant checks, large
  facet selection/tag/bulk interactions, and prior refresh/CLI/browser regressions.
- Final `git diff --check` passed. No staging, commit, push or hosted automation.

## 2026-12-04 — Local commit of Explore usability and API settings

**Human direction:** Create a local commit for the completed changes. No push was
requested. **AI identity:** OpenAI Codex, identified by this session as based on
GPT-6; exact deployed model identifier unavailable.

- Commit scope includes merged area/Explore filtering, searchable facets/tags and
  rating/date controls, database/date display settings, export placement, and the
  existing integrated encrypted API vault/usage-limit changes, with tests, guides
  and fictional screenshots. The unrelated roadmap PDF remains untracked.
- Latest complete offline verification: 65 tests in 187.150 seconds, 64 passed
  and one optional MCP SDK test skipped. Demo startup, compilation, whitespace,
  original CLI parsing without Qt/MCP and documentation target checks passed.
  This commit preparation changes only the record; runtime code is unchanged.
- Git author uses the configured GitHub no-reply identity. Staging uses an explicit
  source/documentation/screenshot list, followed by staged filename/text review.
  Private records, databases, exports, keys, local configuration and identifying
  machine paths are excluded. Original scraper/CLI/license and no-workflow policy
  remain intact. No push, hosted automation or external publication is included.
- Staged review covered 49 explicitly listed paths, including two deleted
  screenshots. Added-text checks found no identifying user paths, credential-like
  tokens or unexpected email domains. All 22 changed/new staged PNGs lack text/EXIF
  metadata; fictional screenshot content was inspected during implementation.
  Staged whitespace and preserved-core/license checks passed. The roadmap PDF is
  excluded. Sandbox Git metadata writes required execution outside its read-only
  Git mount; no remote operation is involved.

## 2026-12-04 — Statistics match Explore and refine browsing controls

**Human direction:** Remove rating from the top toolbar and keep it in Advanced
filters. Statistics must describe Explore's business data rather than independently
analyzing a selected area; map selection must filter business/review/export results
and statistics together. Make refresh actions icon-only with tooltips, and require
a double-click to open business details. This explicitly supersedes the previous
circle-always statistics and single-click business-dialog behavior.
**AI identity:** OpenAI Codex, identified by this session's instructions as based
on GPT-6; exact deployed model identifier unavailable. Requirements are human;
implementation and verification are AI-assisted. No independent review claimed.

- Moved minimum rating beside maximum rating in Advanced filters. Hidden minimum
  rating restrictions remain in the active-filter summary when the panel collapses.
- Statistics now receive the same final membership as Explore's business table.
  With no enabled map filter, businesses outside a remembered circle and businesses
  without coordinates contribute normally. Counts, categories, mean/sample size,
  recorded review totals and comparisons work without any map selection. Density
  requires an active circle. Enabling the circle filters saved businesses, their
  associated reviews, copies, exports and statistics together; no scrape or dataset
  reload occurs. Optional provider observations stay separate and cannot replace
  the saved-business statistics or comparison summaries.
- Added a shared summarize helper for already-filtered rows, retaining geographic
  analysis only for an enabled circle/provider results. Renamed the Explore tab to
  Statistics / comparisons. Kept explicit source/context, exact category counts,
  missing-value reporting and in-memory comparison limits.
- Replaced Explore's two refresh labels with distinct single-record/all-record
  icons, accessible action names and descriptive tooltips. Icons follow the active
  palette, including System theme changes; manual/scoped refresh behavior remains.
- Business mouse clicks select rows; double-click opens the existing dialog.
  Explicit Enter/keypad-Enter shortcuts retain keyboard access without depending
  on platform-specific single-click activation. Review click behavior is unchanged.
  Preserved multi-row selection, details scrolling/copy stability and OS links.
- Focused command:
  `QT_QPA_PLATFORM=offscreen PYTHONPATH=tests python -m unittest test_desktop_gui.DesktopTests.test_merged_explore_is_table_first_and_rows_open_details_dialogs test_desktop_gui.DesktopTests.test_area_filters_the_shared_business_review_export_snapshot -v`:
  **2 tests passed in 1.523 seconds**. Covers no single-click dialog, double-click /
  Enter, icon labels/tooltips, advanced-only rating and its collapsed summary,
  no-area statistics including ungeocoded/outside rows, mean/category/review totals,
  comparisons without a radius, map-on/off membership and provider-source isolation.
- `QT_QPA_PLATFORM=offscreen python scripts/capture_screenshots.py`: regenerated
  the 26 temporary fictional captures. Inspected Light Explore, Dark advanced
  controls and both statistics themes: the unfiltered table and statistics both
  show eight fictional records, with no top rating and readable refresh icons.
  PNG text/EXIF metadata checks passed. No user database or provider request used.
- `QT_QPA_PLATFORM=offscreen python gui.py --demo --smoke-test`: exit 0,
  `Fictional demo startup: OK`. Compilation, current local documentation targets
  and `git diff --check` passed. Final full-suite result is recorded below.
- Affected: desktop_gui/{app,area_analysis,area_workspace,explore,themes}.py;
  tests/test_desktop_gui.py; scripts/capture_screenshots.py; fictional screenshots;
  README.md, GUI_README.md, CHANGELOG.md, docs/DASHBOARD_CHANGES.md and this log.
  Original scraper, CLI, optional Qt, licenses and no-hosted-automation policy are
  preserved. Unrelated roadmap PDF remains untracked. No staging, commit or push.
- Limits: Linux/Qt offscreen with temporary synthetic databases and mocked browser /
  provider boundaries. No live scraping, provider/API request, physical desktop,
  actual browser launching, Windows/macOS or independent audit validated.

Final verification:

- `QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v` (captured
  via `2>&1 | tee /tmp/explore-refinement-tests.log`, with shell pipefail enabled):
  **65 tests in 189.322 seconds; 64 passed, one optional MCP SDK test skipped**.
  Exit 0. Includes the updated selection/activation, advanced rating, icon controls,
  exact statistics membership, source isolation, scoped refresh and prior regressions.
- Final whitespace check passed; original scraper/CLI/license/base requirements/
  configuration/workflow paths have no changes. No staging, commit or publication.

## 2026-12-04 — Remove comparisons and shorten Statistics

**Human direction:** Remove comparisons and reduce the excessive text above the
statistics table. This explicitly supersedes prior comparison controls/snapshots
and permanently visible diagnostic/explanatory paragraphs.
**AI identity:** OpenAI Codex, identified by this session's instructions as based
on GPT-6; exact deployed model identifier unavailable. Human direction is separate
from generated implementation and checks; no independent review is claimed.

- Removed comparison controls, in-memory snapshots, comparison-table rendering and
  unused filter-description serialization. Renamed the tab to Statistics.
- Statistics now shows one line containing business count, average rating, recorded
  review total and density only when a map filter is enabled. The category table
  occupies the remaining space. Rated sample size, missing-value/map-exclusion
  diagnostics and the multiple-category explanation are available on hover and
  in the summary's accessible description. Removed repeated source/scope paragraphs
  and the bottom disclaimer from the saved-statistics view.
- Preserved exact business-table membership, all filters, manual/scoped refresh,
  double-click details, provider loading, source separation and provider policy
  attribution. Provider limits/credits/status remain in the separate provider view;
  provider-loading labels now say provider data rather than comparison data.
- Focused command:
  `QT_QPA_PLATFORM=offscreen PYTHONPATH=tests python -m unittest test_desktop_gui.DesktopTests.test_area_filters_the_shared_business_review_export_snapshot test_area_research.AreaWorkspaceTests -v`:
  **4 tests passed in 0.299 seconds**. Updated obsolete comparison assertions to
  verify removed controls, compact summary/hover details and retained stale-provider
  handling and map/source separation. Final full-suite result follows below.
- `QT_QPA_PLATFORM=offscreen python scripts/capture_screenshots.py`: regenerated
  26 captures from the temporary fictional dataset. Inspected Light and Dark
  Statistics; both show a single metrics line and the full-height category table.
  PNG metadata checks passed. The user's screenshot/data was not used in fixtures
  or captures; no private database or provider request was used.
- `QT_QPA_PLATFORM=offscreen python gui.py --demo --smoke-test`: exit 0,
  `Fictional demo startup: OK`. `python -m compileall -q desktop_gui tests scripts/capture_screenshots.py`,
  local documentation targets and `git diff --check` passed.
- Affected: desktop_gui/{area_workspace,explore,planner_ui}.py;
  tests/{test_area_research,test_desktop_gui}.py; scripts/capture_screenshots.py;
  fictional screenshots; README.md, GUI_README.md, CHANGELOG.md,
  docs/DASHBOARD_CHANGES.md and this log. Preserved earlier uncommitted refinements
  and the unrelated roadmap PDF. No staging, commit, push or hosted automation.
- Limits: Linux/Qt offscreen, temporary fictional databases and mocked browser /
  provider boundaries only. No live scraping/API, browser launch, physical desktop,
  Windows/macOS or independent audit validated. Original scraper/CLI/license remain
  unchanged and Qt remains optional.

Final verification:

- `QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v` (captured
  using `2>&1 | tee /tmp/compact-statistics-tests.log`, with shell pipefail enabled):
  **65 tests in 170.801 seconds; 64 passed, one optional MCP SDK test skipped**.
  Exit 0. Final `git diff --check` passed. No staging, commit or publication.

## 2026-12-04 — Local commit of compact Statistics and browsing refinements

**Human direction:** Create a local commit; no push requested.
**AI identity:** OpenAI Codex, session identified as based on GPT-6; exact deployed
model identifier unavailable. Human direction and generated implementation remain
separately attributed.

- Scope: ratings confined to Advanced filters; statistics follow filtered business
  rows; icon-only refresh actions with tooltips; double-click business details;
  comparison removal and compact metrics/category view, plus tests, docs and
  fictional screenshots. The unrelated roadmap PDF remains untracked.
- Latest full verification: 65 tests in 170.801 seconds, 64 passed and one optional
  MCP SDK test skipped. Fictional demo startup, compilation, documentation targets,
  screenshot inspection/metadata and whitespace checks passed. Runtime code has
  not changed since that verification; only this commit record is added.
- Stage an explicit file list and inspect staged filenames/text before committing.
  Exclude private databases, scraped records, exports, credentials, local settings
  and identifying user paths. Preserve the original scraper/CLI/license and use
  the configured public GitHub no-reply author identity. No hosted automation,
  push or external publication is included.
- Staged review covered 28 explicit paths and their added text; no identifying
  user paths, credential-like tokens, unexpected email domains or private/export
  artifacts were found. All 14 changed staged PNGs lack text/EXIF metadata.
  Whitespace and preserved-core/license checks passed. The roadmap PDF is excluded.

## 2026-12-04 — Optional Explore graphs dashboard

**Human direction:** Add a professional graphs page under Explore, with multiple
chart styles; do not alter other application features.
**AI identity:** OpenAI ChatGPT, GPT-6.2.

- Added `desktop_gui/graphs.py`, `graph_chart.py`, and `graph_data.py`; the existing
  Explore workspace only gains a tab and a connection to its filtered snapshot.
  The dashboard uses read-only in-memory data and existing Qt Essentials, preserving
  the existing Statistics tab, filter and refresh behavior, scraper, CLI and license.
- Added `tests/test_graph_data.py` and a GUI regression in `tests/test_desktop_gui.py`.
  Updated `GUI_README.md`, `CHANGELOG.md` and the fictional screenshot generator.
- `python -m unittest discover -s tests -p test_graph_data.py -v`: 3 passed.
  `python -m compileall -q desktop_gui/graphs.py desktop_gui/graph_chart.py
  desktop_gui/graph_data.py desktop_gui/explore.py tests/test_graph_data.py
  tests/test_desktop_gui.py scripts/capture_screenshots.py`: exit 0.
- `QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v`: attempted;
  19 discovered entries, 12 passed, 6 import/runtime errors due to missing GUI
  dependencies, 1 optional MCP test skipped. PySide6 installation was unavailable.
  `QT_QPA_PLATFORM=offscreen python scripts/capture_screenshots.py`: blocked by
  missing PySide6. New GUI regression and Light/Dark appearance remain unverified;
  no new screenshots claimed. No live scraping, publishing or commit performed.
- Returned a source archive excluding transient bytecode and empty runtime WAL,
  and an overlay ZIP containing only changed/new source and documentation files.


## 2026-12-04 — Mobile navigation links in HTML exports

**Human direction:** Make exported locations usable on a phone to visit businesses;
asked about HTML links opening Google Maps and whether PDF is needed.
**AI identity:** OpenAI Codex, identified by the session instructions as based on
GPT-6; exact deployed model identifier unavailable. Human direction is separate
from generated implementation and verification; no independent review claimed.

- Business HTML exports now include Open Google Maps and Navigate actions using
  generated HTTPS Maps URLs. Navigation omits origin so Maps can use the phone's
  current location, uses finite/in-range coordinates excluding the upstream (0, 0)
  missing-value sentinel, and falls back to name/address. Saved Place IDs are
  included when available. CID links retain existing exact-business lookup.
- Preserve active filters, selected/sorted rows, chosen visible columns, review
  exports, explicit refresh, original scraper/CLI and optional Qt. Destination
  fields are available to link generation even when hidden; documented that links
  therefore contain destination data. No geocoding, scraping, map download, new
  dependency, direct PDF export or hosted automation. Added viewport sizing,
  horizontally scrollable tables, touch buttons and browser light/dark colors.
- Documented phone transfer/browser opening and optional browser print-to-PDF;
  PDF hyperlink retention depends on the printing tool/viewer. Maps app versus
  browser dispatch depends on phone settings. Offline lists do not contain maps
  or routing data. Official URL semantics checked against
  https://developers.google.com/maps/documentation/urls/get-started .
- `QT_QPA_PLATFORM=offscreen PYTHONPATH=tests python -m unittest test_mobile_export test_desktop_gui.DesktopTests.test_tsv_html_exports_and_page_export_formats -v`:
  **3 tests passed in 0.258 seconds**. Covers destination fallbacks/identity,
  legitimate single-zero coordinates, invalid coordinates, escaped generated links,
  hidden-column independence, review export separation and filtered GUI export.
- `QT_QPA_PLATFORM=offscreen python scripts/capture_screenshots.py`: exit 0.
  Regenerated fictional captures and inspected Light/Dark Explore; desktop controls
  are unchanged. Discarded incidental regenerated desktop PNG differences and new
  graphs captures to keep this change scoped to HTML exports. No private database
  or live provider request used. Mobile HTML visual rendering remains unverified.
- `python -m compileall -q desktop_gui/data.py desktop_gui/explore.py tests/test_mobile_export.py`
  and `git diff --check`: passed. An initial full-suite run was interrupted with
  exit 130 while still progressing; a clean complete run is recorded below.
- Affected: desktop_gui/{data,explore}.py, tests/{test_mobile_export,test_desktop_gui}.py,
  GUI_README.md, CHANGELOG.md and this log. No staging, commit or publication.
- Limits: offline Linux/Qt checks with synthetic records; no real phone, browser
  launch, navigation, live scraping, PDF viewer or Windows/macOS verification.

Final verification:

- `QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v` (output
  redirected to `/tmp/mobile-html-final-tests.log`): **71 tests in 235.270 seconds;
  70 passed, one optional MCP SDK test skipped**, exit 0. Includes the new mobile
  export tests and the existing filtered HTML GUI export check.
- Final `git diff --check` passed. Original scraper/CLI/license unchanged;
  no screenshots, private records, databases or exports added to this change.

## 2026-12-04 — Offline HTML table filters and sorting

**Human direction:** Add filtering and table sorting to HTML exports for mobile use.
**AI identity:** OpenAI Codex, identified by the session instructions as based on
GPT-6; exact deployed model identifier unavailable. Human requirements and generated
implementation/verification are separate; no independent review is claimed.

- Extracted HTML rendering into `desktop_gui/html_export.py`, embedding its CSS and
  JavaScript directly in each export. No external scripts, dependencies, live data
  fetches, server, new database writes or desktop control changes. Previous mobile
  navigation links, filtered/selected export membership and chosen columns remain.
- Added case-insensitive search of exported cells, exact individual comma-separated
  categories, per-column text filters and numeric minimum/maximum filters for rating,
  review count and coordinates. Filters combine, report matching totals, exclude
  missing numeric values when a numeric bound is active, and reject reversed ranges.
  Controls only inspect exported columns; navigation metadata is not searched.
- Added toggling column-heading sort buttons with aria-sort state and separate
  mobile Sort by/Order controls. Numeric sorting handles numbers rather than text;
  missing values stay last in either direction. Reset restores initial row order
  and clears all filters. Whole table rows move, retaining business/link identity.
- Added responsive Light/Dark colors, readable horizontally scrollable columns,
  accessible labels/status, no-match feedback, JavaScript-disabled plain-table
  fallback, and print styles that retain only matching rows. Data stays escaped
  HTML text; no scraped values are interpolated into executable JavaScript.
- Updated user guide and changelog; clarified offline local-file use, omitted-column
  limits, phone file-preview restrictions and static PDF output. No core scraper,
  CLI, license, theme preference, refresh policy or hosted automation changes.
- Added an opt-in actual Chromium DOM interaction check to `tests/test_mobile_export.py`.
  `MAPS_HTML_BROWSER_TESTS=1 python -m unittest discover -s tests -p test_mobile_export.py -v`
  (output redirected to `/tmp/html-table-browser-tests.log`): **3 tests passed in
  0.539 seconds**, including 12 browser assertions for exact categories, combined
  numeric/text filters, invalid/empty results, numeric ascending/descending sort,
  missing values last, header toggles, original-order reset and link identity.
  Chromium uses temporary fictional exports/profiles and blocks DNS resolution;
  navigation links are inspected without opening Google Maps. Opt-in browser check
  skips in the default suite so a browser is not a GUI runtime/test dependency.
- Headless Chromium initially could not create its default profile inside the
  sandbox, then hit a sandbox socket restriction with a temporary profile. The
  explicit headless browser and screenshot checks succeeded outside that sandbox;
  no real browser windows or user profile/database were used.
- `QT_QPA_PLATFORM=offscreen python scripts/capture_screenshots.py --html-export`:
  exit 0. Added this fictional-only capture mode; inspected both final 430×932
  Light/Dark HTML images after compacting mobile controls and widening columns.
  Desktop screenshots/controls are unchanged. No user records appear in captures.
- Affected: desktop_gui/{data,html_export}.py, tests/{test_mobile_export,test_desktop_gui}.py,
  scripts/capture_screenshots.py, docs/screenshots/{light,dark}-html-export.png,
  GUI_README.md, CHANGELOG.md and this log. Preserves earlier uncommitted mobile
  navigation work in desktop_gui/explore.py. No staging, commit or publication.
- Limits: headless Chromium on Linux and offline Qt checks; physical mobile devices,
  Safari/Firefox, actual navigation, Google scraping and printed PDF viewers have
  not been validated. Filtering changes only the current view, not the saved file.

Final verification:

- Initial `QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v`
  (redirected to `/tmp/html-table-full-tests.log`) ended with exit 143 before
  completion, during the existing graphs check. No complete result is claimed.
- Repeated the same command outside the sandbox (redirected to
  `/tmp/html-table-final-tests.log`): **72 tests in 259.452 seconds; 70 passed,
  two skipped** (optional MCP SDK and opt-in Chromium), exit 0.
- `MAPS_HTML_BROWSER_TESTS=1 python -m unittest discover -s tests -p test_mobile_export.py -v`
  rerun after the final layout changes (redirected to
  `/tmp/html-table-final-browser-tests.log`): **3 passed in 0.508 seconds**,
  including the Chromium interaction test skipped by default above.
- Compilation and final whitespace checks passed. Both fictional HTML screenshots
  lack text/EXIF metadata. Original scraper, main CLI entry point and full license
  have no diff. No staging, commit, push or publication performed.

## 2026-12-04 — Local commit of mobile HTML export tools

**Human direction:** Create a local commit; no push requested.
**AI identity:** OpenAI Codex, session identified as based on GPT-6; exact deployed
model identifier unavailable. Human direction and generated work are separate.

- Commit scope: mobile Open Google Maps/Navigate actions, offline exported-table
  search/category/column filters, numeric and text sorting, responsive Light/Dark
  styling, tests, user documentation and two fictional mobile HTML screenshots.
- Latest full verification remains 72 tests in 259.452 seconds, 70 passed and two
  optional skips; explicit Chromium check passed all three tests in 0.508 seconds.
  Screenshot inspection/metadata, compilation and whitespace checks passed.
  Only this commit record was added since those checks; runtime code is unchanged.
- Stage an explicit list of 11 source/documentation/test/screenshot paths and
  inspect staged filenames and text for private records, secrets, exports and
  identifying user paths. Fictional screenshot metadata must remain absent.
  Preserve the original scraper, CLI and complete license. Use the configured
  public GitHub no-reply identity. No hosted automation or push is authorized.
- Completed staged review of all 11 explicit paths and their added text; no private
  data artifacts, identifying home paths or credential-like tokens were found.
  Both staged PNGs contain only previously inspected fictional records and lack
  text/EXIF metadata. Staged whitespace and preserved-core/license/workflow checks
  passed. Local commit only; no remote operation is included.

## 2026-12-05 — Desktop installers, draft releases and application updates

**Human direction:** Add Linux/Windows installers that bundle their setup, local
release scripts with automatic versions, a shared draft for separate OS builds,
manual publishing and stable-only automatic updates by default with an opt-in
buggy development channel. Start with desktop `0.0.1-dev.1`.
**AI identity:** OpenAI Codex, identified by this session's instructions as based
on GPT-6; exact deployed model identifier unavailable. Human direction is separate
from generated implementation and verification; no independent audit is claimed.

- Added a separate desktop version, PyInstaller builder, per-user Linux
  self-extracting installer, Windows Inno Setup template and GitHub CLI release
  script. Preparation chooses new automatic/explicit versions or an existing
  draft. Platform uploads share a tag/commit, reject published releases and
  duplicate assets, and upload only an installer and its SHA-256 sidecar. Build
  provenance requires clean committed source. Publication remains manual.
- Added packaged startup checks/downloads on a background worker, stable default,
  opt-in development versions, checksum validation, and explicit approval to
  close an idle app for installation. Source checkouts use Git; demos make no
  update requests. No periodic record refresh, browser embedding or hosted CI.
- Added frozen GUI/scraper child dispatch, hidden Windows console with retained
  stdin, separate packaged data directories and replaceable Qt libraries with
  original/project/Python/dependency notices and LGPL/GPL license texts. Preserved
  source database behavior and original scraper, CLI, license and optional Qt.
- `QT_QPA_PLATFORM=offscreen .venv/bin/python -m unittest discover -s tests -p test_updates.py -v`:
  7 passed in 0.196s. Tests numeric versions, default stable filtering, excluded
  drafts/incomplete releases, valid/corrupt downloads, repository rejection,
  saved channel/automatic preferences and refusal to modify published releases.
- Initial full suite: 76 tests in 287.103s, 2 failures and 2 optional skips. The
  changed source-child working directory prevented module discovery and queued
  report execution. Restored the original source working directory. Focused
  original-child check plus the original four updater tests: 5 passed in 0.546s;
  queued-plan regression: 1 passed in 0.812s. Final complete run follows below.
- `.venv/bin/python scripts/build_desktop.py --local-only` builds the native Linux
  runtime and self-extracting installer. Initial frozen demo failed because it
  tried to create a user data directory despite an explicit fictional database;
  fixed this and isolated smoke-test settings/data in temporary directories.
  Repeated local builds passed the bundled fictional startup and CLI help checks.
- An isolated temporary HOME/XDG install/reinstall check ran the installer twice,
  preserved a fictional marker outside the app, retained `app.previous`, passed
  `--demo --smoke-test` and used `--run-scraper report` on eight fictional records.
  No live scraping or real user database was used. Binary/PYZ inspection found
  no identifying local home paths. Tar ownership/time metadata is normalized.
- `QT_QPA_PLATFORM=offscreen .venv/bin/python scripts/capture_screenshots.py`:
  exit 0. Inspected Light/Dark Settings and retained only those two changed
  fictional screenshots; discarded incidental unrelated captures. Both retained
  PNGs have no text/EXIF metadata. Compilation, shell syntax and whitespace checks
  passed. Release/build CLI help commands succeeded.
- Scope: desktop_gui/{app,planner_ui,runtime,update_ui,updates,version}.py, gui.py,
  scripts/{build_desktop,release}.py, packaging templates/licenses,
  requirements-build.txt, tests/test_updates.py, .gitignore, README.md,
  GUI_README.md, CHANGELOG.md, THIRD_PARTY_NOTICES.md, docs/RELEASING.md,
  two fictional Settings screenshots and this log.
- Limitations: native Windows build/installer, real desktop/browser dispatch,
  actual live update installation and Google scraping are unverified. The Linux
  binary was built on rolling CachyOS with glibc 2.44; older distributions are not
  verified. The optional local MCP SDK remains a separate source installation.
  Windows must be built on Windows (or a Windows VM); PyInstaller is not a
  cross-compiler. Installers are unsigned. SHA-256 checks are integrity checks,
  not independent publisher signatures. No release will be published by scripts.

Final verification before the release source commit:

- `QT_QPA_PLATFORM=offscreen .venv/bin/python -m unittest discover -s tests -v`
  (output `/tmp/maps-release-final-tests.log`): **79 tests in 272.067s, 77 passed,
  2 optional skips (MCP SDK and opt-in Chromium)**, exit 0. Includes the corrected
  original-child and queued-plan regressions and all seven new updater tests.
- `QT_QPA_PLATFORM=offscreen .venv/bin/python gui.py --demo --smoke-test`:
  exit 0, `Fictional demo startup: OK`. Local final bundle build passed fictional
  startup and CLI help. Compile checks and shell/whitespace checks passed.
- Reviewed 24 explicitly staged filenames and staged text. No collected records,
  databases, exports, credentials, local configuration, identifying user home paths
  or hosted workflows are included. Both screenshots are fictional with no
  text/EXIF metadata. Original scraper, CLI, base requirements and license have
  no changes. Use the configured public GitHub no-reply identity for the source
  commit required by the owner's requested draft release. Publishing stays manual.
