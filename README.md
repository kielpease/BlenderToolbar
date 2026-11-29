# BlenderToolbar

A customizable horizontal toolbar for Blender, hosted in a designated Text
Editor area. The approved stable prototype is **0.1.17**. Current development
is **0.1.27**, with independent floating panels, custom actions/menus, automatic top-toolbar workspace setup,
Cycles/EEVEE controls and a scene material/node browser. See the
[customization guide](docs/CUSTOMIZATION_GUIDE.md).

Target runtime: **Blender 5.2.4 LTS**. The current build was runtime-tested on
**Blender 5.2.5 LTS**, build `5f2fd03c4701`; exact 5.2.4 verification remains open.

## Install

Download [BlenderToolbar-prototype-0.1.17.zip](stable/BlenderToolbar-prototype-0.1.17.zip)
and install it through Blender Preferences > Add-ons > Install from Disk, then
enable **BlenderToolbar**. This is a traditional Python add-on ZIP, not a Blender
Extensions archive. The [stable folder](stable/) contains one approved build.
Packaging/license decisions for a broader public release remain open.

Switch an empty area to **Text Editor**, then click **Use as Toolbar** in its
header. Resize or move that area with Blender's normal workspace controls.
**Exit Toolbar Mode** restores ordinary text editing in the area. Save the
workspace in a `.blend` file, or use **File > Defaults > Save Startup File** to
make its arrangement your startup layout. Saving a startup file also saves the
current scene as the startup scene.

## Toolbar controls

Click the three-dot button or right-click the toolbar to open Setup. Add,
remove, rename and reorder buttons, and click an Action to search supported
commands. A blank Label gives a compact icon-only button. **Save Toolbar**
saves the layout independently of the installed add-on; reinstalling preserves
it. Setup edits are live; Save Toolbar persists them for the next session.
Button Background, Button Height and Font Size control the row.

**Add Separator** creates a movable divider. Give it a Label to mark a group,
or leave it blank for a plain line. Up to 32 entries are supported; groups are
labels and dividers, not collapsible containers.

Supported commands include:

- Add Cube, UV Sphere, Cylinder and Plane; Camera, rectangular Area Light and a closed rectangle curve.
- Translate, Rotate and Scale gizmos; Extrude Region, Bevel and Inset in Mesh Edit Mode.
- Undo, Redo, Rename Selected, and lock/unlock all selected-object location, rotation and scale axes.
- Convert selected objects to mesh in Object Mode, including already-mesh selections.
- Full floating Material Properties, Render Properties, and 3D Viewport windows.
- Draw Spline through the optional, already-enabled Spline Maker extension.

Rename uses one name for a single selected editable object, or Name_001,
Name_002, etc. for multiple objects. Transform locks include rotation W for quaternion/axis-angle modes. Conversion requires the active object to be part of the
editable selection and leaves unselected objects unchanged.

A button's **Popup** checkbox opens a small command launcher before running.
Floating-editor actions open full Blender editors. Development 0.1.25 opens
Setup, Materials, Render and custom menus in independent native windows with a
close X. Development 0.1.27 uses compact initial sizes on Windows and removes
the duplicate Close/Cancel footer. Setup/editors retain their Save/Apply action.
Move these windows to another screen using the title bar. Materials and
Render also link to the full Properties editors.
Full Material Properties requires an active object; the scene material browser
works independently of selection. Custom actions support validated operator
parameters and reusable custom menus.

With multiple viewports, **click or navigate in the desired viewport first**.
Commands, including Draw Spline, use the last interacted viewport in that
window. A single viewport works immediately. Targets reset after loading a
file; missing targets produce a prompt to select a viewport. No modal startup
watcher is used. The add-on never installs or enables external add-ons, and
missing Spline Maker preserves its button with an availability explanation.

## Continue development on another computer

The current toolbar preset is saved as
[presets/development-layout.json](presets/development-layout.json). It contains
button order, stable IDs, labels, icons, Popup choices, separators, color, height
and font size. Follow [Development setup](docs/DEVELOPMENT_SETUP.md) to restore
it on another computer. Blender startup workspaces and full preferences are
not committed to this repository.

The add-on reads `blender_toolbar/layout.json` inside Blender's user
configuration folder when enabled. Stable 0.1.17 uses schema **3**. Development
0.1.24 writes schema **4**, adding reusable commands and menus; versions 1, 2
and 3 migrate in memory without changing existing button fields. Installation
preserves the file; the next Save Toolbar writes version 4. Invalid or
future versions are rejected before replacing a saved layout. To downgrade to
an older add-on, restore a layout backup supported by that version. Open Blender
instances do not automatically refresh a file saved by another instance.

## Development and verification

Read [AGENTS.md](AGENTS.md), [Architecture](docs/ARCHITECTURE.md),
[API research](docs/BLENDER_API_RESEARCH.md) and [Roadmap](docs/ROADMAP.md).
The requested button, popup, separator, selection and targeting features have
scoped approval. The user also approved the
[customization design](docs/CUSTOMIZATION_DESIGN.md); unrelated architecture and
public-release decisions remain open.

Build an iteration ZIP using Python's standard library:

