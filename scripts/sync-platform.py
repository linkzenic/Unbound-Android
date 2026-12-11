#!/usr/bin/env python3
"""Propose shared platform changes without replacing the Unbound engine."""
import argparse
import base64
import difflib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from urllib.parse import quote

SOURCE = 'linkzenic/Shipwright-Ports'
DESTINATION = 'linkzenic/Unbound-Ports'
FORBIDDEN = re.compile(r'codex|chatgpt|openai', re.I)


def run(*args, cwd=None, check=True):
    return subprocess.run(args, cwd=cwd, check=check, capture_output=True)


def git(root, *args):
    return run('git', *args, cwd=root).stdout


def api(path):
    return json.loads(run('gh', 'api', path).stdout)


def policy_at(root):
    value = json.loads((root / 'platform-sync.json').read_text())
    if (value['source_repository'], value['destination_repository'], value['base_branch']) != (SOURCE, DESTINATION, 'main'):
        raise ValueError('Unexpected platform synchronization destination')
    return value


def safe_path(name):
    path = Path(name)
    return (not path.is_absolute() and '..' not in path.parts and
            path.name != 'AGENTS.md' and path.suffix.lower() not in
            {'.sav', '.p12', '.pfx', '.mobileprovision', '.jks', '.keystore'})


def selected(name, policy):
    return safe_path(name) and not name.endswith(('.plist.in', '.entitlements.in')) and (name in policy['allowed_paths'] or
        (Path(name).suffix in policy['allowed_new_extensions'] and
         any(name.startswith(prefix) for prefix in policy['allowed_new_prefixes'])))


def blob(root, revision, name):
    entry = git(root, 'ls-tree', revision, '--', name).decode().strip()
    if not entry:
        return None, None
    mode, kind, obj = entry.split('\t')[0].split()
    if kind != 'blob' or mode not in {'100644', '100755'}:
        raise ValueError('Unsupported file type')
    data = git(root, 'cat-file', 'blob', obj)
    if len(data) > 2 * 1024 * 1024 or b'\0' in data:
        raise ValueError('Not a platform text file')
    return data.decode('utf-8'), mode


def merge_text(ours, base, theirs):
    with tempfile.TemporaryDirectory(prefix='platform-merge-') as area:
        files = []
        for name, value in [('current', ours), ('base', base), ('upstream', theirs)]:
            path = Path(area) / name
            path.write_text(value)
            files.append(str(path))
        result = run('git', 'merge-file', '-p', '-L', 'Unbound', '-L', 'platform baseline',
                     '-L', 'Shipwright platform update', *files, check=False)
        if result.returncode < 0 or result.returncode > 127:
            raise ValueError('Three-way merge failed')
        return result.stdout.decode('utf-8') if result.returncode == 0 else None


def prepare(root, base, target, release, policy, verified_ancestry=False):
    # A rewritten upstream history needs deliberate re-baselining, not a giant import.
    if not verified_ancestry and run('git', 'merge-base', '--is-ancestor', base, target, cwd=root, check=False).returncode:
        raise ValueError('Upstream history diverged; platform baseline needs review')
    names = git(root, 'diff', '--name-only', '--no-renames', '-z', base, target).decode().split('\0')
    report = {'schema_version': 1, 'source_repository': SOURCE, 'base_commit': base,
              'proposed_commit': target, 'release': release['tag_name'],
              'release_url': release['html_url'], 'applied_paths': [], 'conflict_paths': [],
              'manual_paths': [], 'private_paths_omitted': 0,
              'validation': 'Pending mobile builds, device checks, and reviewer approval. The verified baseline is unchanged.'}
    patches = []
    for name in filter(None, names):
        if not safe_path(name):
            report['private_paths_omitted'] += 1
            continue
        if not selected(name, policy):
            report['manual_paths'].append(name)
            continue
        path = root / name
        components = Path(name).parts
        if any(root.joinpath(*components[:i]).is_symlink() for i in range(1, len(components) + 1)):
            report['manual_paths'].append(name)
            continue
        try:
            previous, _ = blob(root, base, name)
            incoming, mode = blob(root, target, name)
            current, _ = blob(root, 'HEAD', name)
        except (ValueError, UnicodeDecodeError):
            report['manual_paths'].append(name)
            continue
        if current == incoming:
            continue
        if current == previous:
            merged = incoming
        elif current is None or incoming is None or previous is None:
            merged = None
            report['conflict_paths'].append(name)
        else:
            merged = merge_text(current, previous, incoming)
            if merged is None:
                report['conflict_paths'].append(name)
        if name in report['conflict_paths']:
            patches.extend(difflib.unified_diff((previous or '').splitlines(keepends=True),
                           (incoming or '').splitlines(keepends=True), fromfile='a/' + name, tofile='b/' + name))
            continue
        if merged is None:  # Unmodified local file deleted upstream.
            if path.exists():
                path.unlink()
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(merged)
            if current is None:
                path.chmod(0o755 if mode == '100755' else 0o644)
        report['applied_paths'].append(name)
    (root / 'platform-update.json').write_text(json.dumps(report, indent=2) + '\n')
    if patches:
        (root / 'platform-update.patch').write_text(''.join(patches))
    return report


