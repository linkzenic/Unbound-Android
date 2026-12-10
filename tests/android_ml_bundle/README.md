# Bundled Missing Link support

The APK includes the ML artwork supplement, character/item-icon supplement,
approved title UI, 66-path compatibility layer, and matching Android ML code mod.
Users supply their game through the existing import flow, then install Reloaded
and optionally their preferred 3DS graphics. Matching packs already present in
Unbound's mods folder are reused without another large external copy.

Android setup installs versioned support under `.bundled-mods/` or references a
matching local pack. The native mod scanner automatically enables it before
loading archives, with Reloaded lowest and user graphics above bundled defaults.
Existing user graphics retain their relative order. Global alternate-assets and
other preferences are preserved. Custom local replacements are preserved;
recognized old distributed copies and previously managed copies are upgraded.
Interrupted copies cannot commit a partial index. Old app-owned files are removed
only when their bytes still match the old recorded fingerprint. Saves and user
ROM/graphics archives are never rewritten by this installer.

Build with the existing source/build cache and prepared compatibility outputs:

```
./Android/gradlew --offline -p Android :app:assembleDebug \
  -PsohCmakeInit=/path/to/dependency-sources.cmake \
  -PsohSupportArchive=/path/to/soh.o2r \
  -PunboundMlAssetsDir=/path/to/compatibility-outputs
```

`Android/ml-compatibility-bundle.json` pins filenames, sizes, hashes and the
known legacy migration hashes. The build fails if any mandatory payload is
missing or mismatched. Assets are referenced from their existing directory;
there is no source-archive copy in the checkout. Build-generated APK assets are
normal build outputs. Bundle revision changes independently of the support
archive and extractor YAML, so graphics updates do not recopy the extractor tree.

Validation sources:

- `BundledMlAssetsTest.java`: first install, upgrades (including previously reused
  legacy copies), repeat/no recopy, corrupt payloads, interrupted copies/retries,
  custom replacements, path validation, and save/settings preservation.
- `policy.cpp`: actual native installed-index parser and load-order functions,
  automatic enablement, Reloaded recognition, user order and malformed state,
  under ASan/UBSan.
- `run_android.py`: production Java installer on Android with all five actual APK
  payloads in `/data/local/tmp/unbound-bundle-runtime`; fresh setup, corruption
  repair, no-recopy/reuse, then the candidate APK's real native resource loader
  using the actual native ordering policy. It checks all 1,114 resource entries
  with user graphics, bundled-only fallback, and original-only fallback, and
  links the bundled code mod without calling ModInit. It never restarts/controls
  the running game or changes that game's settings/saves. This requires the
  existing owned ML world and source graphics already on the test device.

Compile the Java regression test with JDK 17 and run its main class with an
existing scratch directory. Compile the native fixture with C++20,
`-fsanitize=address,undefined`, `-I.` and pass that scratch directory. All generated
fixtures stay under scratch and are removed. The Android runner takes `--apk`,
`--scratch`, `--adb`, `--serial`, and `--outputs` (the existing mapping reports and
owned-world audit workspace). Keep the device scratch data until reviewing a
failure; after success remove only its known test folder/APK/dex files.
