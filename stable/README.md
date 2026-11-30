# Approved stable beta

Current build: [BlenderToolbar 0.1.38](BlenderToolbar-prototype-0.1.38.zip).
Install via Blender Preferences > Add-ons > Install from Disk, enable the
add-on, and restart Blender. The existing layout remains in the Blender profile.

[Release manifest](manifest.json) lists the approved private companion builds
and checksums. Install them separately. [Tool setup](../tools/README.md)

Targeted background and GUI checks ran on Windows with Blender 5.2.4 LTS
(build cd5dc428cce1). Broader machine and display testing is part of beta.
See [changelog](../docs/CHANGELOG.md).

Previous stable builds are available in Git history. Version 0.1.38 writes
schema 4. Keep a compatible layout backup when downgrading to schema 3 builds.
The [portable development preset](../presets/development-layout.json) is unchanged.

The current archive checksum is in [SHA256SUMS](SHA256SUMS). Keep iteration
builds in ignored dist/ and promote only approved builds.
