"""Build metadata-only ML texture references. Never read or embed texture pixel files."""
import argparse
import json
from pathlib import Path
import zipfile


def build(mapping, output_dir):
    data = json.loads(mapping.read_text())
    output_dir.mkdir(parents=True, exist_ok=True)
    outputs = []
    for pack in data['packs']:
        output = output_dir / pack['output']
        with zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED) as z:
            for record in pack['references']:
                source, target = record['source'], record['target']
                for path in (source, target):
                    if path.startswith('/') or '..' in path.split('/') or path.startswith('alt/'):
                        raise ValueError('References must use safe resource paths without alt/ prefixes')
                meta = {'path': 'alt/' + target, 'format': 'Binary', 'type': 'Texture',
                        'version': record['resource_version'], 'isCustom': True, 'inheritTargetHeader': True}
                z.writestr('alt/' + source + '.meta', json.dumps(meta, separators=(',', ':')) + '\0')
            z.writestr('reference-provenance.json', json.dumps({
                'schema': 1, 'no_embedded_pixels': True, 'requires_user_graphics': True,
                'upstream': data['upstream'], 'references': pack['references'],
                'missing_artwork': 'Falls back to game graphics; this pack does not supply artwork.'
            }, indent=2) + '\n')
            z.writestr('manifest.json', json.dumps({'name': pack['name'], 'author': 'Linkzenic',
                         'version': '0.2.0', 'description': 'Metadata-only references to installed user graphics. No texture pixels included.'}, indent=2))
        outputs.append(output)
    return outputs


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mapping', type=Path, default=Path(__file__).with_name('missing_link_reference_map.json'))
    p.add_argument('--output-dir', type=Path, required=True)
    a = p.parse_args()
    for path in build(a.mapping, a.output_dir):
        print(path.name, path.stat().st_size)
