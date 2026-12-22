Current development checkout policy: one primary checkout per tool. Use `scripts/dev_paths.py` and tools/README.md. Nested projects/ cloning and standalone Render Controls instructions below are historical, not active dependencies.

# Architecture proposal

Status: Text Editor host prototype underway. The remaining feature design is
awaiting review. Target: Blender 5.2.4 LTS. See [API research](BLENDER_API_RESEARCH.md).

## UI host

The approved Phase 1 direction is a horizontal toolbar hosted in a designated
Text Editor area in stock Blender. Users activate toolbar mode in that area
and can restore normal editing there. Other Text Editor areas retain their
normal behavior. Blender's Editor Type picker continues to show Text Editor.

Prototype supported drawing and input hooks for the designated area. Verify
area resizing, horizontal overflow, UI scaling, and multiple windows. Check
that input outside toolbar mode continues to reach the Text Editor.
Viewport-dependent actions need an explicit target because clicks originate
in the Text Editor host.

The prototype uses a tagged empty Text datablock as the host marker. Blender
saves the area's datablock selection with the workspace, so reopening the UI
restores toolbar mode without matching area coordinates. The marker is visible
in the Text Editor's datablock selector. Selecting it in a second area or
duplicating an area that carries it can also activate toolbar mode there.
The prototype draws one Add Cube button in the main region and intercepts
clicks within its bounds. Other events reach native input handling. Editing
the marker text disables toolbar mode.

## Modules and dependency direction

| Module | Responsibility |
| --- | --- |
| core | Canonical layout model, ordering, validation, default definitions |
| actions | Resolve action types and Blender operators; validate and invoke |
| ui | Render buttons; present menus, dialogs, and layout editing controls |
| preferences | Adapt Blender properties and user settings to core data |
| storage | JSON serialization, schema versions, migrations, file operations |
| integrations | Optional capability providers and external action adapters |
| icons | Future icon lookup and preview resource lifecycle |
| registration | Coordinate Blender resources and cleanup |

Core has no dependency on Blender. Storage depends on core. Blender-facing
modules depend on core contracts; they must not create circular imports.
Registration composes the modules. UI delegates editing to configuration
services and delegates execution to actions.

## Configuration contract to review

Use one canonical ordered layout model and a schema-versioned JSON envelope.
The following is an illustrative contract, not a shipped schema or default:

```json
{
  "schema_version": 1,
  "layout": {
    "id": "main",
    "name": "Main Toolbar",
    "buttons": [
      {
        "id": "add-cube",
        "label": "Cube",
        "icon": {"kind": "builtin", "name": "MESH_CUBE"},
        "action": {
          "kind": "operator",
          "operator": "mesh.primitive_cube_add",
          "properties": {},
          "execution": "INVOKE_DEFAULT",
          "context": "VIEW_3D_WINDOW"
        }
      }
    ]
  }
}
```

Array position defines order; IDs remain stable when labels or order change.
Add/delete/edit/reorder operate on the same model and validate before commit.
Do not keep independently mutable JSON and Blender-property copies: the proposed
core model is authoritative, with Blender properties as editing adapters.
Menus reference declarative child actions. Dialog actions reference registered
providers or an operator's invoke behavior; imported layouts cannot define Python
classes or arbitrary executable code. Exact menu/dialog fields remain for review.

Validate structural types, unique IDs, action kinds, property shapes, allowed
context policies, and bounded nesting/file size. Check operator properties
against RNA when available. Unknown future schema versions must be rejected
clearly without changing the active configuration. A missing optional provider
must preserve the saved definition and render an unavailable action.

## Action execution and context

Use Blender operator identifiers, not executable Python strings. Resolve and
check availability at runtime; evaluate poll in the intended execution context.
For viewport-dependent actions, define how the user identifies a target viewport
and how the dispatcher resolves its WINDOW region on each click. Use a
consistent temporary override where needed.
The Add Cube prototype selects a viewport in the same window by horizontal
alignment with the click and distance from the toolbar. The intended policy
is to use the last interacted viewport. The 0.1.2 startup watcher was removed
in 0.1.3 after a reported startup crash. Verify a replacement interactively
before shipping it.
Do not silently switch areas, modes, selections, or choose an unrelated window.
Disable unsupported actions with an explanation and handle poll failure again
at execution because context can change after drawing.

