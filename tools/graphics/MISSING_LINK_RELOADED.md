# Missing Link Reloaded mapping

This supplements the existing 66 resource aliases. `MissingLink-Reloaded-HD.o2r`
contains the author's Missing Link artwork under ML-only alternate paths. Enable
it below existing graphics packs. Keep the approved title UI and original alias
pack enabled. Original SoH paths, game files, and source artwork are not modified.

Inputs are an existing audit workspace, owned base archives, the existing ML ROM
for read-only palette tracing, and the author tree pinned at
`2340c033932f5ea0a9e62ce0eb2edb7baf680fc4` in
https://github.com/GhostlyDark/OoT-Reloaded . Never bundle ROMs or original game
pixel data with the mapping tools. The source-tree JSON records original Git blob
IDs; downloaded PNGs are verified against those IDs before use.

Run these scripts with `--work /path/to/existing/audit-workspace`:

1. `trace_missing_link_palettes.py` traces archived display lists and extraction XML.
2. `trace_missing_link_scene_palettes.py` checks scene textures against the owned ROM
   and traces scene-segment palettes not exported as separate texture resources.
3. `audit_missing_link_reloaded.py` matches Rice texture hashes, N64 format/size,
   and all traced palette hashes to the author's PNG filenames.
4. `fetch_missing_link_reloaded_art.py` downloads only candidate artwork, reusing
   the SHA-addressed PNG cache. Do not clone the full multi-gigabyte artwork repo.
5. `build_missing_link_reloaded.py` also takes `--prior-report`, `--output`, and
   `--report`. It requires Pillow. It preserves prior mappings, shared base paths,
   and the approved title UI; rejects ambiguous artwork/palettes; checks image
   aspect ratio and integer scale; converts to raw RGBA with correct byte/pixel
   sampling scales. CI replacements use the RGBA32 resource type to bypass TLUT
   decoding. Resolution is at most 8x original, capped at 1024 pixels per edge.

The native test in `tests/missing_link_hd_compat/run_android.py` accepts
`--self-contained` for this pack. It mounts the full existing graphics stack and
checks aliases against actual loaded pixels, dimensions, flags, scales, and
winning archive. To regression-check the previous 66 aliases simultaneously,
append those mapped entries to the new report's `review` list in a scratch test
report. The original-texture phase removes the supplementary pack and all other
HD sources. Tests run in a separate native CLI process using the installed APK;
they do not restart/control the game or touch preferences/saves.

Loader checks do not certify rendered rooms, UVs, animation, or a whole-game
coverage percentage. Resource paths often reuse the same artwork. Keep uncertain
palette matches deferred. Applying the pack to gameplay requires a cold restart;
first verify a current manual save reached disk and preserve a fresh backup, as
required by the repository AGENTS.md.

## Remaining characters and custom item icons

`audit_remaining_missing_link.py --work ... --tree ...` also searches an expanded
source index beyond Reloaded's dedicated ML directory. It reassembles each of the
five prologue pictures (120 CI4 strips) and checks multiple strip heights and full
pictures. A failure to match proves only that this search did not locate a usable
replacement; it is not a claim about the author's intent or complete artwork coverage.
The expanded index includes the regular OoT source directories and selected MM
character/enemy/mask/object/story directories. The unrelated cxd4/pj64 JPEG room
strips were not exhaustively indexed.

The character supplement uses `build_missing_link_reloaded.py` with `--audit`,
`--art-folder`, `--display-name` and `--resource-prefix`. Add `--scoped-icon-audit`
only for the two explicitly supported ML item icons. Those icons are stored under
`alt/missinglink/graphics/icons/`; no generic vanilla item path is overridden.
The updated ML code mod routes HUD, pause and message icons there only for the
active `missinglink` quest, with alternate assets enabled and the resource present.
The Soul-Charged Sword keeps the original ammo-40 B-button rule and its original
fallback when HD artwork is unavailable. It does not replace uncharged swords.

The native check's optional `--code-mod path/to/missinglink.o2r` verifies that its
Android binary links to the installed APK. It does not call ModInit or control the
running app. The callbacks' actual production function bodies are separately
exercised by `tests/missing_link_hd_icons/run.py` under ASan/UBSan. In-game icon
rendering and full character-model UV/animation checks remain playtest work.
