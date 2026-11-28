"""StreamPulse update client. Only downloads from the configured public repository."""
import base64
import hashlib
import json
import os
import re
import shutil
import tempfile
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = 'loneywolf9800-commits/StreamPulse-Uploader'
ALLOWED = set('app.py bridge.py browser.py ai.py ai_ui.py ui_theme.py updater.py launcher.py START.bat UPDATE.bat AI_SETUP.bat AI_SPEECH_SETUP.bat requirements.txt README_ACCOUNTS.txt README_UPDATE.txt chrome_extension/manifest.json chrome_extension/popup.html chrome_extension/popup.js'.split())
LIMIT = 8 * 1024 * 1024


def fetch(path, ref):
    quoted = urllib.parse.quote(path, safe='/')
    raw = f'https://raw.githubusercontent.com/{REPO}/{ref}/{quoted}'
    api = f'https://api.github.com/repos/{REPO}/contents/{quoted}?ref={ref}'
    def get(url):
        req = urllib.request.Request(url, headers={'User-Agent': 'StreamPulseUpdater/1', 'Cache-Control': 'no-cache'})
        with urllib.request.urlopen(req, timeout=8) as response:
            if not response.geturl().startswith(('https://raw.githubusercontent.com/', 'https://api.github.com/')):
                raise ValueError('Unexpected download host')
            data = response.read(LIMIT + 1)
            if len(data) > LIMIT:
                raise ValueError('Download too large')
            return data
    try:
        return get(raw)
    except Exception:
        payload = json.loads(get(api))
        if payload.get('encoding') != 'base64':
            raise ValueError('Unsupported GitHub response')
        return base64.b64decode(payload['content'])


def version(value):
    if not isinstance(value, str) or not re.fullmatch(r'\d{1,5}\.\d{1,5}\.\d{1,5}', value):
        raise ValueError('Invalid version')
    return tuple(map(int, value.split('.')))


def check(root=ROOT, download=fetch):
    root = Path(root).resolve()
    marker = root / 'VERSION.txt'
    current = marker.read_text(encoding='utf-8').strip()
    manifest = json.loads(download('updates.json', 'main'))
    target = manifest['version']
    if version(target) <= version(current):
        return f'Version {current} is up to date.'
    commit = manifest['commit']
    files = manifest['files']
    if not re.fullmatch(r'[a-f0-9]{40}', commit) or not isinstance(files, dict) or not files or not set(files) <= ALLOWED:
        raise ValueError('Invalid update manifest')
    if version(current) < version(manifest.get('base_version', '0.3.4')):
        raise ValueError('Install the base package first')
    with tempfile.TemporaryDirectory(prefix='pulse-stage-', dir=root) as temp:
        stage = Path(temp)
        for name, digest in files.items():
            if not isinstance(digest, str) or not re.fullmatch(r'[a-f0-9]{64}', digest):
                raise ValueError('Invalid checksum')
            data = download(name, commit)
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError('Checksum mismatch: ' + name)
            dest = stage / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
        (stage / 'VERSION.txt').write_text(target + '\n', encoding='utf-8')
        names = list(files) + ['VERSION.txt']
        backup = root / 'update_backups' / datetime.now().strftime('%Y%m%d-%H%M%S-%f')
        backup.mkdir(parents=True)
        existed = set()
        for name in names:
            dest = root / name
            if not dest.resolve().is_relative_to(root):
                raise ValueError('Unsafe path')
            if dest.exists():
                old = backup / name
                old.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(dest, old)
                existed.add(name)
        installed = []
        try:
            for name in names:
                dest = root / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                os.replace(stage / name, dest)
                installed.append(name)
        except Exception:
            for name in reversed(installed):
                if name in existed:
                    shutil.copy2(backup / name, root / name)
                else:
                    (root / name).unlink(missing_ok=True)
            raise
    return f'Updated {current} -> {target}. Backup: {backup}'


if __name__ == '__main__':
    try:
        print(check(), flush=True)
    except Exception as exc:
        print('Update unavailable: ' + str(exc), flush=True)
        raise SystemExit(1)