Preserve invoke versus execute semantics, especially for modal tools and dialogs.
Actions that require another editor need an explicit future context policy;
they are not automatically supported by a viewport toolbar. Avoid wrapping every
action in a generic undo operation; respect the called operator's behavior.

## Persistence and sharing

Propose user-wide layouts in a writable Blender user configuration location,
not in the installed add-on folder or implicitly in .blend files. Preferences
would store UI choices and the selected layout identity. Exact storage ownership
and autosave behavior need review before implementation. Blender's startup file
stores the workspace and area geometry. The add-on saves the toolbar settings
and needs a reliable way to identify and restore the designated host area after
startup or a workspace load. If the designation cannot be resolved, leave the
workspace as loaded and let the user designate a host again.

Imports should parse and validate a candidate before applying it. Default to an
explicit replace operation with confirmation when an existing layout would be
lost; merge behavior is deferred. Export portable configuration only, using
atomic file replacement. Retain the active layout on parse/write failures.
Custom icon paths must not cause automatic file loading during import; future
asset sharing needs its own portable reference and path-validation policy.

## Optional integrations and icons

The base toolbar must work without external add-ons. Integrations expose availability
and action descriptors through optional adapters. Missing/disabled providers
must not break startup or delete buttons. No hard dependency on V-Ray or
BlenderSpline; neither integration is part of v0.1.

Start with Blender's built-in icons. Future custom icons use a managed preview
collection and a fallback when an asset is missing. Free previews on unregister.

## Lifecycle and packaging

The prototype registers the host toggle and drawing hooks. Registration
installs classes before UI hooks and removes hooks
before their dependencies. Track owned callbacks, keymaps, handlers, and previews;
clean up partially completed registration and support repeated enable/disable.

The initial scaffold uses traditional bl_info metadata. Decide whether to ship
an Extensions manifest before distribution, including license, maintainer,
minimum version, and any required permissions. Do not invent license approval
or claim this scaffold is a built/validated extension. The target test version
is 5.2.4 even though metadata declares the 5.2 API baseline.

## Architecture review checklist

- Approve the Text Editor prototype scope, host restoration strategy, and
  drawing and input lifecycle.
- Approve the module boundaries and configuration identity/ordering rules.
- Settle menu/dialog descriptors and operator context/availability policies.
- Settle persistence ownership, autosave, and import replacement behavior.
- Confirm v0.1 acceptance scope and later integration/icon phases.
- Determine how to distribute and license the add-on before release packaging.

Approval permits implementation; it does not establish runtime compatibility.


## Scoped popup and Spline Maker implementation (0.1.16)

The user requested per-button popups, Spline Maker drawing, conversion to mesh,
and Materials / Render Settings on 2026-11-27, and explicitly chose the full
Properties editor in separate floating windows. This authorizes those specific
capabilities; the remaining architecture review items above remain open.

- Operator commands retain the same-window, position-based viewport target.
  A per-button `popup` flag opens a transient command launcher; dismissing it
  does not run the command. Its Run button rechecks the original viewport and
  operator poll, including mode and selection, before execution.
- Materials and Render Settings duplicate the selected viewport into a new
  Blender window and configure only that new area as Properties, on the
  MATERIAL or RENDER tab. A 3D Viewport Window action is also available. These
  windows are normal interactive Blender editors, owned and closed by Blender.
  No existing area is temporarily converted or restored, and no timers or
  persistent window references are installed by the add-on.
- Draw Spline invokes `spline_maker.draw_spline` lazily. The adapter checks for
  the registered operator, imports no extension, and never enables it. Missing
  Spline Maker preserves the button and reports the unavailable capability.
- Convert to Mesh uses `object.convert(target='MESH')` in Object Mode and the
  target viewport. It respects Blender's operator undo and selection behavior.
