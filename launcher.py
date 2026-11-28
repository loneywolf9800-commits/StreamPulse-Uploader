"""Update before launching the GUI; keep the updater separate from the running GUI."""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)


def main():
    import msvcrt
    with open(ROOT / '.launch.lock', 'a+b') as lock:
        lock.seek(0)
        if not lock.read(1):
            lock.write(b'0')
            lock.flush()
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            print('StreamPulse is already running. Close it before updating.')
            return 1
        try:
            while True:
                result = subprocess.run([sys.executable, 'updater.py'], check=False)
                if '--check-only' in sys.argv:
                    return result.returncode
                code = subprocess.call([sys.executable, 'app.py'])
                if code != 23:
                    return code
        finally:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


if __name__ == '__main__':
    raise SystemExit(main())
