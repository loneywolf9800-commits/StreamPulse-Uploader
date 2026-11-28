"""Open official upload pages in the user's ordinary Chrome, without automation."""
import os
import shutil
import subprocess
from pathlib import Path

URLS = {'YouTube': 'https://studio.youtube.com/', 'TikTok': 'https://www.tiktok.com/tiktokstudio/upload'}

def chrome_path():
    candidates = [shutil.which('chrome.exe')]
    if os.name == 'nt':
        import winreg
        for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
            for view in (0, winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
                try:
                    with winreg.OpenKey(hive, r'SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\chrome.exe', 0, winreg.KEY_READ | view) as key:
                        candidates.append(winreg.QueryValue(key, None))
                except OSError:
                    pass
    for env in ('LOCALAPPDATA', 'PROGRAMFILES', 'PROGRAMFILES(X86)'):
        if os.environ.get(env):
            candidates.append(str(Path(os.environ[env]) / 'Google/Chrome/Application/chrome.exe'))
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return candidate
    raise FileNotFoundError('Google Chrome не найден. Установите Chrome.')

def open_studio(platform):
    return subprocess.Popen([chrome_path(), URLS[platform]])


def open_account(platform):
    url = {"YouTube":"https://studio.youtube.com/", "TikTok":"https://www.tiktok.com/tiktokstudio"}[platform]
    return subprocess.Popen([chrome_path(), url])