- Pure core validation defines layout version 2, adding the boolean `popup`.
  Version 1 migrates in memory with Popup disabled, preserving IDs and order;
  Save Toolbar atomically writes version 2. Unsupported versions and malformed
  candidates are rejected before replacing the file. Downgrading to 0.1.15
  requires restoring a version-1 backup; older builds reject version 2.
- The GPU toolbar uses portable curve/mesh/material/camera vector strokes owned
  by icons/. The command popup uses Blender's native curve icon, matching
  Spline Maker's Add menu; no extension asset or preview ID is persisted.


## Scoped grouping, selection commands, and targeting (0.1.17)

On 2026-11-27 the user requested separators/grouping, undo/redo, transform tools,
selected-object rename and translation locks, selected conversion, and repair
of Draw Spline targeting the camera view instead of the last selected viewport.
That request authorizes this scope; unrelated architecture gates remain open.

Layout version 3 adds `kind` (BUTTON or SEPARATOR) to the existing ordered
entries. A separator's optional label is a group heading. Its saved action/icon
fields remain inert, and it is never dispatched as an action. Versions 1/2
migrate to BUTTON entries without changing identities, labels, actions or order.
The maximum is 32 entries; collapsible/nested groups remain deferred.

Viewport targeting is owned by actions/viewports.py. A short pass-through
operator observes mouse clicks, wheel and trackpad/3D-mouse navigation through
a supported View3D keymap. It records only integer window/screen/area pointers.
Resolution matches the current screen and window on every click, using the sole
viewport only when unambiguous. Multiple views without a valid remembered target
require explicit viewport interaction. File-load and unregister cleanup clear
the cache. There is no modal observer, startup operator invocation, draw-based
state mutation, or startup timer. Keyboard-only navigation without a click or
tracked navigation event does not change the remembered target.

registration.py now owns explicit class ordering, header and draw hooks,
keymaps, the persistent load cleanup handler, and reverse/partial cleanup.
Selection operators own rename and lock changes. Only selected editable objects
are changed, in Object Mode. Convert delegates selected-object conversion to
Blender and rejects an active object outside the editable selection.

Undo/Redo invoke Blender history without adding a new step. Synchronous data
edits called from the toolbar's mouse handler need explicit undo recording in
Blender 5.2.5; the nested operator's UNDO flag alone did not create a step in
interactive verification. The action descriptor opts known synchronous edits
into a single named undo_push after success. Modal actions, dialogs, tool
activation, editor windows, and history commands retain their native behavior.
No blanket undo wrapper is applied to every action.


## Scoped native icon rendering (0.1.18)

On 2026-11-28 the user requested Blender's icon library, specifically the Spline
Maker vertical tool icon, and authorized implementation. Preserve the Text
Editor host, button layout and settings rather than replacing the host with a
native Header row that would alter the current sizing/placement controls.

icons/native.py owns a fixed asset registry, preview loading, GPU caches and
cleanup. Eleven tool icons are read from Blender's DATAFILES/icons resources;
Spline maps to ops.curve.pen, exactly as in the installed Spline Maker tool.
The VCO decoder is a pure, bounded format reader in icons/tool_geometry.py;
unknown headers, malformed lengths and invalid dimensions reject to a fallback.
The tool asset format is an implementation detail rather than a guaranteed
public Python contract, so missing/changed resources must not break the add-on.

Ten regular UI glyphs come from unmodified SVG sources pinned to Blender's
upstream commit bad613fc4c0956156bbbf44d406b576859bc228c. Blender's preview API
rasterizes them once; the monochrome alpha is tinted to the button foreground.
Their source attribution and upstream distribution/license texts are bundled
with the SVGs. This asset attribution does not settle broader project release
licensing or authorize promoting a new stable build.

Registration preloads CPU geometry/pixels and owns the release callback before
classes and drawing hooks. GPU shaders, batches and textures are allocated only
when a valid draw context first uses an asset, reused across windows and dropped
on disable. Draw callbacks perform no filesystem reads. UI delegates icon work
to icons/ and restores shader binding for its own background drawing.

Existing portable icon identifiers and enum numbers remain stable. New named
choices extend the icon catalog without new JSON fields; schema remains 3.
Older builds reject unknown icon names. Runtime preview IDs appear only in the
chooser's transient UI, never in saved layout configuration. Missing assets use
legacy strokes and expose the first failure in Setup.

