# Third-party notices

## Original Google Maps Scraper

Source: https://github.com/sonagara-vashram/google-maps-scraper

Copyright (c) 2026 Sonagara Vasram. Licensed under MIT. The complete original
notice and terms are preserved in [LICENSE](LICENSE).

## GUI and runtime dependencies

The fork's additions use the same MIT license as the original project. This does
not relicense their third-party dependencies. PySide6/Qt, shiboken6, curl_cffi,
requests, cryptography, and their transitive dependencies retain the license notices distributed
with the installed packages. In particular, PySide6/Qt is distributed under its
applicable Qt commercial and open-source licensing options, rather than this
repository's MIT license. Consult the packages' bundled notices and the
[Qt for Python licensing documentation](https://doc.qt.io/qtforpython-6/licenses.html)
when distributing an application bundle.

This repository distributes Python source and locally authored SVG icons; it does
not bundle a Qt runtime, browser runtime, or third-party font package.

Google Maps and Google are trademarks of their respective owners. This fork is
not affiliated with or endorsed by Google or the upstream author. A software
license does not provide rights to third-party services, branding, or collected data.

Wider coverage uses OpenStreetMap's public Nominatim service to resolve place
names. Geocoding data © OpenStreetMap contributors, available under the Open
Database License (ODbL). See [OpenStreetMap copyright and attribution](https://www.openstreetmap.org/copyright),
the [Nominatim usage policy](https://operations.osmfoundation.org/policies/nominatim/),
and [Legal and responsible use](LEGAL.md).

The optional local planning bridge uses the official Python MCP SDK (`mcp`, v1
maintenance line), under its distributed MIT license, and its transitive
requirements. These dependencies are installed separately using
`requirements-mcp.txt`; their license notices remain with the installed packages.
No SDK/runtime distribution is bundled in this repository. Direct OpenAI planning
uses Python's standard library and does not require an OpenAI client package.

The optional GUI vault uses the `cryptography` package for Scrypt and Fernet.
It retains its distributed Apache-2.0/BSD-3-Clause licensing and bundled notices;
consult the installed distribution when packaging the application.
