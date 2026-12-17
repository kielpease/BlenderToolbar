# Shared home/laptop configuration

The snapshot was refreshed from the owner's saved configuration on
**2026-12-17**. It contains the latest **49-entry** toolbar layout, including
the custom RenderView launcher with the approved teapot/frame icon, the saved
startup scene/workspace, and the existing SSI splash image. The source startup
file was last saved on **2026-12-09**; it captures that saved state.

Install **BlenderToolbar 1.0.11 or newer** before importing this layout. The
RenderView button uses the optional, separately enabled RenderView PRO add-on.
It opens the frame buffer; the existing Render command remains available.
For another custom layout, add a button in Setup, choose **Open RenderView Frame
Buffer**, leave its icon at **Match Action**, and click **Save Toolbar**.

| File | Purpose |
| --- | --- |
| [blender_toolbar/layout.json](blender_toolbar/layout.json) | Buttons, separators, custom commands/menus, appearance, popup host and focus shortcut |
| [SSI_Splash.png](SSI_Splash.png) | Shared custom startup splash image |
| [startup/startup.blend](startup/startup.blend) | Owner-approved saved startup scene and workspaces |
| [snapshot.json](snapshot.json) | SHA256, file sizes, source saved times, and toolbar entry count |

The folder is allowlisted so bookmarks, recent files, raw Blender preferences,
unrelated startup backups and other local config do not get committed accidentally.
Only the explicitly approved startup file above is shared; raw `userpref.blend`
remains local. The older November 27 preset
in `presets/` is retained as a historical snapshot.

## Save changes from the computer you are using

1. In Blender's Toolbar Setup, click **Save Toolbar**.
2. Use **Export Layout** and select this repo's
   `config/blender_toolbar/layout.json`.
3. If changing the splash, replace `config/SSI_Splash.png` with the desired PNG.
4. Commit and push those changed files.

Save/export first: Git cannot read unsaved settings from a running Blender session.
The JSON normally lives in
`%APPDATA%\Blender Foundation\Blender\5.2\config\blender_toolbar\layout.json`.

## Apply on the other computer

1. Run `git pull` in the toolbar repository.
2. In Toolbar Setup, use **Import Layout** to select
   `config/blender_toolbar/layout.json`, then click **Save Toolbar**.
   Export the destination's layout first if you want a local rollback copy.
3. Use **Choose Startup Splash** in Toolbar Setup and select this repo's
   `config/SSI_Splash.png`. The splash path is configured separately for each
   Windows account; it is not carried by the toolbar JSON.
4. Relaunch Blender to check the splash. Other open Blender instances need to
   reload their layout or restart to see the imported configuration.

Pulling the repo downloads the files; it does not automatically overwrite a
running Blender session's settings. Do not replace the entire Blender config
directory with this folder. These files do not install or update any add-ons,
and the toolbar JSON does not transfer scene data. The separate startup blend
does contain the scene and workspace data saved in it.

## Restore the saved startup scene/workspace

1. Install the stable toolbar and optional add-ons needed on the destination machine.
2. Close Blender. Back up the destination's existing `startup.blend`, if present.
3. Copy `startup/startup.blend` from this folder to
   `%APPDATA%\Blender Foundation\Blender\5.2\config\startup.blend`.
4. Start Blender and verify the startup scene and workspaces. Apply the toolbar
   JSON separately using Import Layout and Save Toolbar as described above.

This is a saved Blender scene, so it includes saved objects and settings rather
than only empty UI panels. Add-on installations, account preferences and external
asset files are separate. The snapshot hashes are recorded for integrity checks.
