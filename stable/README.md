# Stable release

Install [BlenderToolbar 1.0.12](BlenderToolbar-1.0.12.zip) through Blender
Preferences > Add-ons > Install from Disk. Enable the add-on and restart Blender.

The [release manifest](manifest.json) lists the companion builds and their
checksums. Download each companion ZIP from its private GitHub repository and
install it separately.

[Toolbar checksum](SHA256SUMS) | [Tool setup](../tools/README.md) | [Splash images](../splash/) | [Changelog](../docs/CHANGELOG.md)

Promoted on 2026-12-22. Verified on Windows with Blender 5.2.5 LTS, build
`5f2fd03c4701`. Validation includes 39 pure tests, toolbar lifecycle and partial
registration cleanup, update-check UI, a fixture-only helper process, offline
failures, and the full-width popup layout. Update checking is opt-in at startup,
manual, offline-safe, and never installs packages. Exact Blender 5.2.4, live
catalog/download flow, persistent reminder across a normal restart, and wider
DPI/multi-monitor coverage remain to be verified. The [shared config](../config/README.md)
and startup scene/workspace are unchanged. Version 1.0.11 is retained in Git history.
