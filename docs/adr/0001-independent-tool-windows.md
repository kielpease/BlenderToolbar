# Independent tool windows during Viewport Focus

Date: 2026-12-17. Status: accepted and promoted with the owner-approved stable releases.

## Context

The RenderViewPRO handoff reports that child tool windows inherit workspace
changes during Viewport Focus. Their native frame can survive while its editor
and controls are replaced. The toolbar must preserve its own panel ownership
without claiming RenderViewPRO or native Preferences windows.

## Decision

Use the supported `wm.window_new_main` operator for toolbar dialog frames and
the independent tool hosts. Capture and restore the source scene and View Layer
explicitly. Maximize the selected host editor inside the independent frame.
Keep per-tool canvas and runtime window identities distinct. The Material
Browser keeps its pinned Shader Editor and derives first-open dimensions from
the source area; its subsequent saved dimensions remain authoritative.

Restore the main window's original workspace immediately. When another window
still uses a focus workspace, defer deleting that workspace until it is unused.
The delete operator must run only after the cleanup window actually activates
the marked temporary workspace. A `context.workspace` override alone did not
select the intended deletion target on the tested build. Verify deletion on a
subsequent event-loop turn, and never delete an unmarked ordinary workspace.

## Consequences

An unused focus tab may remain visible while another window still uses it.
Cleanup can briefly activate that temporary tab after the last tool window
closes. Disabling the add-on cancels the cleanup timer and restores any
cleanup-driven switch; a remaining marked tab is retained rather than risking
deletion of an unrelated workspace. Native RenderViewPRO rendering remains its
own implementation; no third-party runtime dependency is added.

The standalone implementations and their iteration archives stay in private
projects. See the handoff and verification record for versions, tested behavior,
and outstanding input/DPI coverage.

## API references

- [Blender window ownership documentation](https://developer.blender.org/docs/features/interface/window/)
- [Blender 5.2 Window operators](https://docs.blender.org/api/5.2/bpy.ops.wm.html)
