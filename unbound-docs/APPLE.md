# Unbound on iOS and tvOS

This port keeps Unbound’s game selection and quest-specific saves, with Linkzenic’s released Apple platform foundation. It is in development. iOS/tvOS simulator and tvOS device builds pass; the app has been installed on an Apple TV. The Apple TV registers both hacks and initializes Missing Link. The player reports controller menus and gyro work well; full-game progression remains playtesting.

Texture packs and data-only overlays remain supported. External native plugins, including desktop and Android mod binaries, are excluded. The native plugin store does not offer downloads on these platforms. Supported game code must be compiled into the app.

The Missing Link gameplay support is built into the Apple executable. Import an existing `MissingLink_Unbound.o2r` into the app’s `mods` folder. Its bundled support archive contains only a quest declaration. The desktop plugin’s ROM-patching dialogs are not part of this first Apple build. New Master Quest uses the bundled data-only package and engine support. Both quests register in the iOS simulator; the Apple TV also registers both quests and initializes Missing Link. Full-game progression remains playtesting.

The app uses separate `com.linkzenic.unbound.ios` and `com.linkzenic.unbound.tvos` identifiers. iCloud is disabled by default. A cloud-enabled build requires its own matching entitlements and provisioning.

Use `scripts/build-ios.sh --simulator`, `--device`, `--tvos-simulator`, or `--tvos-device`. The current Xcode build defaults to iOS/tvOS 15 or later. `scripts/package-ios-unsigned.sh` produces an unsigned IPA from a device bundle, with checks for private files and unexpected game archives. User game data must remain outside distributable app bundles.

Imported MissingShip source provenance and local Apple adjustments are recorded in `soh/builtin/missinglink/source-provenance.json`; original upstream notices and attribution are retained.

The tvOS transfer page runs on port 8081 and supports a Graphics pack destination under `mods/graphics`. A completed upload replaces its destination atomically. Interrupted uploads are removed on the next server startup; completed packs and saves are preserved.

All three ports take their application version and build number from `port-version.json`. Android retains its existing package/signature for beta updates. Apple releases use standard unsigned app bundles for personal sideload signing.

Managed support is mounted directly from the signed Apple app bundle, with the same reviewed payloads and priorities as Android. User replacements and downloaded graphics remain separate; managed support stays hidden in the Mod Menu.