```powershell
python scripts/build_addon.py
```

Builds go into the ignored `dist/` folder. The script syntax-checks the package
and creates a reproducible archive containing add-on Python sources and the
declared icon artwork and notices.
Promote a build into `stable/` only after explicit approval.

Pure tests:

```powershell
python -m unittest discover -s tests -v
```

Blender runtime checks (use an installed Blender executable):

```powershell
blender --background --factory-startup --python-exit-code 1 --python tests/blender_runtime.py
```

Runtime checks use an isolated factory scene and write generated files to
`dist/`. The [roadmap](docs/ROADMAP.md) records tested behavior and remaining
coverage; see the [changelog](docs/CHANGELOG.md) for stable 0.1.17. Improved icon
clarity and consistency are a priority for the next builds.


## Development icon update - 0.1.18

The local 0.1.18 development build uses Blender artwork throughout the toolbar.
Spline uses the exact `ops.curve.pen` resource used by Spline Maker's vertical
tool button. Move, Rotate, Scale, Cube, Extrude, Sphere, Cylinder, Grid/Plane,
Bevel and Inset use Blender's installed tool assets. The other icons use a small
pinned subset of Blender's official SVG library, with source and license notices
included under `blender_toolbar/icons/assets/`.

Icons occupy 78% of the button height instead of the previous 50%. The Setup
control used a gear in 0.1.18; 0.1.23 restores the three-dot menu. The Icon
chooser shows native previews. Existing
layouts, labels, order, separators and settings are preserved; layout schema is
still 3. New named icon choices require 0.1.18; older versions reject unknown
names, while existing AUTO references remain unchanged.

The Text Editor host and GPU button layout are retained. Icons are preloaded
outside drawing, cached on the GPU on first use, and released on disable. A
missing or unfamiliar asset falls back to the prototype strokes with a Setup
explanation. Generated previews and session icon IDs are not saved in JSON.

Verified on Blender 5.2.5 LTS: seven pure tests; background lifecycle and fallback
checks; and GPU rendering for all 21 native assets at 16/28/48 pixels with dark
and light foregrounds in two windows, repeated after disable/enable. The full
interactive GPU check is `tests/blender_icons_gpu.py` (run with Blender's
`--factory-startup --python` options; it exits its disposable test process).
Check `dist/native-icon-gpu-verification.json` for `"passed": true` afterward.
Exact 5.2.4 testing and exhaustive platform/theme/DPI coverage remain open.

Stable remains the approved 0.1.17 archive. Build 0.1.18 locally with
`python scripts/build_addon.py`; the ZIP now includes the native SVG sources
and their upstream license notices as well as Python modules.

### Development hover help (0.1.19)

Hover over a toolbar button for about 0.65 seconds to see a dark, rounded help
box with the command name, description, and any required mode. Setup has help
too; separators do not. Moving away, clicking, or pressing Escape dismisses it.
The overlay does not take focus or change the last-interacted viewport. It
respects Blender's Show Tooltips setting. It is styled to match Blender help,
using supported GPU hooks rather than Blender's internal tooltip engine. The
box fits within a nearby editor region; extremely small editors may have no
room to show it. No keyboard shortcut is guessed from the action name.

Development build; stable remains 0.1.17.

### Tooltip placement fix - 0.1.20 development

Tooltip placement now avoids overlapping editor headers, tool shelves, sidebars
and floating redo panels. Text wraps within the available space. If no clear
space can hold the complete box, the tooltip stays hidden instead of appearing
behind controls. Stable remains 0.1.17.

### Close viewport tooltips - 0.1.21 development

For buttons above a 3D Viewport, help now anchors just below the button. The
same box is painted across the viewport header, tool header, sidebar, tool
shelf and HUD regions so native controls do not cover it. The toolbar and its
settings are unchanged. Other editor types retain the clear-space placement
from 0.1.20. Stable remains 0.1.17.

### Setup spacing - 0.1.22 development

The Setup dialog is wider, with aligned column headings, spaced columns and
slightly taller rows. Popup checkboxes use the column heading instead of a
repeated label. Order/remove controls and the appearance settings have more
breathing room. Existing toolbar configuration is preserved. Stable remains
0.1.17.

### Three-dot Setup menu - 0.1.23 development

The toolbar Setup button uses three vertical dots again, as requested. Its
settings dialog and hover help are unchanged. Stable remains 0.1.17.

## Development customization update - 0.1.24

- Standard cube artwork, antialiased Extrude/tool artwork and correctly sized dropdown previews.
- 40 selectable artwork choices, plus Match Action and None.
- Add Custom Action searches registered Blender operators and supports editable parameter rows.
- New Menu and Manage Custom edit reusable commands, separators and nested submenus.
- Materials browses scene materials and opens a selected, pinned Shader Editor graph.
- Render shows relevant Cycles/EEVEE controls and links to full Render Properties.
- Automatic setup creates a full-width, chrome-free top toolbar in a workspace copy.

See [usage and migration notes](docs/CUSTOMIZATION_GUIDE.md). Tested on Blender
5.2.5 LTS; stable remains 0.1.17. Save Startup File explicitly to keep a new workspace.
