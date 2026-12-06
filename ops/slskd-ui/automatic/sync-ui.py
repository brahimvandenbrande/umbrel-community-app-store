#!/usr/bin/env python3
"""Serve the installed image's own UI with the standalone notification policy."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
import uuid

APP = Path.home() / 'umbrel/app-data/needle-slskd/data/app'
POLICY = Path(__file__).with_name('notifications.js')


def find_source(app=APP, proc_root=Path('/proc')):
    """Only trust the slskd container that has our application's config mounted."""
    matches = []
    for proc in proc_root.iterdir():
        if not proc.name.isdigit():
            continue
        try:
            candidate = (proc.stat().st_uid == os.getuid()
                         and (proc / 'comm').read_text().strip() == 'slskd'
                         and 'docker-' in (proc / 'cgroup').read_text())
        except (OSError, ValueError):
            continue
        if not candidate:
            continue
        try:
            if os.path.samefile(proc / 'root/app/slskd.yml', app / 'slskd.yml'):
                matches.append(proc / 'root/slskd/wwwroot')
        except FileNotFoundError:
            continue  # Container exited while checking.
        except OSError as error:
            raise RuntimeError('Cannot verify candidate slskd container mount') from error
    if not matches:
        return None  # Intentionally stopped or currently being upgraded.
    if len(matches) != 1:
        raise RuntimeError('Multiple matching slskd processes; refusing to choose a UI')
    return matches[0]


def sync(source, destination, policy):
    """Publish a complete generation, then atomically switch the stable symlink."""
    original = (source / 'index.html').read_bytes()
    manifest = source / 'asset-manifest.json'
    manifest_bytes = manifest.read_bytes() if manifest.exists() else b''
    script = policy.read_bytes()
    fingerprint = hashlib.sha256(original + manifest_bytes + script).hexdigest()
    generations = destination / 'generations'
    target = generations / fingerprint
    current = destination / 'automatic'
    link_target = Path('generations') / fingerprint
    if current.is_symlink() and current.readlink() == link_target and (target / 'index.html').is_file():
        return False

    html = original.decode('utf-8')
    script_name = f'slskd-notifications.{hashlib.sha256(script).hexdigest()[:16]}.js'
    script_tag = f'<script defer src="./{script_name}"></script>'
    if html.count('</head>') == 1:
        html = html.replace('</head>', script_tag + '</head>')
    elif html.count('</body>') == 1:
        html = html.replace('</body>', script_tag + '</body>')
    else:
        # Prefer the new upstream UI to freezing an incompatible old UI.
        print('WARNING: Unknown index format; serving current upstream UI without notification policy', flush=True)
    generations.mkdir(parents=True, exist_ok=True)
    if current.exists() and not current.is_symlink():
        raise RuntimeError('Automatic UI path is not a symlink; refusing to replace it')
    if not target.exists():
        staging = Path(tempfile.mkdtemp(prefix='.staging-', dir=generations))
        try:
            shutil.copytree(source, staging, dirs_exist_ok=True)
            # Detect replacement while copying during a container update.
            if ((source / 'index.html').read_bytes() != original
                    or (manifest.exists() and manifest.read_bytes() != manifest_bytes)):
                raise RuntimeError('Upstream UI changed during copy; retrying next check')
            (staging / script_name).write_bytes(script)
            (staging / 'index.html').write_text(html, encoding='utf-8')
            (staging / 'slskd-ui-generation.json').write_text(json.dumps({
                'fingerprint': fingerprint,
                'upstream_index_sha256': hashlib.sha256(original).hexdigest(),
                'policy_sha256': hashlib.sha256(script).hexdigest(),
            }) + '\n')
            staging.rename(target)
        finally:
            if staging.exists():
                shutil.rmtree(staging)
    pending = destination / ('.automatic-' + uuid.uuid4().hex)
    try:
        pending.symlink_to(link_target)
        pending.replace(current)
    finally:
        pending.unlink(missing_ok=True)
    # Keep two prior generations for diagnosis/rollback; never prune the active one.
    old = sorted((p for p in generations.iterdir() if p != target and not p.name.startswith('.')),
                 key=lambda p: p.stat().st_mtime, reverse=True)
    for path in old[2:]:
        shutil.rmtree(path)
    print(f'Published installed slskd UI with notification policy: {fingerprint[:16]}', flush=True)
    return True


def main():
    source = find_source()
    if source is not None:
        sync(source, APP / 'web-ui', POLICY)


if __name__ == '__main__':
    main()
