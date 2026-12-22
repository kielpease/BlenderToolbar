# Stable add-on update checks

Stable 1.0.12 adds manual review of the
[published BlenderStudioSetup catalog](https://raw.githubusercontent.com/kielpease/BlenderStudioSetup/main/manifest.json).
The stable source repository package is 1.0.12. BlenderStudioSetup still lists
1.0.11 until its versioned GitHub Release asset is published and its central
manifest is updated under that repository's release procedure.

## Use

In BlenderToolbar's add-on preferences, click **Check for updates**. Toolbar Setup
also provides **Check for updates** and **Versions and downloads**. Results show
available stable versions, every detected installed copy/version, enabled or
disabled state, missing packages, and Blender compatibility. The review window uses the same full-width host
as Toolbar Setup, even when other tool windows use Clean Sidebar; no sidebar
divider adjustment is needed. Compatible packages needing updates appear first,
with an **UPDATE AVAILABLE** heading and an emphasized installed/stable comparison.
Outdated installed versions and update headings use Blender's theme alert color;
available stable versions have a separate enlarged row with a checkmark. Package
summaries in Setup, preferences, and startup notices identify the installed and
available versions, rather than reporting only a count. Incompatible entries
have disabled download buttons. A compatible **Download for manual installation**
button opens exactly the validated `package.download_url` in your browser. Install
the ZIP yourself through Blender Preferences. The toolbar never installs, updates,
enables, or disables another add-on, and never executes remote content.

**Check stable add-on updates at startup** is off by default. Enable it in add-on
preferences and save preferences through Blender's normal controls if needed.
Checks respect Blender's global Online Access setting. Startup checks begin after
a five-second delay and notify only for newer, compatible, installed packages,
including installed but disabled packages. Missing packages appear for manual
installation in the results and never cause startup notices. Unknown installed
versions require manual comparison and do not cause notices.

A release is announced once per package/version after its startup notice has
actually been displayed. Manual checks remain available regardless of reminder
history and do not consume a startup reminder. All detected copies are shown
separately, with enabled copies first. When a package has enabled copies, only
those versions drive its update status and reminders. Disabled duplicates remain
visible as informational entries. If no copy is enabled, all installed disabled
copies are checked, and any known older version qualifies. Installing a
newer local development version does not cause a downgrade recommendation.
Checksum changes at the same numeric version do not count as newer releases.

Reminder state is an atomic, bounded `blender_toolbar/update-notifications.json`
file in Blender's user CONFIG directory. Removing it resets reminders. No Blender
preferences are force-saved. Notification persistence errors leave the toolbar
usable and show a status explaining that a reminder may recur after a restart.
Catalog results are session-only; a failed manual check preserves earlier results
with an explicit status. There is no cached catalog, installer, or package manager.

## Catalog and inventory contract

The live manifest was inspected on 2026-12-21. Accepted root fields are integer
`schema_version: 1`, `status: "published"`, and an `addons` array. Each consumed
entry requires a safe package `id`, display `name`, numeric dotted
`stable_version`, `blender_compatibility.minimum`, and a `package` containing
`filename`, HTTPS `download_url`, and 64-hex `sha256`. Maximum may be absent or null.
Unknown metadata such as release notes and approval records is ignored; no
nonexistent channel or module-mapping field is assumed. Stable numeric versions
have one to four components; omitted components compare as zero (1.10 > 1.9,
1.2 = 1.2.0). Prerelease strings are rejected.

Compatibility checks use the full running Blender version: minimum <= version
<= maximum, with a null maximum unbounded. This inclusive maximum convention is
explicit for this consumer; all six inspected published entries have null maxima.
Native extension TOML compatibility semantics are separate. Reject the complete
catalog on invalid consumed metadata, duplicate IDs/JSON keys, unsupported schema,
unpublished status, inverted bounds, malformed JSON, or invalid download URLs.
HTTPS links must be absolute with a valid host, no credentials, fragments, control
characters, or nonstandard port. Hash syntax is validated but no ZIP is fetched
or checksum verified by this feature.

Catalog IDs identify local package names. Traditional add-ons are searched in
Blender's add-on roots and loaded development modules. Extensions are searched in
all configured repository directories, including disabled repositories, using
`bl_ext.<repository>.<id>` identity and `blender_manifest.toml` metadata. Traditional
`bl_info` is parsed as a literal AST assignment. No disabled package is imported.
Unparseable/computed local metadata is shown as an unavailable installed version,
never guessed. Packages outside these roots and loaded module paths, or renamed
IDs without a catalog mapping, cannot be identified. Archive contents and unrelated
folders are not recursively searched.

## Network and lifecycle

There are no background Python threads. Blender's
[threading guidance](https://docs.blender.org/api/main/info_gotchas_threading.html)
motivates a standalone bundled-Python helper. It uses HTTPS certificate validation,
rejects HTTP redirect downgrades, applies a four-second socket timeout, and caps
the manifest at 512 KiB / 128 entries. The parent enforces a twelve-second overall
deadline and polls through [Blender timers](https://docs.blender.org/api/5.2/bpy.app.timers.html).
Blender API access, metadata assessment, redraw, and notices stay on the main
thread. The helper only writes a bounded JSON envelope to a private temporary
directory. It never receives scripts or commands from the catalog.

Startup failures remain quiet. Manual checks expose offline, timeout, HTTP,
validation, missing bundled Python, and Online Access status. There are no idle
polling timers, automatic retries, or periodic checks. Disabling the preference
cancels a pending startup check; disabling the add-on removes its timers and
cancels its helper without waiting on the UI thread. Headless Blender does not
schedule startup checks or display/consume startup notices. Ordinary toolbar
actions remain independent of the network and catalog.

## Verification

Run the pure suite with Python 3.11+ (including `tomllib`):

```powershell
python -m unittest discover -s tests -p 'test_*.py' -v
python scripts/build_addon.py
python scripts/run_blender_check.py tests/blender_runtime.py --blender "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --background
python scripts/run_blender_check.py tests/blender_updates.py --blender "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
```

The offline fixture covers numeric comparisons, strict validation, inclusive
compatibility boundaries, enabled/disabled/missing metadata, extension namespaces
and disabled repositories, notification history, same-version checksum changes,
manual/startup coalescing, offline/HTTP/timeout/encoding/size errors, atomic history
failure, and bounded process cancellation. The Blender runner creates a disposable
factory profile and disables preference saving; do not run tests in a production
profile. The update script uses fixture clients and a real fixture-only subprocess,
checks main-thread callbacks, exercises the registered download operator with a
mock browser, and draws the actual review window. It does not contact the network.

Validation on Windows, 2026-12-21: all **39 pure tests passed** (22 update-specific),
the existing background lifecycle/partial-registration regression passed, and the
offline update GUI/real helper-process test passed in **Blender 5.2.5 LTS**, build
`5f2fd03c4701`. The deterministic development ZIP builds successfully. The runner
also isolates temporary/recovery files alongside the disposable configuration.

Remaining manual acceptance: check the real catalog through the UI
with Online Access enabled; follow a compatible download link without installing
automatically; restart a disposable saved profile to confirm persistent reminder
deduplication; disconnect the network and verify quiet startup and useful manual
status; inspect scrolling and controls at the user's DPI/multi-monitor setup.
Exact Blender 5.2.4 and non-Windows bundled-Python discovery remain unverified.
