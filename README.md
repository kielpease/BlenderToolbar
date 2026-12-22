Development consolidation: use one primary checkout per active tool; see [tools/README.md](tools/README.md). Standalone Render Controls is retired in favor of RenderView PRO. Historical stable snapshots remain available.

# BlenderToolbar

A customizable horizontal Blender toolbar hosted in a Text Editor area.
The current stable release is **1.0.12**, promoted on **2026-12-22**.

Version **1.0.11** adds the approved RenderView frame-buffer button and includes
the temporary-window/Viewport Focus fix. The new shared layout requires 1.0.11
or newer. RenderView PRO must be installed and enabled separately. See the
[handoff](handoff.md) and [verification record](docs/WINDOW_FIX_VERIFICATION.md)
for verification details.

Verified on Windows in **Blender 5.2.5 LTS**, build `5f2fd03c4701`. Install the add-on from its ZIP.

Version **1.0.12** adds stable add-on update checks against the published
[BlenderStudioSetup catalog](https://raw.githubusercontent.com/kielpease/BlenderStudioSetup/main/manifest.json).
In BlenderToolbar preferences, enable **Check stable add-on updates at startup**
if desired (off by default). **Check for updates** is also available in preferences
and Toolbar Setup; **Versions and downloads** opens the full results. Downloads
open in your browser for manual installation. Offline use remains available.
See [update checks](docs/UPDATE_CHECKS.md) for behavior, limits, and verification.

Studio Setup catalog still lists 1.0.11 until a versioned 1.0.12 GitHub Release asset is published and the central catalog is updated. See [release handoff](docs/agents/repository-handoff.md).`n`n## Install stable

Download [BlenderToolbar-1.0.12.zip](stable/BlenderToolbar-1.0.12.zip).
Install through Preferences > Add-ons > Install from Disk and enable BlenderToolbar.
Save your work and restart Blender after upgrading. Existing toolbar layouts are
preserved. See the [stable folder](stable/README.md) for checksums and rollback notes.

The optional independent tools have separate **private** repositories and stable
ZIPs. Install/enable them separately to get the latest tool windows:

| Tool | Stable version | Private stable download |
| --- | --- | --- |
| Scene Materials | 0.1.8 | [BlenderMaterialBrowser](https://github.com/kielpease/BlenderMaterialBrowser/tree/main/stable) |
| Object Renamer | 0.1.17 | [BlenderObjectRenamer](https://github.com/kielpease/BlenderObjectRenamer/tree/main/stable) |
| Parametric Primitives | 0.1.23 | [BlenderParametricPrimitives](https://github.com/kielpease/BlenderParametricPrimitives/tree/main/stable) |

The [splash folder](splash/) contains an optional startup image.

The optional frame-buffer button opens [RenderView PRO 0.0.69](https://github.com/kielpease/RenderViewPRO/tree/main/stable).
Install and enable that extension separately; opening the viewer does not start a render.

Your existing Materials/Render/Rename buttons prefer enabled standalone tools.
Without them, the toolbar retains its earlier compatibility panels. It never
automatically installs or enables another add-on. See [tool setup](tools/README.md).

Scene Materials opens the live Shader Editor directly, with the scene list on the
right and nodes framed about 35% smaller. Render Settings supports Single/Custom/All
frames, fixed camera and underscore-separated image sequences. Its dropdown saves
the scene format; factory scenes use PNG. Renamer provides literal affixes,
starting count, number placement/separator and a scrollable preview, with one-step
Undo/Redo. Its default separator is underscore.

## Toolbar setup and controls

Switch an empty editor area to Text Editor and choose **Use as Toolbar**.
Alternatively, Preferences > BlenderToolbar > **Set Up Full-Width Top Toolbar**
creates a top strip in a workspace copy. Save the blend file or explicitly use
File > Defaults > Save Startup File to retain that workspace. Startup files also
save the current scene. Exit Toolbar Mode restores ordinary text editing.

Use the three-dot button or right-click to open Setup. Add/reorder buttons,
separators and group labels; configure appearance, reusable custom actions and
menus. **Save Toolbar** writes a separate portable layout. See the
[customization guide](docs/CUSTOMIZATION_GUIDE.md).

Built-in commands include mesh primitives, Camera, rectangular Area Light,
rectangle curves, transforms, Undo/Redo, selection rename, transform locks,
scene panels and a Spline Maker launcher. The action picker also includes native
Open and Save, Local View isolation, mesh selection modes and modifier commands.
Plane and Rectangle can be dragged along world X/Y. **Add Parametric** actions
launch the optional standalone Parametric Primitives add-on, which creates mesh
or curve geometry with editable Geometry Nodes controls.
View-dependent commands use the last viewport you interacted with. After loading
a file, they use the largest non-camera viewport until you choose another.
For a parametric box, cylinder or cone, drag the footprint, move to adjust
height and click to finish. Parametric planes and UV spheres finish on release.

## Layout portability

The current home/laptop toolbar settings, saved startup scene/workspace, and SSI splash are in
[config/](config/README.md). After pulling, import its layout in Toolbar Setup
and click **Save Toolbar**. Choose the shared splash image once on each Windows
account. Git does not automatically apply the files to a running Blender session.
The saved startup file is [config/startup/startup.blend](config/startup/startup.blend).
Follow the config instructions to back up and restore it with Blender closed.

The approved [development preset](presets/development-layout.json) is separate
from raw Blender preferences and startup workspaces, which stay local.
See [development setup](docs/DEVELOPMENT_SETUP.md) for restoration instructions.

The toolbar reads `blender_toolbar/layout.json` in Blender's user configuration
folder. Stable 1.0.11 writes schema 4; versions 1-3 migrate in memory with stable
button identities. Invalid/future versions preserve the current layout. To roll
back to 0.1.17 (schema 3), restore a compatible layout backup. Open Blender
instances do not automatically refresh files saved by another instance.

## Build and verify

Read [AGENTS.md](AGENTS.md), [architecture](docs/ARCHITECTURE.md),
[API research](docs/BLENDER_API_RESEARCH.md) and [roadmap](docs/ROADMAP.md).

```powershell
python scripts/build_addon.py
python -m unittest discover -s tests -v
python scripts/run_blender_check.py tests/blender_runtime.py --blender "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --background
python scripts/run_blender_check.py tests/blender_updates.py --blender "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
```

Builds and runtime artifacts go into ignored `dist/`. The builder checks Python
syntax and creates a deterministic archive with declared artwork/notices.
The private tools build independently; authorized checkouts can also be built
with [scripts/build_tools.py](scripts/build_tools.py). Integration tests for them
require those checkouts or their built ZIPs.

See the [changelog](docs/CHANGELOG.md) and [verification record](docs/DEVELOPMENT_SETUP.md)
for implemented behavior, actual runtime checks and remaining coverage.
