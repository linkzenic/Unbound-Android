# Graphics asset distribution

Compatibility mappings are not artwork. The Android app must reference the user's installed Reloaded or other graphics packs instead of embedding copies of their texture pixels.

## Build inputs

Generate the reference packs from the checked-in resource map:

```sh
python3 tools/graphics/build_missing_link_references.py --output-dir /path/to/bundle-inputs
```

This produces three metadata-only packs with 165 reviewed resource references in total. It does not read, download, convert, or copy texture pixels.

Rebuild the reviewed title UI with Python and Pillow:

```sh
python3 tools/graphics/build_authored_ui.py --output /path/to/bundle-inputs/Unbound-Reviewed-UI.o2r
```

The PNG sources and their provenance are in `tools/graphics/authored-ui/`. Rebuilding must preserve the reviewed resource hashes. The original HD font bridge continues to reference the user's installed font assets.

The repository owner explicitly approved including the existing imported HD Missing Link title logo on 2026-12-10 despite its original source remaining unconfirmed. The exact lossless logo resource, hash and approval are recorded in the provenance allowlist. This is a specific distribution exception, not a claim that Linkzenic authored the logo or obtained permission from its original artist. No other imported textures are authorized by that exception.

The remaining Android code/game-overlay/support inputs are recorded in `Android/ml-compatibility-bundle.json`. Point `unboundMlAssetsDir` at the prepared inputs when building. Do not reuse the withdrawn texture-containing packs as replacements for the new reference packs.

## Build checks

`Android/asset-policy.gradle` enforces the catalog's content policy:

- Reference packs may contain only metadata and text; embedded binary or texture resources fail the build.
- Reviewed title UI must exactly match the external, checked-in provenance allowlist and resource hashes. Only authored lettering and the explicitly approved logo are accepted. An archive cannot approve its own artwork merely by including a provenance file.
- Other code/game-overlay inputs remain hash-pinned in the catalog.

Additional artwork needs its source, author, permission basis and hashes reviewed before it can be included. Renaming, resizing, converting or repackaging a third-party texture does not change its provenance.

## Runtime behavior

The reference loader inherits the actual winning target's binary header, so an older-format texture from a preferred pack can replace a newer-format Reloaded texture safely. Direct user replacements above a reference pack retain priority. Missing or unusable targets fall back to the game's original graphics.

The SoH Reloaded archive used for validation does not contain every ML-specific image previously copied into the withdrawn packs. Users can obtain the reviewed supplement through **Enhancements → Missing Link → Missing Link HD textures…**. The app downloads pinned artwork directly from Reloaded's repository, verifies it, and builds the pack locally; the downloaded artwork stays outside the APK. The main Reloaded SoH O2R remains a separate user-installed pack, with an author download-page link in the same section. See [the download guide](MISSING_LINK_HD_DOWNLOAD.md). The reference count is a path count, not a percentage of visible artwork covered.

## Validation

The native tests exercise the actual Android engine in isolated storage, including Reloaded, preferred graphics packs, missing HD packs, direct/shared overrides and invalid-target fallback. The Java bundle checks cover installation, upgrades, corruption repair and save/settings preservation. The policy checks reject texture payloads in reference packs and modified UI artwork.

Release publication and release notes remain subject to the review requirements in `AGENTS.md`.
