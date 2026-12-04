# Instructions for coding agents

## Project boundaries

This is a desktop-GUI fork of https://github.com/sonagara-vashram/google-maps-scraper.
Read README.md, ATTRIBUTION.md, CHANGELOG.md, GUI_README.md, and
`docs/AI_DEVELOPMENT_LOG.md` before changing behavior.

Preserve the original scraper implementation under `google_maps_scraper/` and its
CLI entry points unless the user explicitly requests a core change. Keep GUI work
in `desktop_gui/`, `gui.py`, and supporting tests/documentation. The GUI must remain
optional; CLI-only users must not need Qt.

## Current accepted behavior

- No GitHub Actions workflows. Run verification locally. Do not add workflows or
  re-enable hosted automation unless the user explicitly requests it.

- No embedded browser. Open Maps/website links with the OS default browser.
- No periodic data refresh and no automatic reload when extraction finishes.
  Initial app/database loading is allowed; later reloads use Refresh selected or Refresh all.
- Refresh selected reads only the selected business and its reviews from SQLite.
  Refresh all reloads the complete dataset. Neither button re-scrapes Google.
- Preserve details scrolling and text selections; do not rebuild unchanged content.
- Categories are individual comma-separated names in the upstream schema. Discover
  all categories, count each business once per category, and match exact names
  case-insensitively. Keep All categories available.
- Apply the chosen category to associated reviews and filtered exports.
- Preserve System/Light/Dark themes and keep controls legible in each.

## Privacy and public artifacts

Never stage or publish local databases, scraped records, exports, credentials,
proxy settings, environment files, local agent configuration, or identifying user
paths. Do not include private information in screenshots, logs, examples, or test
fixtures. Use reserved example domains and fictional records. Generate screenshots
with `scripts/capture_screenshots.py`; never point it at a user's database.

Stage an explicit file list. Inspect both filenames and staged text before commit
or push. Ignore rules alone are not a privacy review. Do not publish JSON exports.
Preserve the complete original MIT license and credit the original author.
Do not add a person's private email to public Git history; use an approved public
identity or GitHub's no-reply identity.

## Verification

Run `QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v` after behavior
changes. Use temporary databases and mock browser dispatch; do not perform live
scraping or open browser windows as part of the test suite. When appearance changes,
regenerate and inspect both theme screenshots using fictional data.

Distinguish actual test results from configured CI or unverified platforms. Do not
claim that Google scraping or browser launching was validated by mocked tests.

## Keep the record current

For meaningful changes, update CHANGELOG.md and append an entry to
`docs/AI_DEVELOPMENT_LOG.md` with the date, scope, user-directed decisions, exact
commands/results, limitations, and affected files. Update user documentation when
controls or behavior change. Record any departure from the behavior above and the
user instruction authorizing it.

Identify AI tools accurately. The initial work used OpenAI Codex, identified by its
session as GPT-6-based; its exact deployed model identifier was unavailable.
Future agents must record their own confirmed identity and must not infer a model
version from prior entries. Attribute human direction separately from generated
implementation. Do not invent manual authorship, independent review, or audits.
