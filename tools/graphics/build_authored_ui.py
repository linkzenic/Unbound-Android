"""Rebuild reviewed title UI, preserving authored text and the explicitly approved imported logo exactly."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import zipfile
from PIL import Image


def build(source, output):
    provenance = json.loads((source / 'provenance.json').read_text())
    resources = {}
    for record in provenance['resources']:
        approved_logo = (record['classification'] == 'user-approved-logo' and
                         record['resource'] == 'alt/objects/object_ml_mag/gMlTitleLogoTex' and
                         record.get('distribution_exception', {}).get('approval') == 'Yes—include the HD logo')
        if record['classification'] != 'authored-text' and not approved_logo:
            raise ValueError('UI artwork needs an explicit provenance review before packaging')
        path = source / record['source']
        if hashlib.sha256(path.read_bytes()).hexdigest() != record['source_sha256']:
            raise ValueError('Authored UI source changed; review provenance first')
        with Image.open(path) as im:
            if im.size != (record['width'], record['height']):
                raise ValueError('Authored UI dimensions changed')
            pixels = im.convert('RGBA').tobytes()
        header = bytes.fromhex(record['header_hex'])
        resource = header + struct.pack('<IIIIffI', record['type'], record['width'], record['height'],
                                         record['flags'], record['h_byte_scale'], record['v_pixel_scale'],
                                         len(pixels)) + pixels
        if hashlib.sha256(resource).hexdigest() != record['resource_sha256']:
            raise ValueError('Authored UI resource changed during rebuild')
        resources[record['resource']] = resource
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, data in sorted(resources.items()):
            z.writestr(name, data)
        z.writestr('asset-provenance.json', json.dumps(provenance, indent=2) + '\n')
    return len(resources)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, default=Path(__file__).with_name('authored-ui'))
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    print(f'Preserved {build(a.source, a.output)} reviewed UI textures')
