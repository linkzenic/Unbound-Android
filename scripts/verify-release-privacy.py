"""Audit tracked source or packages, including nested ZIP/PNG metadata, without logging private values."""
import argparse, io, json, os, pathlib, re, struct, subprocess, sys, zipfile, zlib

p = argparse.ArgumentParser()
p.add_argument('paths', nargs='*', type=pathlib.Path)
p.add_argument('--source', type=pathlib.Path)
p.add_argument('--private-values', type=pathlib.Path)
p.add_argument('--report', type=pathlib.Path, required=True)
a = p.parse_args()
values = {'local-home': str(pathlib.Path.home()).encode()}
if a.private_values:
    values.update({k: str(v).encode() for k, v in json.loads(a.private_values.read_text()).items() if v})
issues, counts = [], {'files': 0, 'archive_entries': 0, 'png_metadata': 0}
private_names = {'AGENTS.md', 'embedded.mobileprovision', '.DS_Store', 'shipofharkinian.json', 'MacSettingsProfile.json'}
private_suffixes = {'.mobileprovision', '.p12', '.pfx', '.jks', '.keystore'}
key_marker = re.compile(
    rb'-----BEGIN (?P<kind>(?:RSA |EC |OPENSSH |ENCRYPTED )?)PRIVATE KEY-----'
    rb'[ \t]*(?:\r?\n|\\n)[^\x00]{32,65536}?-----END (?P=kind)PRIVATE KEY-----'
)
home_marker = re.compile(rb'/Users/([A-Za-z0-9._-]+)(?:/|(?=[\x00\s]))')
generic_users = {b'user', b'username', b'example', b'runner', b'buildbot', b'public', b'default'}

def finding(label, category):
    item = {'file': label, 'category': category}
    if item not in issues: issues.append(item)

def text_check(data, label):
    lowered = data.lower()
    for category, value in values.items():
        if len(value) < 4: continue
        variants = [value, value.decode().encode('utf-16-le'), value.decode().encode('utf-16-be')]
        if any(variant.lower() in lowered for variant in variants): finding(label, category)
    if key_marker.search(data): finding(label, 'private-key-material')
    if any(m.group(1).lower() not in generic_users for m in home_marker.finditer(data)):
        finding(label, 'personal-home-path')

def png_metadata(data, label):
    offset = 8
    while offset + 12 <= len(data):
        size = struct.unpack_from('>I', data, offset)[0]; kind = data[offset+4:offset+8]
        payload = data[offset+8:offset+8+size]; offset += size + 12
        if kind == b'zTXt':
            try: payload = zlib.decompress(payload.split(b'\0', 1)[1][1:])
            except (ValueError, zlib.error): finding(label, 'unreadable-png-metadata'); continue
        elif kind == b'iTXt':
            try:
                _, rest = payload.split(b'\0', 1); compressed = rest[0]
                _, rest = rest[2:].split(b'\0', 1); _, payload = rest.split(b'\0', 1)
                if compressed: payload = zlib.decompress(payload)
            except (ValueError, IndexError, zlib.error): finding(label, 'unreadable-png-metadata'); continue
        elif kind not in {b'tEXt', b'eXIf', b'caBX'}: continue
        counts['png_metadata'] += 1; text_check(payload, label + ':PNG-' + kind.decode('ascii'))

def scan(data, label, depth=0):
    text_check(data, label)
    if data.startswith(b'\x89PNG\r\n\x1a\n'): png_metadata(data, label)
    if data.startswith((b'PK\x03\x04', b'PK\x05\x06')):
        if depth >= 8: finding(label, 'archive-depth-exceeded'); return
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                text_check(archive.comment, label + ':archive-comment')
                for entry in archive.infolist():
                    name = pathlib.PurePosixPath(entry.filename); child = label + '!' + entry.filename
                    text_check(entry.filename.encode() + entry.comment + entry.extra, child + ':metadata')
                    if name.name in private_names or name.suffix.lower() in private_suffixes or name.suffix.lower() == '.sav':
                        finding(child, 'private-file')
                    if entry.is_dir(): continue
                    if entry.file_size > 512 * 1024 * 1024: finding(child, 'unexpected-large-payload'); continue
                    counts['archive_entries'] += 1; scan(archive.read(entry), child, depth+1)
        except (zipfile.BadZipFile, RuntimeError, OSError): finding(label, 'unreadable-archive')

def file_check(path, label, source=False):
    counts['files'] += 1
    if not path.exists():
        finding(label, 'missing-input'); return
    if path.name in private_names or path.suffix.lower() in private_suffixes:
        finding(label, 'private-file')
    if path.is_file(): scan(path.read_bytes(), label)

if a.source:
    root = a.source.resolve()
    names = subprocess.check_output(['git', '-C', str(root), 'ls-files', '-z']).decode().split('\0')
    for name in filter(None, names): file_check(root/name, 'source/' + name, True)
for path in a.paths:
    if path.is_dir():
        for child in path.rglob('*'):
            if child.is_file(): file_check(child, path.name + '/' + str(child.relative_to(path)))
    else: file_check(path, path.name)
a.report.parent.mkdir(parents=True, exist_ok=True)
a.report.write_text(json.dumps({'passed': not issues, 'counts': counts, 'issues': issues}, indent=2) + '\n')
print(('PASS' if not issues else 'FAIL') + ': privacy audit; ' + str(counts) + '; findings=' + str(len(issues)))
for item in issues[:12]: print(item['file'] + ': ' + item['category'])
sys.exit(bool(issues))
