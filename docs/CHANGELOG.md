# Changelog

## 0.1.24 - Development - 2026-11-28

- Repair Extrude edge rasterization and native dropdown preview sizing; use a standard cube icon.
- Expand the icon catalog with 20 additional general-purpose Blender glyphs.
- Add registered-operator search, validated parameter rows/JSON, custom actions and menu designer.
- Add ordered commands/separators/submenus and schema-4 persistence with v1/v2/v3 migration.
- Open Materials as a scene browser with selected pinned node graph; preserve full Properties access.
- Open Render as engine-aware Cycles/EEVEE controls with shared output settings.
- Automatically build a full-width top toolbar in a workspace copy with header/footer hidden.
- Preserve existing JSON during install; Save Toolbar writes v4. Stable remains 0.1.17.

## 0.1.23 - Development - 2026-11-28

- Restore three vertical dots for the toolbar Setup button.
- Preserve the expanded Setup dialog, tooltip behavior and toolbar settings.

## 0.1.22 - Development - 2026-11-28

- Widen Setup to 960 UI pixels and align headings with proportioned columns.
- Add row/column spacing and separate reorder/remove controls.
- Simplify Popup checkboxes and separate list controls from appearance settings.
- Preserve current toolbar layout and schema 3; stable remains 0.1.17.

## 0.1.21 - Development - 2026-11-28

- Anchor View3D tooltips directly below toolbar buttons.
- Paint above native viewport controls using supported region draw hooks.
- Retain clear-space fallback for other editors and preserve toolbar layouts.

## 0.1.20 - Development - 2026-11-28

- Avoid tooltip occlusion by overlapping viewport menus, tools, sidebars and HUD panels.
- Fit and wrap help within unobstructed editor space; hide boxes that cannot fit.
- Preserve toolbar layouts and schema 3; stable remains 0.1.17.

## 0.1.18 - Development - 2026-11-28

- Use Blender's installed tool artwork, including the exact Spline Maker pen icon.
- Bundle a pinned subset of native UI SVGs with upstream source/license notices.
- Increase icon size and show native previews in the existing icon chooser.
- Own and clean up CPU previews and shared GPU caches; retain fallbacks for missing assets.
- Preserve existing layouts and schema 3; add named icon choices for remaining modeling actions.
- Verify 21 native assets at three sizes, two foregrounds, and two windows across disable/enable.

Installed/tested on Blender 5.2.5 LTS; stable remains 0.1.17.

## 0.1.17 - Approved stable prototype - 2026-11-27

- Configurable actions, searchable action picker, icon-only buttons and per-button command popups.
- Full floating Materials, Render Settings and 3D Viewport editors.
- Lazy optional Spline Maker drawing integration with missing-provider feedback.
- Selected-object mesh conversion, Undo/Redo, transform gizmos, rename and translation locks.
- Movable separators and optional group labels; up to 32 entries.
- Last-interacted same-window viewport targeting without a modal startup watcher.
- Explicit ordered registration and reverse/partial cleanup.
- Layout schema 3 with v1/v2 migration, validation and atomic writes.
- Portable development toolbar JSON snapshot and cross-computer setup instructions.
- Reproducible standard-library ZIP builder.

Verified runtime: Blender 5.2.5 LTS, build `5f2fd03c4701`. Syntax, five pure
layout tests, isolated background lifecycle/selection/targeting checks, and
selected interactive checks passed. Exact target 5.2.4, exhaustive multi-window,
scaling/overflow and modal/undo coverage remain open. This is a traditional
add-on prototype; broader distribution/license decisions remain pending.

The user approved replacing the single stable 0.1.14 ZIP with 0.1.17. Improved
icons and icon-only usability are priorities for the next builds.

## 0.1.19 development — Hover help

- Add delayed dark hover boxes with command names, descriptions, mode
  requirements and popup behavior; include Setup and skip separators.
- Keep help non-interactive, respect Show Tooltips, dismiss on leave/click/Escape,
  and release timers and drawing hooks on load/disable.
- Preserve schema 3, layouts and stable 0.1.17.

## 0.1.25 development

- Open Setup, render/material panels, command launchers and custom editors/menus
  in independent native windows with an OS close X and original viewport targeting.
- Tighten icon-to-label spacing and center the pair; shorten long labels to fit.
- Add Camera, rectangular Area Light and closed rectangle curve commands, with
  pinned native light and rectangle icons. Schema 4 and stable 0.1.17 remain unchanged.

## 0.1.26 transform locks

The existing lock/unlock buttons now set all location, rotation and scale axis
locks for selected editable objects in Object Mode, including rotation W. Labels
and tooltips say Lock/Unlock All Transforms. Stored action and operator IDs stay
unchanged so existing layouts and menus continue working. Rotation mode and the
4D rotation display option are preserved; unselected objects are unaffected.
Stable remains 0.1.17.

## 0.1.27 development

- Choose compact initial floating-panel sizes on Windows before rendering controls.
- Remove redundant Close/Cancel footers; use native X or Escape to close live panels.
- Keep a single Save/Apply/Rename action on editors, using normal operator execution.
- Preserve source viewport dispatch, layout schema and existing saved layout bytes.
- Other platforms retain the duplicated editor's initial size. Stable stays 0.1.17.
