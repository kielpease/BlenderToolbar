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
