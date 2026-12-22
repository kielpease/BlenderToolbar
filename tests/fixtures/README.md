# Catalog fixture

`studio_catalog_v1.json` is the published schema 1 catalog captured on 2026-12-21
from https://raw.githubusercontent.com/kielpease/BlenderStudioSetup/main/manifest.json.
Its UTF-8 BOM is intentionally retained. It contains six stable package entries.
Tests read these bytes and mutate copies to exercise failures; they never fetch
the network or download/install catalog packages. New production releases do not
require updating the fixture.
