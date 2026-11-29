# Next customization build: review proposal

Status: approved by the user on 2026-11-28 and implemented in development
0.1.24. See CUSTOMIZATION_GUIDE.md and DEVELOPMENT_SETUP.md for usage and actual
verification. This does not authorize stable promotion or claim 5.2.4 testing.

## Install and workspace setup

On a fresh graphical enable, create a BlenderToolbar copy of the current
workspace. Split a narrow strip from each area touching the screen's top edge,
then join those strips into one full-width Text Editor toolbar. Hide its header
and footer. Preserve the original workspace and scene. Reuse an existing toolbar
instead of duplicating it. Provide a Setup Top Toolbar button for later use.
A bounded GUI-ready setup callback runs once; headless registration skips it.
If layout construction fails, restore the original workspace and report it.
Startup-file saving remains an explicit user operation; do not silently replace
existing startup scenes or raw preferences on another computer.

## User commands and menu definitions

Replace the fixed action-only picker with two choices: supplied commands and
registered Blender operators. Search by friendly name and operator identifier;
allow advanced entry such as mesh.primitive_cube_add. Choose Invoke or Execute,
the execution context (last interacted View3D or current editor), and editable
RNA-supported operator properties. Show poll/mode/unavailable errors clearly.
Do not support pasted Python, eval, exec or automatic add-on activation.

Version 4 stores reusable command descriptors and ordered menu definitions.
Existing v1/v2/v3 layouts migrate to equivalent supplied-command references,
preserving every button ID, icon, label, popup flag and separator. New buttons
may launch a command, a named custom menu, or a supplied settings panel. Menu
items reference commands, separators or named submenus; reject cycles and bound
nesting and item counts. Validate imports before replacing the current layout.
Downgrades reject v4 and require a saved v3 backup. Never rewrite existing user
JSON during an upgrade until the user saves a validated edited layout.

Core owns the data contract; storage owns validation/migration/atomic JSON;
actions owns RNA lookup, property validation, context/poll and execution;
preferences supplies editing adapters; UI only renders and edits that model.

## Render settings panel

Add a compact panel with an engine selector for Cycles and EEVEE, showing only
controls relevant to the selected engine. First version: device where supported,
viewport/render sampling, supported denoising controls, output size and percentage,
frame range, output format/path, and Render/Animation commands. Bind controls to
the actual scene properties; do not maintain a competing settings file. Keep
Full Render Properties available for advanced settings. Guard engine-specific
properties through RNA checks and test both engines in installed Blender 5.2.5.

## Scene materials panel

Recommended: list distinct materials assigned to objects in the current scene,
with search and object-use counts. Selecting a material opens its complete node
tree in a floating Shader Editor. Include node-free and linked/read-only cases
with clear status; do not modify object selection or assignments to browse.
Offer All File Materials as a separate filter so unused materials are visible
without conflating them with materials used in the scene. A combined editable
graph of unrelated materials is not a normal Shader Editor view; merging or
copying their graphs is outside this proposal. The user selected the scene material browser plus selected node graph.

## Icons

Keep portable icon references and expand the supported Blender icon catalog
with searchable native-sized previews. Load assets through icons/ and clean up
owned previews. Never store session IDs. The existing tool-art rasterization and
dropdown sizing repair is a bug fix and can ship independently of this proposal.
Arbitrary external image files and full icon-library redistribution need their
own path/asset policy; they are not implicitly enabled by operator customization.

## Acceptance before installation

Test v3-to-v4 migration, failed import preservation, operator property types and
unavailable operators outside and inside Blender. In Blender test menu nesting
and dismissal, undo and modal invocation, multi-viewport targeting, both engines,
scene material enumeration and graph selection, repeated enable/disable/load,
and fresh/default/split workspace setup with the original workspace preserved.
Use disposable scenes for workspace construction. Report actual version tested;
5.2.4 compatibility remains unverified. Stable promotion is a separate action.