def verify_write(root, resource):
    if FORBIDDEN.search(resource) or os.environ.get('GITHUB_REPOSITORY') != DESTINATION or os.environ.get('GITHUB_REPOSITORY_OWNER') != 'linkzenic' or os.environ.get('GITHUB_ACTOR') != 'linkzenic':
        raise ValueError('Unexpected automation identity, destination, or resource')
    # This is the repository-scoped Actions installation, not another personal account.
    repo = api('repos/' + DESTINATION)
    if repo['id'] != 1490990540 or repo['full_name'] != DESTINATION or repo['owner']['login'] != 'linkzenic':
        raise ValueError('Repository ownership changed')
    remote = git(root, 'remote', 'get-url', 'origin').decode().strip().removesuffix('.git')
    if remote != 'https://github.com/' + DESTINATION:
        raise ValueError('Unexpected Git push destination')
    return repo


def publish(root, branch, target, report, existing=False):
    # No force pushes: a reviewer may have adapted the generated branch.
    title = 'Update shared Shipwright platforms'
    if not existing:
        git(root, 'config', 'user.name', 'github-actions[bot]')
        git(root, 'config', 'user.email', '41898282+github-actions[bot]@users.noreply.github.com')
        git(root, 'switch', '-c', branch)
        paths = report['applied_paths'] + ['platform-update.json']
        if (root / 'platform-update.patch').exists():
            paths.append('platform-update.patch')
        git(root, 'add', '--', *paths)
        git(root, 'commit', '-m', title)
        verify_write(root, branch)
        git(root, 'push', 'origin', 'HEAD:refs/heads/' + branch)
    body = (f"Updates shared platform code from [{report['release']}]({report['release_url']}).\n\n"
            f"Applied {len(report['applied_paths'])} files; {len(report['conflict_paths'])} need conflict resolution "
            f"and {len(report['manual_paths'])} changed files need scope review. Details are in `platform-update.json`; "
            "conflicting files are left intact, with an upstream patch for reference.\n\n"
            "Before merging: resolve the outstanding platform changes, run the relevant Android/iOS/tvOS checks, "
            "verify affected behavior on hardware, and update `platform-baseline.json`. "
            "Preserve Unbound's engine, mod API, quest saves, branding and bundled support.\n\n"
            "This workflow does not merge PRs, build desktop ports, publish releases, or install apps.")
    with tempfile.TemporaryDirectory(prefix='platform-pr-') as area:
        path = Path(area) / 'body.md'
        path.write_text(body)
        verify_write(root, title)
        result = run('gh', 'pr', 'create', '--repo', DESTINATION, '--base', 'main', '--head', branch,
                     '--draft', '--title', title, '--body-file', str(path))
        print(result.stdout.decode().strip())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--publish', action='store_true')
    args = parser.parse_args()
    root = Path(git(Path.cwd(), 'rev-parse', '--show-toplevel').decode().strip())
    policy = policy_at(root)
    baseline = json.loads((root / 'platform-baseline.json').read_text())
    if baseline['repository'] != SOURCE or not re.fullmatch(r'[0-9a-f]{40}', baseline['commit']):
        raise ValueError('Invalid verified platform baseline')
    release = api('repos/' + SOURCE + '/releases/latest')
    if release['draft'] or release['prerelease'] or not release['html_url'].startswith('https://github.com/' + SOURCE + '/releases/tag/'):
        raise ValueError('Expected a published stable platform release')
    tag = release['tag_name']
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._/-]{0,127}', tag) or '..' in tag:
        raise ValueError('Unsupported release tag')
    resolved = api('repos/' + SOURCE + '/commits/' + quote(tag, safe=''))['sha']
    if not re.fullmatch(r'[0-9a-f]{40}', resolved):
        raise ValueError('Invalid platform release commit')
    pending = baseline.get('pending_platform_update', {})
    if pending.get('commit') == resolved and pending.get('source_integration') == 'complete':
        print('This platform release is integrated and awaiting hardware verification; no duplicate PR needed.')
        return
    if resolved == baseline['commit']:
        print('Already tracking the latest stable Shipwright platform release: ' + tag)
        return
    url = 'https://github.com/' + SOURCE + '.git'
    target = resolved
    branch = 'platform-updates/' + target[:12]
    prs = api('repos/' + DESTINATION + '/pulls?state=open&per_page=100')
    if any(pr['head']['ref'].startswith('platform-updates/') and pr['head']['repo'] and pr['head']['repo']['full_name'] == DESTINATION for pr in prs):
        print('A platform update PR is already under review; leaving its branch untouched.')
        return
    reviewed = api('repos/' + DESTINATION + '/pulls?state=all&head=linkzenic:' + branch + '&per_page=100')
    if reviewed:
        print('This release already has an update PR; preserving the reviewer decision.')
        return
    # Recover a previous run that pushed successfully but could not open its PR.
    remote_branch = run('gh', 'api', 'repos/' + DESTINATION + '/git/ref/heads/' + branch, check=False)
    if remote_branch.returncode == 0:
        contents = api('repos/' + DESTINATION + '/contents/platform-update.json?ref=' + branch)
        report = json.loads(base64.b64decode(contents['content']))
        if report.get('source_repository') != SOURCE or report.get('proposed_commit') != target or report.get('base_commit') != baseline['commit']:
            raise ValueError('Existing proposal branch needs manual review; it was not overwritten')
        report['release'], report['release_url'] = tag, release['html_url']
        if args.publish:
            publish(root, branch, target, report, existing=True)
        else:
            print('Existing proposal branch can be resumed without a force push: ' + branch)
        return
    if b'HTTP 404' not in remote_branch.stderr:
        remote_branch.check_returncode()
    if git(root, 'status', '--porcelain', '--untracked-files=no').strip():
        raise ValueError('Platform updates require a clean checkout')
    # Fetch only the two release snapshots, after checking for an existing PR.
    ancestry = api('repos/' + SOURCE + '/compare/' + baseline['commit'] + '...' + resolved)
    if ancestry['merge_base_commit']['sha'] != baseline['commit']:
        raise ValueError('Upstream history diverged; platform baseline needs review')
    git(root, '-c', 'http.https://github.com/.extraheader=', 'fetch', '--no-tags', '--depth=1', url, 'refs/tags/' + tag)
    if git(root, 'rev-parse', 'FETCH_HEAD^{commit}').decode().strip() != target:
        raise ValueError('Release tag changed while preparing the update')
    git(root, '-c', 'http.https://github.com/.extraheader=', 'fetch', '--no-tags', '--depth=1', url, baseline['commit'])
    report = prepare(root, baseline['commit'], target, release, policy, verified_ancestry=True)
    git(root, 'diff', '--check')
    # Audit all generated bytes as well as tracked source, before any remote write.
    with tempfile.TemporaryDirectory(prefix='platform-audit-') as area:
        inputs = ['platform-update.json']
        if (root / 'platform-update.patch').exists():
            inputs.append('platform-update.patch')
        inputs.extend(name for name in report['applied_paths'] if (root / name).exists())
        run('python3', 'scripts/verify-release-privacy.py', '--source', '.', *inputs,
            '--report', str(Path(area) / 'privacy.json'), cwd=root)
    if args.publish:
        publish(root, branch, target, report)
    else:
        print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