## Scoped hover help (0.1.19)

The user requested tooltip boxes matching Blender on 2026-11-28. UI owns a
non-interactive GPU help overlay and reads canonical action descriptions. It
uses an on-demand application timer after a toolbar hover, plus pass-through
Window keymap observers for dismissal. There is no modal or startup observer.
Help is drawn wholly inside a nearby editor WINDOW region, avoiding clipping
inside the thin toolbar host. Cached identities are integer pointers, checked
against the current window/screen. File-load and reverse registration cleanup
remove pending help, timers, handlers and keymaps. No native tooltip internals
are patched, no action executes on hover, and no shortcut is fabricated.

### Tooltip occlusion repair (0.1.20)

The user reported help drawing beneath other viewport controls. Placement now
subtracts padded non-WINDOW region bounds from the target editor, then fits the
whole help box in a clear rectangle. It reads current geometry each draw, so
opening/resizing panels is reflected without configuration changes. The pure
rectangle calculations live in ui/tooltip_geometry.py. No draw-order patch or
focus-taking popup is introduced. If the complete box cannot fit, it is hidden.

### Close viewport tooltip anchoring (0.1.21)

The user reported the clear-space tooltip too far from its button. The View3D
path now places one box in window coordinates directly below the host button
and draws its intersecting portions through supported POST_PIXEL hooks in
WINDOW, HEADER, TOOL_HEADER, UI, TOOLS and HUD. Each region draws after its own
controls. This preserves the GPU toolbar and does not replace header methods,
create a popup, take focus, or alter viewport targeting. Registration owns all
extra handles and removes them in reverse order. Other editor types retain
0.1.20 clear-space placement. Region borders may still introduce a thin seam;
this is an overlay, not Blender's internal native tooltip engine.

## Approved customization scope (0.1.24)

On 2026-11-28 the user approved docs/CUSTOMIZATION_DESIGN.md and selected a
scene material list plus the selected material's full node graph. This authorizes
the specific custom-operator/menu providers, engine-aware controls and workspace
copy setup below. Unrelated providers and stable/public release decisions remain open.

Schema 4 adds commands and menus to the canonical layout. Core validates JSON
values, identifiers, references and bounded acyclic menu graphs; storage bounds
file size, migrates old layouts in memory and atomically writes explicit saves.
Preferences stores complex definitions through a JSON adapter, while actions
compiles a derived descriptor/enum cache. Stable custom IDs determine enum values.
Failed validation/compilation preserves the current preferences and action cache.
Scripts and known expression-evaluation operators are excluded. RNA validates
portable scalar/enum/vector values; poll and context are checked on every run.

UI provides operator/parameter searches, typed JSON-value rows, an advanced JSON
field, reusable definition management and ordered custom menus. It owns no custom
operator invocation policy. Submenus retain the original area identity and do not
execute anything when dismissed. JSON contains no preview IDs or executable scripts.

Materials/Render preserve their existing action IDs but now open the requested
scene panels. Full Material/Render Properties remain separate actions and panel
links. Materials discovery and pinned graph opening belong to actions/materials.py;
no selection, assignment or graph copying is needed. Scene settings are live RNA
properties rather than another settings database.

Workspace setup duplicates the current workspace and splits/joins its top strips.
A bounded application-timer sequence allows Blender to activate the duplicate and
refresh screen geometry between steps. There is no modal/perpetual startup watcher.
It reuses an existing full-width top host, hides its header/footer/sidebar, and
restores the original workspace on failure. Unregister/file-load cleanup cancels
pending jobs/timers. Saving Startup File remains explicit.

Native tool art is supersampled into managed image previews and cached textures,
so thin edges survive button-size rasterization and native enum rows do not apply
the special oversized geometry-icon UI path. Cube uses official mesh_cube.svg.
There are 10 tool assets and 31 SVG assets, including the unused legacy Setup gear
resource; the actual Setup control intentionally remains three vertical dots.

## Independent panel windows (0.1.25)

