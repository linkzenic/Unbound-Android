"""Package only a quest declaration; contains no game assets or executable code."""
import json, sys, zipfile
from pathlib import Path
manifest = json.loads(Path(sys.argv[1]).read_text())
assert "binaries" not in manifest
with zipfile.ZipFile(sys.argv[2], "w", compression=zipfile.ZIP_DEFLATED) as archive:
    info = zipfile.ZipInfo("manifest.json", (2026, 1, 1, 0, 0, 0))
    info.compress_type = zipfile.ZIP_DEFLATED
    archive.writestr(info, json.dumps(manifest, sort_keys=True).encode())
