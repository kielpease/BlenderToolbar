# Custom actions, menus and scene panels

Development 0.1.25 was tested in Blender 5.2.5 LTS. Restart Blender after installing.
Stable remains the separate approved 0.1.17 prototype.

## Toolbar workspace

On graphical enable, BlenderToolbar reuses a full-width top toolbar if one exists.
Otherwise it makes a **copy of the current workspace**, splits top strips and joins
those into one toolbar above the other editors. Its header, footer and sidebar are
hidden. The original workspace stays available. Scene objects are not changed.

Use the three-dot menu > **Set Up Full-Width Top Toolbar** to run setup again.
The add-on preferences also contain that button and an automatic-setup checkbox.
Use Blender's **File > Defaults > Save Startup File** when you want the new workspace
to be your startup. Installation does not overwrite an existing startup file.

## Your own action button

1. Open the three-dot Setup menu and choose **Add Custom Action**.
2. Give the command a name. In **Blender Operator**, search by friendly name or
   identifier. For example, enter `mesh.primitive_cube_add`.
3. Use **Last Interacted 3D Viewport** for modeling commands. Click/navigate in that
   viewport before using the toolbar. **Current Editor** means the invoking editor;
   it does not remember arbitrary non-3D editors. The toolbar itself is a Text Editor.
4. Choose **Invoke / Interactive** for a tool or dialog, or **Execute Immediately**
   for a command that should run with the configured values.
5. Choose an icon. There are 42 selectable artwork choices, plus Match Action and None.
6. Add parameters as rows. Search for each property name, then enter a JSON value.
   For example, `size` = `0.5` and `location` = `[2, 3, 4]`. Strings and enum values
   use quotes, such as `"MESH"`; boolean values are `true` and `false`. Omit parameters
   you want Blender to supply. Advanced users can switch to a single JSON object.
7. Choose **Apply Action**. A toolbar button is added if the toolbar has room.
8. Choose **Save Toolbar** in Setup to keep the definition across launches.

Example advanced parameters for Add Cube:

```json
{"size": 0.5, "location": [2, 3, 4]}
```

RNA type/range checks and Blender's operator poll still apply. Edit-mode operations
need the correct selection and mode; unavailable add-ons are not enabled for you.
Operators with data-block pointer/collection parameters are not supported through
portable JSON. Script, console and expression-evaluation entry points are excluded.
The catalog lists installed, registered operators rather than a fixed modeling list.

For an immediate synchronous custom data edit, **Record Undo** opts into one named
undo step, matching the toolbar's nested-click behavior. Leave it off for tools,
interactive dialogs, history commands and operators that manage their own undo.
It is only available for Execute Immediately.

Use **Manage Custom > Edit** to change a reusable definition. Existing toolbar
buttons retain their IDs, order and independently edited labels. An action can be
assigned to additional buttons through the normal Action search. Remove references
from buttons and menus before deleting a custom definition.

## Your own popup menu

1. Choose **New Menu**, name it and click **Add Menu Item**.
2. Choose Command, Separator or Submenu for each row. Select an action or an
   existing `Menu: ...` entry for a submenu. The optional label overrides its title.
3. Use the arrows to reorder items and X to remove one.
4. Choose **Apply Menu**, then **Save Toolbar**. A toolbar button is added if possible.

Create child menus first, then select them in a parent. Cycles and nesting deeper
than eight levels are rejected. Each menu may hold up to 64 entries. Dismissing a
menu does not run any command. Menu commands retain the originating viewport.

## Render settings

The existing Render button opens a compact panel for **Cycles** or **EEVEE**.
It shows engine-specific sampling and supported denoising/ray-tracing controls,
plus shared resolution, frame range, output path/format and render commands.
These controls edit the actual scene. **Full Render Properties** opens the full
floating Properties editor when you need settings outside the compact panel.

## Scene materials and node graphs

The existing Materials button lists distinct materials assigned to objects in the
current scene, including materials on hidden objects. Object-use counts count an
object once even if the material occurs in several slots. Use the list filter to
search; enable **Include Materials Unused in This Scene** for all file materials.

Select a material and choose **Open Selected Material Node Graph**. It opens that
complete tree in a named, initially framed, pinned floating Shader Editor, independent of the active object's
material. Object selection and assignments are preserved. Materials with no graph
show a status instead of creating nodes automatically. Linked materials may be
read-only. **Active Object Material Properties** opens the full Properties editor
for the active object; the selected graph can be browsed without an active object.

