# Shared home/laptop configuration

This snapshot comes from the home desktop config copied to the laptop on
**2026-12-02**. It contains the 37-entry toolbar layout (schema 4, 36-pixel
buttons) and the supplied SSI splash image.

| File | Purpose |
| --- | --- |
| [blender_toolbar/layout.json](blender_toolbar/layout.json) | Buttons, separators, custom commands/menus, appearance, popup host and focus shortcut |
| [SSI_Splash.png](SSI_Splash.png) | Shared custom startup splash image |

The folder is allowlisted so bookmarks, recent files, raw Blender preferences,
startup scenes and other local config do not get committed accidentally. Raw
`userpref.blend` and `startup.blend` remain local. The older November 27 preset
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
and they do not transfer a workspace, scene, render settings or material data.