The user authorized independent native windows and Camera, rectangular Area Light
and rectangle curve commands. actions/floating.py owns source context identities,
window creation, closure and tagged temporary canvas cleanup. UI uses native
props dialogs inside duplicated Text Editor windows. Supported POST_PIXEL drawing
covers the empty canvas; no editor type, OS title or Blender internal is patched.
Commands bridge to the captured source window/scene/screen/area and reject stale
identities. Dialog completion queues closure outside its callback. Native X,
load handlers and reverse registration cleanup remove owned resources. Draft
editors are singleton per kind. Creation operators remain in actions/creation.py.
The layout schema is unchanged; two new portable icon references use pinned SVGs.

## 0.1.26 transform locks

The existing lock/unlock buttons now set all location, rotation and scale axis
locks for selected editable objects in Object Mode, including rotation W. Labels
and tooltips say Lock/Unlock All Transforms. Stored action and operator IDs stay
unchanged so existing layouts and menus continue working. Rotation mode and the
4D rotation display option are preserved; unselected objects are unaffected.
Stable remains 0.1.17.

## 0.1.27 compact panels

Replaced invoke_props_dialog with one registered keep-open Panel, rendered from
the owning operator's RNA properties. This is an ordinary Text Editor Panel,
not a new editor type. Live panels have no confirmation footer; explicit data
editors expose one Apply action routed through normal bpy.ops execution so native
poll, reporting and undo remain active. Per-window modal owners handle Escape;
all handlers end with their owned window and reverse cleanup closes windows first.

On Windows, actions/native_windows.py enumerates only the current process's HWNDs
before/after area duplication and resizes the unique newly created frame through
public Win32 APIs. UI supplies compact initial dimensions based on panel/row count
and UI scale. A bounded timer waits for GHOST to process that resize before opening
the controls, avoiding stale popup coordinates and clipping. There is one popup
per window. No memory structures, editor internals or header methods are patched.
Other platforms keep the source area's native initial size. Schema/layout bytes
are unchanged; stable remains 0.1.17.

## Approved independent-tool extraction (0.1.28)

On 2026-11-29 the user approved separating Material Browser, Render Controls and
Renamer in this repository before creating separate repositories. Each source
folder under tools/ has independent bl_info, config, UI, registration and README;
actions are separate where object/material policy is needed. Shared generic window
support has no toolbar, preferences, custom-menu or icon-library imports. The build
vendors it privately into each ZIP. Imports declare classes but do not register,
write files, load previews or change Blender state.

Each tool has stable operator/class/canvas identifiers and its own reverse cleanup.
The host captures source view-layer identity in addition to window/screen/scene/
area; changed contexts fail clearly. The packages add F3 commands and do not create
workspaces or startup configuration. No external add-on is auto-enabled.

Toolbar's optional integration resolves registered standalone operators lazily.
Existing action IDs/schema remain unchanged; missing packages use the bundled
compatibility implementations. New tool feature development belongs in tools/;
Toolbar's copies remain fallbacks for installations that do not use the packages.
This avoids requiring a separate shared-library install or removing old buttons.
After independence checks, three private GitHub repositories and separate local
checkouts were created. Public license/distribution and stable promotion remain
separate; the public parent remote has not been updated by this extraction.

The independent window launcher exposes an explicit per-tool APPLY_UNDO policy.
Only Renamer opts in: after a successful nested data edit it records one named
undo step, matching the established toolbar policy. Browsers and live settings do
not create blanket undo steps merely by opening or closing their windows.

Independent project exports preserve all tested Python payloads, bundle their
window support, and include their own build/runtime/GUI scripts and AGENTS.md.
They are initial source snapshots, not automatically synchronized checkouts of
the parent tree. The generated `projects/` directory is ignored by the parent
repository to avoid accidentally staging nested Git repositories or local builds.

## 0.1.29 scene-window dispatch after file load

