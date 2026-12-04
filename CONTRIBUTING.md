# Contributing

This fork adds a desktop interface to the original MIT-licensed Google Maps
Scraper. Please preserve upstream attribution and review [AGENTS.md](AGENTS.md)
for the accepted behavior and privacy requirements.

## Local setup

Create and activate a Python 3.11+ virtual environment, then run:

```bash
python -m pip install -r requirements-gui.txt
python gui.py
```

The original command-line application does not require the GUI dependencies.

Tests are run locally. This fork does not use GitHub Actions; do not add hosted
automation without the repository owner's explicit request.

## Before opening a pull request

1. Keep changes focused. Explain the concrete behavior before and after the change.
2. Run the offline suite:

   ```bash
   QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v
   ```

3. Update affected user documentation, CHANGELOG.md, and the development record.
4. For UI changes, regenerate the light/dark screenshots with the fictional-data
   capture script and visually inspect them.
5. Review your diff and staged files. Do not include databases, collected records,
   local exports, proxy configuration, credentials, or identifying screenshots.
6. State which checks actually ran and which platforms or live services remain untested.

AI-assisted contributions are welcome. Disclose the tool/model when known and
separate human direction from generated code. Do not invent an exact model version.

Please report bugs with reproduction steps and a sanitized example. Remove business
contact details, credentials, full local paths, and private records from attachments.
