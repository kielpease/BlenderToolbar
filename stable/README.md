# Approved stable beta

Current build: [BlenderToolbar 0.1.52](BlenderToolbar-prototype-0.1.52.zip).
Install via Blender Preferences > Add-ons > Install from Disk, enable the
add-on, and restart Blender. The existing layout remains in the Blender profile.

[Release manifest](manifest.json) lists the approved private companion builds
and checksums. Install them separately. [Tool setup](../tools/README.md)

Background runtime checks ran on Windows with Blender 5.2.5 LTS
(build 5f2fd03c4701). The Windows splash override still needs a live relaunch check.
See [changelog](../docs/CHANGELOG.md).

Previous stable builds are available in Git history. Version 0.1.52 writes
schema 4. Keep a compatible layout backup when downgrading to schema 3 builds.
The [portable development preset](../presets/development-layout.json) is unchanged.

The current archive checksum is in [SHA256SUMS](SHA256SUMS). Keep iteration
builds in ignored dist/ and promote only approved builds.