Scene/editor window actions use a built-in WINDOW context, bypassing remembered
viewport resolution. The largest editor supplies frame geometry only; opening
these panels neither chooses nor records a modeling viewport. Rename uses the
existing CURRENT_EDITOR policy for the source window's selected objects. Full
Properties and new viewport windows follow the same scene-window launch policy.
The fallback material graph may originate in any valid editor; shader graphs
have no 3D Viewport requirement. Modeling actions and custom VIEW_3D commands keep
explicit remembered-target checks. No JSON schema/action-ID migration is needed.
Standalone packages require no changes.

## 0.1.30 scene creation without viewport history

The built-in Cube, UV Sphere, Cylinder, Plane, Camera, rectangular Area Light and
Rectangle Curve descriptors now use CURRENT_EDITOR. Their native execution uses
the source window's scene, view layer and 3D cursor; no viewport orientation or
remembered target is needed. Native poll/mode checks remain active, including mesh
primitive additions in Mesh Edit Mode and Object Mode guards on camera/light/curve
creation. Creation popups retain the same source-editor bridge. View-dependent
gizmos, drawing/modal tools and custom VIEW_3D commands keep their explicit target
policy. Action IDs and the portable layout schema are unchanged.

## 0.1.31 popup titles and editor chrome

Windows titles are set through public SetWindowTextW on uniquely captured,
process-owned HWNDs. The maintenance timer repairs captions only while the frame
still contains its owned canvas. Commands/menus use their actual choice labels.
The Text Editor's public screen_full_area(use_hide_panels=True) mode suppresses
hidden-region reveal action zones inside the child frame; source workspace and
global preferences are not changed. OS frame controls remain available.

Fullscreen areas can be serialized with new editor identities. Both host runtimes
mark their own screen and canvas, then defer post-load recovery until Blender
finishes native window matching. Only marked, single-editor tool frames are adopted
for closure; ordinary source windows are preserved. Cleanup does not quit the last
application window. Enable-time recovery handles a previously saved popup screen.
No Blender structs, internal draw functions or built-in headers are patched.

## Render Controls 0.1.2 frame jobs

The user requested a large render launcher, current/custom/all frame selection,
explicit locked render camera and a future V-Ray option. This authorizes the
independent Render Controls extension; no toolbar schema or compatibility-panel
change is needed. frames.py owns pure, bounded frame parsing. rendering.py owns
scene-backed settings, validation, native invocation and sequential job policy.
The UI renders settings without mutating them in draw.

A main-thread timer launches one native still render at a time and waits for the
render job to finish. Render handlers only record completion/cancellation flags.
The chosen camera is snapshotted; timeline camera bindings are temporarily cleared
so native marker switching cannot change it. Cleanup restores frame/subframe,
scene camera, marker bindings and filepath, dropping pending work. Scene properties
store mode/list/camera with the file. No evaluated scripts, arbitrary providers or
third-party imports are introduced. V-Ray remains proposed optional integration.

The user chose to retain docked toolbar reveal arrows rather than change the
application-wide visibility-toggle preference. Popup chrome stays as in 0.1.31.

## Object Renamer 0.1.2

The user's requested affixes, starting count and vertical selected-object list
are implemented in the independent Renamer. naming.py owns pure formatting;
actions.py owns editable selection, ordering and execution. The native UIList
uses transient ID strings and original names, not datablock pointer properties
(which Blender rejects inside an operator CollectionProperty). These session
identities are never written into portable layouts. Draw computes visible
proposed names without mutating state. Invoke/Refresh snapshot the selection;
Apply rejects changed identities/names/order until refreshed. Existing operator
IDs, toolbar schema and explicit one-step undo policy remain unchanged.

## Object Renamer 0.1.3 number placement

The requested number-position and separator choices extend the existing naming
formatter and operator RNA; no portable toolbar schema change is needed. Preview
and Apply use the same explicit arguments. Default After Suffix plus Dot produces
LeroyBadBrown.001; Before Suffix plus Underscore preserves the earlier style.
Affix capitalization remains literal. Single-object numbering remains opt-in.

## Separator defaults and live scene-material switching

The user chose underscore as the Renamer default and requested a scene-saved
render separator/output format. The render queue snapshots a validated filename
template owned by output.py; only temporary render paths change during a job.
Native scene image settings remain authoritative, with explicit Use PNG action.
No toolbar schema or startup-file change is required.

