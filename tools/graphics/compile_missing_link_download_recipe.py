"""Compile the Android download recipe from the reviewed ML mappings and upstream Git metadata.

No artwork is read, downloaded or included. Inputs are JSON mapping reports produced by
build_missing_link_reloaded.py and the corresponding pinned Git tree/audit JSON files.
"""
import argparse
import hashlib
import json
from pathlib import Path


def compile_recipe(reports, indexes):
    sizes = {}

    def walk(value):
        if isinstance(value, dict):
            if value.get("type") == "blob" and "sha" in value and "size" in value:
                sizes[value["sha"]] = value["size"]
            for child in value.values():
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)

    for index in indexes:
        walk(index)
    artwork, resources, aliases = {}, {}, {}
    revision = None
    for report in reports:
        upstream = report["upstream"]
        assert upstream["repository"] == "https://github.com/GhostlyDark/OoT-Reloaded"
        if revision is not None:
            assert revision == upstream["commit"]
        revision = upstream["commit"]
        for sha, art in report["artwork"].items():
            assert sha == art["git_blob_sha1"]
            value = {"id": sha, "path": art["source_path"], "sha256": art["source_png_sha256"],
                     "bytes": sizes[sha], "width": art["source_dimensions"][0], "height": art["source_dimensions"][1]}
            assert sha not in artwork or artwork[sha] == value
            artwork[sha] = value
        for record in report["review"]:
            if record["status"] != "mapped":
                continue
            meta = record["target_metadata"]
            target = "alt/" + record["target"]
            value = {"path": target, "artwork": record["artwork_blob"], "type": meta["type"],
                     "width": meta["width"], "height": meta["height"],
                     "horizontal": meta["h_byte_scale"], "vertical": meta["v_pixel_scale"]}
            assert target not in resources or resources[target] == value
            resources[target] = value
            if record.get("mapping_kind") != "scoped_icon":
                alias = "alt/" + record["source"] + ".meta"
                assert alias not in aliases or aliases[alias] == target
                aliases[alias] = target
    assert artwork and resources and aliases
    return {"schema": 1, "converter": 1, "repository": "GhostlyDark/OoT-Reloaded", "revision": revision,
            "artwork": list(artwork.values()), "resources": list(resources.values()), "aliases": aliases}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, action="append", required=True)
    parser.add_argument("--index", type=Path, action="append", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = compile_recipe([json.loads(p.read_text()) for p in args.report], [json.loads(p.read_text()) for p in args.index])
    data = (json.dumps(result, separators=(",", ":")) + "\n").encode()
    args.output.write_bytes(data)
    print(json.dumps({"artworks": len(result["artwork"]), "resources": len(result["resources"]),
                      "aliases": len(result["aliases"]), "sha256": hashlib.sha256(data).hexdigest()}))
