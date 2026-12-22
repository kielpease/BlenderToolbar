# Consolidation validation cleared for stable integration

Material Browser primary main is repaired at 0d48167 and matches the approved published 0.1.8 payload. No 0.1.9 release is needed or requested. Previously blocked combined registration/routing, three-tool GUI, scene-reload popups and actual Space-key companion focus checks now pass on Windows Blender 5.2.5 LTS build 5f2fd03c4701 in isolated profiles. Earlier successful checks were reused; no comprehensive suite rerun was needed.

The scene-popup regression had an obsolete expectation when the RenderView provider is disabled; it now tests the explicit missing-provider message and direct bundled saved-layout compatibility separately. No production behavior was changed for that adjustment. Integrate the existing consolidation branch into main, push and fetch/SHA-verify before reporting STABLE. No version bumps, releases or repository deletions. Historical blocked/local statuses below are superseded by these results.

# Consolidation stable attempt - blocked

Owner requested #STABLE. Preserve intended consolidation changes on development branch consolidation/primary-checkouts; do not integrate them into main while Material Browser source conflicts prevent required combined workflows. Existing isolated test evidence remains valid; the latest pure suites passed. No version bump, tag, release, stable-archive replacement or repository deletion occurred. Fetch and compare the pushed development SHA before reporting SAVED; do not claim suite STABLE. Earlier uncommitted/LOCAL statements below are historical preparation notes.

Validation: 44 pure tests passed; five path/package tests reran after SVG
coverage was added. Renamer primary packaging reproduces its exact approved
0.1.18 checksum. Isolated background primary-provider and compatibility-routing
check passed without importing Render Controls. Material Browser packaging
correctly fails on existing source conflict markers; combined GUI certification
remains blocked. Current changes are uncommitted; no releases or directories
were published/deleted. See Studio Setup consolidation handoff for full evidence.

# Primary checkout consolidation - local work

No nested repositories were deleted. Packaging and GUI checks now resolve primary
checkouts through scripts/dev_paths.py and BLENDER_TOOLS_DEV_ROOT (or documented
relative layout). Build script supports --development-root. Render Controls left
the active build/test matrix; RenderView PRO owns migrated output/lifecycle tests.
Legacy saved operator IDs are routed to RenderView without importing the retired
add-on. Historical stable manifests/config snapshots remain unchanged.

Material Browser current source has pre-existing conflict markers. Its packaging
and combined companion GUI checks are blocked; do not use a nested/stale fallback.
Unique reports and scene were copied and hash-verified; see Studio Setup's
docs/agents/consolidation.md. Existing software versions and published ZIPs are
unchanged. These development changes have not been approved as a software release.

# Repository handoff

## 2026-12-22 stable toolbar 1.0.12

- Branch: `main` is the only configured development/stable branch in this checkout.
- Source release: BlenderToolbar 1.0.12, promoted on 2026-12-22.
- Stable package: `stable/BlenderToolbar-1.0.12.zip`.
- SHA-256: `053714ee2b9eb3147d910fbb2d5a050cd509a414e5c696a6172f8457183563e4`.
- Validation: 39 pure tests, background lifecycle/partial-registration regression, and fixture-only update UI/helper-process test passed on Windows Blender 5.2.5 LTS build `5f2fd03c4701`.
- Exact Blender 5.2.4, real catalog/download flow, persistent notification over an ordinary restart, and broader DPI/multi-monitor coverage remain unverified.
- BlenderStudioSetup currently publishes Toolbar 1.0.11. Its release procedure requires a versioned GitHub Release asset before updating `manifest.json`. `gh` is unavailable in the current environment. No central catalog entry or download URL has been changed; 1.0.12 is not yet available to the updater.
- Do not claim central RELEASED status until the asset is published, its downloaded checksum is verified, and the Studio Setup catalog is committed/pushed and fetched back.
- Stable shared layout and startup scene/configuration snapshots were not changed.