The user selected a live scene list beside a Shader Editor rather than an
all-graphs overview. The existing graph action now exposes a native Node Editor
sidebar. A per-Screen PropertyGroup holds the refreshable material-list cache
and active index, keeping independent native graph windows separate. Actions
own discovery, tree selection/pinning, framing and history identity repair.
Draw reads cached entries; it neither scans materials nor mutates scene data.
Object selection and active material assignments remain unchanged. Only one
original material tree is edited per native editor; the tool makes no copies.

## Direct Scene Materials and Render Settings cleanup

The user requested direct native graph editing, a left scene list and a 30-40%
wider default node view. blender_material_browser.open keeps its stable operator
ID but now chooses an existing material and opens the owned native Shader Editor
directly. It never enables nodes or creates material datablocks merely to open a
scene. Empty scenes receive an empty graph/list. The supported region_flip operator
changes only the new graph window's UI region. Bounded framing waits for geometry
and smooth-view completion, fits the graph and applies a calibrated 35% zoom
reduction. Selection, graph data and source workspace remain unchanged.

The Render Settings label and removed PNG shortcut affect presentation only.
Native scene image settings remain authoritative: factory scenes use PNG, while
existing blend files preserve their format. No handler overwrites a user's chosen
format on each panel opening. Renamer is unchanged.

## Publication boundary (stable promotion, 2026-11-30)

Independent tool source is now canonical in its private repository checkout,
not the ignored local extraction copies under tools/. The public tools/README.md
contains setup/download links only. scripts/build_tools.py builds authorized
private checkouts without importing their Blender packages. The public stable
folder contains toolbar ZIPs and a manifest referencing private tool releases;
the private tool repos each contain their own approved stable ZIP/checksum.

## Shared home/laptop config snapshot (2026-12-02)

The user explicitly requested a repo folder for the copied home config and
SSI_Splash logo. config/ contains only the canonical toolbar JSON and supplied
PNG, plus instructions and an allowlist. Blender preferences, startup blend
files, bookmarks, histories and machine-specific splash paths remain local.
Existing Import/Export Layout and Choose Startup Splash actions apply the
snapshot; there is no new settings service or automatic filesystem watcher.

## Approved RenderView frame-buffer action (2026-12-17)

The user approved the teapot inside a square with a cyan opening arrow and
requested toolbar integration. The bundled SVG uses the existing icon resource
lifecycle, retaining its accent while receiving the configured foreground tint.
The built-in OPEN_RENDERVIEW action resolves renderview_pro.open lazily and uses
the invoking window's context. It neither imports nor enables the optional add-on
and does not start a render. Missing operators produce an availability message.
The shared layout adds a button after Render Settings; installed personal layouts
are retained and can add the action through Setup or import the shared snapshot.

## Approved stable catalog notifications (2026-12-21)

The user requested lightweight stable update checks against BlenderStudioSetup's
published catalog. This authorizes catalog discovery and manual download links;
installation, enabling, disabling, and stable promotion remain separate actions.

`core/update_catalog.py` validates the consumed schema and computes numeric
version/compatibility/notification results without Blender or filesystem access.
`integrations/update_inventory.py` reads bounded literal Python/TOML metadata
without importing disabled packages. `update_service.py` coordinates injected
inventory, transport, and reminder persistence. `storage/update_notifications.py`
owns atomic notification history, separate from portable toolbar layouts.

`integrations/catalog_fetch.py` is a standalone standard-library helper launched
by `update_client.py`. It reads only the fixed HTTPS catalog URL. Blender timers
poll the helper with a wall-clock deadline; no worker threads access Blender.
`integrations/updates.py` owns all Blender API access, timers, UI notices, and
cleanup. `ui/updates.py` draws results and opens validated manual download URLs.
Draw callbacks perform no catalog requests or metadata/history reads.

Schema 1's `minimum` and optional `maximum` are interpreted as inclusive catalog
bounds. The inspected published catalog has null maxima; this is an explicit
consumer convention, not an assumption about native extension TOML bounds.
See [the contract and validation record](UPDATE_CHECKS.md).
