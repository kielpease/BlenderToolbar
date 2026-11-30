# Approved stable prototype

Current: [BlenderToolbar-prototype-0.1.31.zip](BlenderToolbar-prototype-0.1.31.zip),
promoted at the user's request on **2026-11-30**. Install through Preferences >
Add-ons > Install from Disk and enable BlenderToolbar. Save work and restart
Blender after upgrading. The existing user layout is preserved.

The latest independent Scene Materials, Render Settings and Renamer tools are
optional separate installs from their **private** repositories. Their versions,
checksums and links are recorded in [manifest.json](manifest.json); see
[tool setup](../tools/README.md). Their source and ZIPs are not in this public repo.
The toolbar alone retains the earlier bundled compatibility panels.

Tested on Windows with Blender **5.2.5 LTS** (`5f2fd03c4701`). Exact target 5.2.4
verification remains open. See [changelog](../docs/CHANGELOG.md) and
[validation](../docs/DEVELOPMENT_SETUP.md). This is an approved prototype snapshot;
broader distribution/licensing decisions remain separate.

The [0.1.17 archive](BlenderToolbar-prototype-0.1.17.zip) is retained for rollback.
0.1.31 writes layout schema 4; 0.1.17 understands schema 3. Restore a compatible
layout backup before downgrading. The approved [portable development preset](../presets/development-layout.json)
is unchanged. Raw preferences and startup workspaces remain local.

Hashes for both toolbar archives are in [SHA256SUMS](SHA256SUMS). Rebuild the
current version with `python scripts/build_addon.py --output-dir stable`.
Keep ordinary iteration builds in ignored `dist/`; stable promotions require
explicit approval. Tag `v0.1.31` identifies this source snapshot.