This browser displays one selected material graph at a time. It does not merge,
copy or rearrange all scene materials into a single editable graph.

## Portable layout and upgrades

Save Toolbar writes version 4 to the Blender configuration directory:
`blender_toolbar/layout.json`. On this Blender series it is below
`%APPDATA%/Blender Foundation/Blender/5.2/config/`.

Versions 1, 2 and 3 migrate in memory while preserving existing button fields.
The installed upgrade does not rewrite the current file. The next explicit save
writes version 4 with reusable commands and menus. Older builds reject version 4;
restore a backed-up version-3 layout before downgrading. New icon names also require
an appropriate build. The local installer backs up the previous layout/preferences
under ignored dist storage; raw preferences and startup workspaces are not portable
repository presets. Keep a copy of layout.json when moving to another computer.

Exact Blender 5.2.4, additional DPI scales and every third-party operator have not
been verified. Refer to DEVELOPMENT_SETUP.md for the actual checks and limits.

## Independent panel windows (0.1.25)

Setup, Render, Materials, Rename, command launchers, custom menus and custom definition
editors open in separate native Blender windows. Drag their title bars to another
screen; use the top-right X or Escape to close one. Several panels
can remain open while you use the original Blender window. Submenus open their
own windows. Native Properties and material node graphs remain full editors.

Blender supplies the generic ?Text Editor? OS title for these panel hosts; each
panel has its own heading inside. The host uses the supported area duplication
and keep-open panel APIs, with no custom editor type or window-title patch.
Development 0.1.27 chooses a compact initial size on Windows before opening the
controls. Live panels have no Close/Cancel footer; Setup, custom editors and
Rename retain one Save/Apply/Rename action. X or Escape dismisses the window.
Settings such as render options edit the scene live; X does not revert them.

Initial sizing uses the panel type, toolbar/menu row counts and UI scale. Long
panels use Blender's popup scrolling. Manual frame resizing does not reflow the
panel. Blender enforces a minimum native window size. On other platforms the
native sizing adapter is inactive, so the duplicated editor's initial size remains.
The Windows adapter uses public process-owned frame APIs and never reads or
writes Blender's internal memory.

Commands retain the original source viewport while that workspace is active.
After a same-scene workspace switch, commands use the last interacted viewport
or the sole viewport in the new workspace. If several viewports are available,
click the one you want before using the panel. Reopen the panel after changing
scenes. The custom action editor and menu designer each allow
one instance at a time because their draft rows are shared. Panel positions are
session-only. Close panels before saving a startup workspace; the add-on does not
save their native window arrangements as portable toolbar settings.

Camera uses Blender's standard camera creation. Area Light creates a rectangular
2 ? 1 Area Light. Rectangle creates an unfilled, closed 2 ? 1 poly curve in the XY
plane. All three create at the 3D cursor, select the result, and require Object
Mode. Add them through the Action selector; the development install adds these
three buttons to the current layout if they are absent. Their default labels are
Camera, Area Light and Rectangle. Custom operator parameters can override light
and curve width/height. Toolbar labels now sit closer to their icons, centered as
one group; long labels are shortened to fit.

## 0.1.26 transform locks

The existing lock/unlock buttons now set all location, rotation and scale axis
locks for selected editable objects in Object Mode, including rotation W. Labels
and tooltips say Lock/Unlock All Transforms. Stored action and operator IDs stay
unchanged so existing layouts and menus continue working. Rotation mode and the
4D rotation display option are preserved; unselected objects are unaffected.
Stable remains 0.1.17.

## Named, clean popup frames (0.1.31)

On Windows, the title bar now identifies the tool or selected command/menu.
The underlying Text Editor is placed in Blender's fullscreen-area mode inside
its existing OS window. Header/footer/sidebar reveal arrows disappear; the OS
title bar, close X and window resizing remain available. This does not fullscreen
the operating-system window or change the source workspace. Settings controls
and their normal numeric/dropdown arrows remain usable.

Titles are kept in sync if Blender resets the native caption. Only newly captured,
process-owned popup frames are named. Normal full Properties and Shader Editor
windows remain native editors with their standard controls. Other-platform title
customization is not implemented. Save/load cleanup recognizes marked popup
screens after Blender has finished matching its native windows, so restored
session-only frames are removed without changing the saved source workspace.
