# Stable release

Current build: [BlenderToolbar 1.0.0](BlenderToolbar-1.0.0.zip).
Install via Blender Preferences > Add-ons > Install from Disk, enable the
add-on, and restart Blender. The existing layout remains in the Blender profile.

[Release manifest](manifest.json) lists the approved private companion builds
and checksums. Install them separately. [Tool setup](../tools/README.md)

Background runtime and icon rendering checks ran on Windows with Blender 5.2.5 LTS
(build 5f2fd03c4701). The custom splash is a Windows-only option.
See [changelog](../docs/CHANGELOG.md).

Previous stable builds are available in Git history. Version 1.0.0 writes
schema 4. Keep a compatible layout backup when downgrading to schema 3 builds.
The [portable development preset](../presets/development-layout.json) is unchanged.

The current archive checksum is in [SHA256SUMS](SHA256SUMS). Keep iteration
builds in ignored dist/ and promote only approved builds.
