# Blender 5.2 Python API investigation

Continuation (2026-12-17): independent `wm.window_new_main` frames and deferred
workspace cleanup were tested on Blender 5.2.5 LTS. See
[ADR 0001](adr/0001-independent-tool-windows.md) and
[verification](WINDOW_FIX_VERIFICATION.md). This uses existing editor types.

This records the original Python add-on investigation. The current
[architecture proposal](ARCHITECTURE.md) uses a designated Text Editor area.
The [Space API](https://docs.blender.org/api/5.2/bpy.types.Space.html) documents
region draw handlers. The prototype still needs to verify area-specific drawing,
input handling, and restoration when loading the saved startup workspace.

Investigated 2026-11-20 using official, versioned 5.2 API references. Intended
runtime is Blender 5.2.4 LTS. No Blender binary was found on PATH during setup;
no runtime test or exact patch-version compatibility claim has been made.
Direct page fetches were unavailable through the research tool; the findings
below were checked against indexed excerpts of the linked official references.

## Supported UI boundaries

[Registration utilities](https://docs.blender.org/api/5.2/bpy.utils.html) list
registerable classes such as Header, Panel, Menu, and Operator, but not Space or
a new editor type. The architectural inference is that a standard Python add-on
must use an existing editor rather than register a completely new one. This
project will not depend on native Blender modifications.

[Header](https://docs.blender.org/api/5.2/bpy.types.Header.html) documents editor
and region targeting plus append, prepend, and remove draw hooks. These provide
a supported route for extending existing header UI; they do not promise an
independent dockable toolbar region.

[UILayout](https://docs.blender.org/api/5.2/bpy.types.UILayout.html) provides
native layout controls and panel popovers. Proposed use: a horizontal row of
configuration-driven buttons with menus/popovers. Actual width and overflow
behavior remain an implementation experiment after approval.

[WindowManager](https://docs.blender.org/api/5.2/bpy.types.WindowManager.html)
exposes popup_menu, invoke_popup, and invoke_props_dialog. A properties dialog
executes on confirmation; a popup can present properties without execution.
These APIs support the planned menu/dialog actions without a custom editor.

## Context and resource handling

The [operator quickstart](https://docs.blender.org/api/5.2/info_quickstart.html)
explains that operator poll can fail for the current area or mode. Built-in
operators therefore need explicit availability/context handling.
[Context.temp_override](https://docs.blender.org/api/5.2/bpy.types.Context.html)
supports temporary window/area/region overrides, whose members must be
consistent. The proposed dispatcher targets the originating viewport rather
than assuming header context is sufficient for every operator.

[Preview utilities](https://docs.blender.org/api/5.2/bpy.utils.previews.html)
support custom previews used through icon_value, with explicit collection
creation/removal. This is a future icon implementation option, not a current
feature or a reason to persist runtime icon IDs.

## Options for review

| Host | Assessment |
| --- | --- |
| Existing 3D Viewport header | Proposed first choice; native horizontal UI, shared limited width |
| Sidebar panel with a row | Useful for configuration; insufficient as the primary horizontal shelf |
| Popup/popover | Suitable secondary UI; transient rather than persistent toolbar |
| Custom GPU overlay | Deferred; would require custom input, hit testing, and layout |
| New editor type | Excluded from the supported Python architecture |

The original host recommendation above was a design judgment based on these APIs, not proof
that every desired shelf interaction is possible. After review, verify hooks,
region context, built-in operator invocation, menus, dialog cancellation,
scaling/overflow, multiple windows, and cleanup in the exact target binary.


## Floating editors and optional commands (2026-11-27)

The versioned [Screen operators](https://docs.blender.org/api/5.2/bpy.ops.screen.html)
and [Properties space](https://docs.blender.org/api/5.2/bpy.types.SpaceProperties.html)
are the reference contracts for duplicating an area into a new window and
choosing its Properties context. Fetching those versioned pages was unavailable
through the research tool; runtime investigation uses installed Blender 5.2.5
LTS (5f2fd03c4701). `screen.area_dupli` has no execute callback in this build;
calling it with EXEC_DEFAULT is invalid, so the implementation uses INVOKE_DEFAULT.
No compatibility claim for 5.2.4 follows from this 5.2.5 verification.

The [WindowManager API](https://docs.blender.org/api/5.2/bpy.types.WindowManager.html)
documents invoke_popup for transient operator UI. The launcher keeps execution
in actions/ and rechecks the original viewport on the command click. Missing
operator RNA raises KeyError in Blender 5.2.5; the lazy lookup handles that case.


## Last-interacted viewport and synchronous undo (0.1.17)

The versioned [KeyMapItems API](https://docs.blender.org/api/5.2/bpy.types.KeyMapItems.html)
documents `new(..., any=True, head=True)`. A pass-through View3D operator can
observe input without consuming the selection/navigation event. Blender 5.2.5
interactive checks confirmed that clicking the perspective view selected the
same area used by the subsequent Spline Maker modal invocation, even though the
Spline button was positioned above/below the camera view. Cancellation worked.

The [Object API](https://docs.blender.org/api/5.2/bpy.types.Object.html) and
[Object operators](https://docs.blender.org/api/5.2/bpy.ops.object.html) are the
references for location locks and selected-object conversion. Runtime checks
covered selected curves, selected meshes, preservation of an unselected curve,
Object/Edit Mode rejection, and multi-object rename/lock changes.

Interactive undo testing found that nested synchronous selection edits were
missing from history until explicitly recorded with
[ed.undo_push](https://docs.blender.org/api/5.2/bpy.ops.ed.html). One toolbar Undo
then restored all three prior lock flags, and Redo reapplied them. This finding
is verified on Blender 5.2.5 LTS (5f2fd03c4701), not on target 5.2.4.


## Native icon assets and GPU rendering (2026-11-28)

The installed Spline Maker WorkSpaceTool declares `bl_icon = "ops.curve.pen"`.
Blender's installed bl_ui/space_toolsystem_common.py locates tool resources via
`bpy.utils.system_resource('DATAFILES', path='icons')` and loads their `.dat`
files with `bpy.app.icons.new_triangles_from_file`. We use that resource lookup
and API for chooser previews without importing the private bl_ui helper.

The [upstream VCO reader](https://github.com/blender/blender/blob/bad613fc4c0956156bbbf44d406b576859bc228c/source/blender/blenkernel/intern/icons.cc)
provides the checked format reference: 8-byte VCO header followed by normalized
byte coordinates and per-vertex RGBA triangles. This is not a promised Python
API format; the reader validates size/header/ranges and falls back on changes.

Blender's [ImagePreview](https://docs.blender.org/api/5.2/bpy.types.ImagePreview.html)
and preview collection APIs expose SVG thumbnail pixels. In 5.2.5, a regular
Image datablock cannot decode these SVGs, but the preview loader can. The fixed,
trusted SVG subset is rasterized during icon initialization, not in a draw hook.
[GPU shaders](https://docs.blender.org/api/5.2/gpu.shader.html) provide
SMOOTH_COLOR for tool triangles and IMAGE_COLOR for tinted UI masks.
[GPU types](https://docs.blender.org/api/5.2/gpu.types.html) document GPUTexture
and its linear filtering; gpu.matrix positions the cached unit geometry.

Runtime verification used Blender 5.2.5 LTS (5f2fd03c4701). All 21 assets rendered
nontransparent output at 16, 28 and 48 pixels with dark/light foregrounds in two
windows, before and after disable/enable. Background checks cover malformed
resource fallback and partial registration cleanup. Exact 5.2.4, every operating
system/backend and all theme/DPI combinations remain unverified.

## Hover help (0.1.19)

The versioned [Space draw API](https://docs.blender.org/api/5.2/bpy.types.Space.html)
and [application timers](https://docs.blender.org/api/5.2/bpy.app.timers.html)
provide supported overlay drawing and explicit timer cleanup. The custom GPU
buttons are not UILayout buttons; this implementation draws a matching help
box rather than invoking the internal native tooltip engine. Runtime evidence
is from Blender 5.2.5 LTS, not a claim of 5.2.4 runtime compatibility.

### Overlapping regions (0.1.20)

The versioned [Region API](https://docs.blender.org/api/5.2/bpy.types.Region.html)
exposes window-relative bounds for each area region. WINDOW bounds alone do not
exclude overlapping tool headers, sidebars or HUD panels. Tooltip placement
subtracts the other visible region rectangles and includes padding for its
shadow. Hidden regions with collapsed dimensions are ignored.

### Viewport region overlay hooks (0.1.21)

The [Space draw API](https://docs.blender.org/api/5.2/bpy.types.Space.html) allows
region-specific POST_PIXEL handlers. Installed Blender 5.2.5 accepts View3D
handlers for HEADER, TOOL_HEADER, UI, TOOLS and HUD in addition to WINDOW.
Painting the same window-space help box in those regions avoids both the
menu occlusion in 0.1.19 and the larger clearance gap in 0.1.20. This does not
patch Blender internals or replace header draw methods. Other editor types
continue to use the previous placement policy.

## Customization implementation (0.1.24)

The [property API](https://docs.blender.org/api/5.2/bpy.props.html) supports
StringProperty search callbacks returning candidate/description pairs. Operator
and parameter searches use RNA without importing/enabling optional add-ons.
An Operator's built-in properties attribute must not be replaced by a string
property; the custom editor uses parameters_json. Transient operator state uses
registered hidden properties because arbitrary ID-property assignment is rejected
for these operators in installed Blender 5.2.5.

The [Node Editor API](https://docs.blender.org/api/5.2/bpy.types.SpaceNodeEditor.html)
exposes node_tree and pin. A duplicated viewport configured as ShaderNodeTree can
be pinned to a selected material graph without changing object selection or its
active material. This was verified across redraw with a different active material.

Installed 5.2.5 names EEVEE BLENDER_EEVEE, not BLENDER_EEVEE_NEXT. Compact settings
use that actual identifier and guard engine-specific property availability through RNA.
The [Screen operators](https://docs.blender.org/api/5.2/bpy.ops.screen.html) provide
area_split/area_join. Workspace activation is asynchronous; bounded timer steps
wait for activation and fresh geometry. area_move requires native area-edge hover
state and is not used. area_join reconciles the split strip rounding in the tested
default layout. Original workspace preservation, reuse and failure rollback passed.

Blender's pinned interface_icons.cc applies special scaling to geometry icons in
ordinary UI rows. Normal ImagePreview rasterization avoids that dropdown overflow.
Supersampling the tool triangles preserves thin neutral-colored Extrude edges;
image previews and textures remain owned and released by icons/.

## Native floating panel hosts (0.1.25)

The versioned [Screen operators](https://docs.blender.org/api/5.2/bpy.ops.screen.html)
expose area_dupli; [Window operators](https://docs.blender.org/api/5.2/bpy.ops.wm.html)
expose window_close. A duplicated area configured as Text Editor can host a native
invoke_props_dialog while the source window stays interactive. Its OS caption is
Text Editor, not an arbitrary panel title. Source context uses the public
[Context override API](https://docs.blender.org/api/5.2/bpy.types.Context.html).
Only explicitly supplied operator properties are forwarded to the inner invoke:
forwarding untouched enum defaults can fire update callbacks before initialization
and change the scene engine. Private window-title APIs are deliberately unused.

0.1.25 runtime checks passed on Blender 5.2.5 LTS (5f2fd03c4701): three independent
native panel windows; creation of camera, rectangular Area Light and closed poly
curve in the original viewport at the cursor; source scene mismatch rejection;
native closure preserving other windows; Escape, disable/re-enable and load
handler cleanup. Temporary screen text references require public datablock removal
with do_unlink=True after the owned window closes. Both engine panels, material
pinning/framing, nested menus, cancellation and all 43 icon assets also passed.
The 17 pure tests and baseline lifecycle/context/restoration checks passed.
Actual multiple-monitor movement and exact 5.2.4 remain unverified.

## 0.1.27 sizing and confirmation controls

The installed 5.2.5 invoke_props_dialog API always adds its confirmation row.
The versioned [call_panel API](https://docs.blender.org/api/5.2/bpy.ops.wm.html#bpy.ops.wm.call_panel)
provides keep_open, allowing a registered Panel to expose the existing RNA controls
without an automatic Cancel button. Window dimensions are read-only in bpy.
The Windows-only adapter therefore uses public
[SetWindowPos](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-setwindowpos)
after capturing exactly one new process-owned window. It preserves focus and
position. Sizing must precede popup creation; resizing an already positioned
popover can clip its controls. The bounded deferred invoke allows GHOST's size
event to finish first. No ctypes Blender struct access is used.
Exact Blender 5.2.4 and multiple-monitor/DPI combinations remain unverified.

## Independent tools (0.1.28)

The separate packages reuse the supported area duplication, keep-open Panel,
temporary Context override, Window/Scene/view-layer and RNA binding APIs already
recorded above. Each built ZIP owns its own namespaced class registry and window
runtime; no cross-package bpy class inheritance or global shared singleton is
needed. Toolbar discovery tests operator RNA registration rather than importing
or automatically enabling external packages. Independence is verified against
the built packages with BlenderToolbar absent from sys.modules. Source view-layer
identity is validated to avoid retargeting Rename after view-layer changes.

## 0.1.31 window captions and reveal arrows

Blender's supported screen_full_area operator with use_hide_panels=True sets the
editor screen's fullscreen state without fullscreening the native OS window.
The versioned screen area implementation suppresses hidden-region action zones
in this state. Ordinary POST_PIXEL drawing occurs before those action zones, so
painting the background alone cannot remove them. The global preferences.apps
visibility-toggle switch was deliberately left unchanged.

[SetWindowTextW](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-setwindowtextw)
provides the supported Windows Unicode caption API. Process/handle ownership is
checked before caption access. Other platforms retain Blender's native caption.
The source references are the versioned
[Screen operators](https://docs.blender.org/api/5.2/bpy.ops.screen.html) and
[area implementation](https://github.com/blender/blender/blob/blender-v5.2-release/source/blender/editors/screen/area.cc).
Actual runtime verification uses Blender 5.2.5; exact 5.2.4 remains unverified.

## Render Controls 0.1.2 native rendering

The [5.2 render operator](https://docs.blender.org/api/5.2/bpy.ops.render.html)
exposes animation, write_still, use_viewport and scene. Jobs invoke still renders
with an explicit scene and use_viewport=False; custom/all frames use write_still
and [RenderSettings.frame_path](https://docs.blender.org/api/5.2/bpy.types.RenderSettings.html)
for frame-numbered output. Native render_complete/render_cancel handlers signal
the main-thread timer, which waits until is_job_running('RENDER') is false before
restoring settings or launching another frame.

Installed Blender 5.2.5 uses ImageFormatSettings.media_type to distinguish image,
multilayer EXR and video; file_format choices depend on that media type. The UI
exposes both when present, and sequence validation rejects is_movie_format.
Camera-marker bindings must be cleared temporarily as well as setting scene.camera
to keep a camera choice fixed across frame changes. Actual Cycles/EEVEE tiny-render
checks, not API documentation alone, establish tested behavior. Exact 5.2.4 remains
unverified. The supported reveal-arrow preference is application-wide; the user
chose to leave it unchanged for the docked toolbar.

## Live material sidebar and frame filename separators

[SpaceNodeEditor](https://docs.blender.org/api/5.2/bpy.types.SpaceNodeEditor.html)
provides a pinned node_tree, while registered NODE_EDITOR/UI Panels and UIList
controls provide the scene list. The installed Region RNA exposes writable
active_panel_category, used after native sidebar geometry exists to choose the
Material Browser tab. Original material trees are assigned directly to the
pinned editor, preserving object selection and assignments.

Blender's [output documentation](https://docs.blender.org/manual/en/5.0/render/output/properties/output.html)
describes frame placeholders and padding. The queue inserts the selected
separator in its temporary template and delegates expansion/extension handling
to the installed RenderSettings.frame_path API. Actual runtime tests use Blender
5.2.5; exact 5.2.4 remains unverified.

## Left sidebar and graph zoom (Scene Materials 0.1.3)

The [Screen operator API](https://docs.blender.org/api/5.2/bpy.ops.screen.html)
exposes region_flip. It is invoked with the new native graph's UI region override,
after region geometry exists. The [View2D operators](https://docs.blender.org/api/5.2/bpy.ops.view2d.html)
expose zoom_out. Runtime measurement in 5.2.5 establishes zoomfacx/zoomfacy=-0.175
produces about 0.65 of the previous fit scale. Framing waits for the user's native
smooth-view duration before applying that reduction. No region memory or private
header methods are patched. Exact 5.2.4 remains unverified.
