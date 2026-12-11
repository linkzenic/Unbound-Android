# Apple TV storage

Unbound keeps writable game files, mods, saves and settings in its tvOS cache. Apple TV can clear that cache when it needs space, even while the app is closed.

## Saves and settings

Unbound stores a compressed recovery copy of saves and settings in app preferences. It discovers save slots by filename rather than limiting recovery to the slots currently shown in the menu. Quest-specific data is preserved with the rest of each save.

Recovery runs before settings and saves are loaded. It restores missing files without replacing existing files. Deleting a save through the game records that choice so local recovery does not bring it back. Successful writes, copies and incoming save transfers update recovery. Settings are captured periodically and when the app leaves the foreground.

Preferences have a strict tvOS size limit. Unbound limits the compressed copy to 256 KB and checks the total preference size before committing it. If recovery fills up, the previous copy is retained and Settings shows a warning. Keep an exported backup; optional iCloud save sync provides a separate copy when the app is signed with matching CloudKit entitlements. Removing the app also removes its local recovery.

## Game archives and texture packs

Large archives cannot fit in preferences. Files uploaded through the transfer page remain in purgeable storage. This update does not make those uploads permanent.

For a personal installation, archives can be included in the app bundle before signing:

- Base game archives such as `oot.o2r` and `oot-unbound.o2r` go at the app bundle root.
- Read-only mod archives go under `BundledMods`. A writable mod with the same name takes priority over its bundled copy.
- A private managed-pack registry and its packs can be placed under `.bundled-mods`, preserving their relative paths.
- Optional, device-specific initial saves and settings go under `InitialData`, using the same relative paths as the writable folder. These are used only to initialize recovery. Do not seed one device with another device's saves when testing cloud sync.

Bundle contents survive cache cleanup, but replacing or removing the app replaces or removes those contents. Include the personal archives again when preparing a later personal update. Keep the original archives elsewhere.

These are private installations. Public IPAs contain no personal saves, settings, game archives or downloaded texture packs. The public packaging script refuses an app containing private content. Obtain permission before redistributing third-party artwork or other assets.
