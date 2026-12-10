# Missing Link HD download on Android

Open **Enhancements → Missing Link** and choose **Missing Link HD textures…**,
then **Download**. This entry appears when Unbound recognizes an installed
Missing Link game archive. Creating a save is not required.
Unbound downloads the selected PNGs directly from GhostlyDark’s OoT Reloaded
repository and creates the compatibility pack on the device. The APK contains
the download recipe and converter; artwork from this download stays outside the APK.

The current recipe downloads 282 PNG files, approximately 369 MiB, and maps
1,045 texture paths: 1,043 aliases plus the two private hourglass and
Soul-Charged Sword icons. It restores the coverage of the previously prepared
ML graphics supplements. It does not add the unlocated prologue illustrations
or custom villager artwork. For the full Reloaded HD look, also install the main
OoT Reloaded O2R for Ship of Harkinian, which covers shared OoT assets. Choose
**Open OoT Reloaded downloads** in the same section to open the
[author’s download page](https://evilgames.eu/texture-packs/oot-reloaded.htm).
Extract the SoH O2R download and place the O2R in your mods folder, or use your
existing shared graphics folder. Optional 3DS packs can remain installed above
Reloaded in priority.

Use Wi-Fi and allow the storage shown in the download dialog for the source
files and conversion. Verified completed images are reused after cancellation,
network failure, or app termination. Partial files are never enabled. Source
PNGs are removed after successful conversion. The resulting pack remains in
the selected data folder under `.downloaded-mods/missinglink`.

After completion, save, close Unbound, and reopen it. The app never restarts
automatically. The pack is verified and enabled at startup below user graphics,
so users do not need to enable a compatibility entry in the Mod Menu. Existing
user packs, preferences, and saves are preserved.

## Implementation

`Android/app/src/main/assets/ml-hd-download.json` pins the upstream repository,
commit, PNG paths, byte sizes, SHA-256 hashes, dimensions, texture formats,
sampling scales, and reviewed mappings. Source files come only from HTTPS on
`raw.githubusercontent.com`; redirects are rejected. Failed transfers or hash
checks receive up to three attempts. No GitHub token is needed.

Conversion uses RGBA32 payloads and the same version-1 texture format and
sampling scales as the reviewed supplements, including the CI texture bypass.
Lanczos3 downsampling works in premultiplied color to preserve transparency
edges. Only one source bitmap is decoded at a time. The local ZIP and hash
marker are committed after conversion and validation; startup rejects missing
or modified packs. Content-addressed filenames avoid replacing an archive
already mounted by a running game when a recipe changes.

`tools/graphics/compile_missing_link_download_recipe.py` regenerates the
metadata-only recipe from the reviewed mapping reports and pinned upstream
Git tree/audit JSON. It reads no artwork. The reports and source indexes are
build-time review inputs; they are not fetched from the network by the app.

The converter version must be incremented when changing pixel output or
pack structure so an existing content-addressed pack is not silently reused.

## Validation

`tests/missing_link_hd_download/AndroidCheck.java` runs with the production
converter in an isolated Android `app_process`. Without a recipe argument it
tests URL encoding, pixel/header/scaling correctness, cancellation, cache reuse,
idempotence, checksum failure/retries, corrupt-pack rejection, preservation of
existing files on failure, and traversal rejection. With a recipe argument it
downloads and converts the real upstream sources. It does not require stopping
the running game and must use a dedicated temporary data folder.

Run it with `JAVA_HOME` pointing to the JDK:

```sh
python3 tests/missing_link_hd_download/run_android.py \
  --sdk "$ANDROID_SDK_ROOT" --serial DEVICE_SERIAL --scratch work/ml-hd-check
# Add --network to exercise the full download and conversion.
```

The engine loader check in `tests/missing_link_hd_compat` can then mount that
pack in a separate process to verify the aliases, resources and original-game
fallbacks. These checks do not replace in-game visual playtesting.
