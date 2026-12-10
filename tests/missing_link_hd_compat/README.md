The native check uses the installed APK's actual resource manager and texture factories in a separate CLI process. It never initializes the game/GUI, attaches to gameplay, or changes app preferences/saves.

Run `run_android.py` with `--adb`, `--serial`, `--scratch`, `--pack`, and `--report`; add `--fallback` with the device's Reloaded `.o2r` path. The current Android build cache supplies matching headers and link libraries. Device archives remain in place; only the small metadata pack and test binaries are staged in `/data/local/tmp/unbound-compat-check`.

Three independent cold-start phases verify every accepted alias:

- Existing graphics retain priority over Reloaded; alias metadata and full pixel bytes equal the expected winner.
- With existing graphics absent, the aliases resolve to Reloaded's actual texture bytes.
- With all HD source packs absent, normal resource loading returns the original ML textures.

The tests do not certify every rendered room, UV layout, or animation. Live graphics-pack hot swapping is outside their scope; apply the graphics update with an app restart.

For self-contained supplementary artwork, add `--self-contained` instead of
`--fallback`. This mounts the new pack below the complete enabled graphics stack,
including local UI/compatibility packs. The original phase also removes the new
pack. Supply a scratch report containing both its mappings and the previous 66
mapped entries to check their combined load order. Only entries whose expected
archive equals the new pack's filename are redirected to the temporary copy.

`--code-mod` optionally stages an Android code-mod package's binary and checks
`dlopen(RTLD_NOW)` against the installed APK in each CLI process. ModInit is never
called. A mapping may provide `alternate_load_path` for an explicitly scoped HD
resource; the original phase still loads its original source path. This lets the
same loader test cover ML-specific icon routing without overriding vanilla paths.
