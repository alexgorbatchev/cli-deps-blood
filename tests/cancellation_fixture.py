"""Run bounded, local subprocesses that expose cancellation boundaries to tests."""

import fcntl
import os
from pathlib import Path
import signal
import subprocess
import sys
import time


def hold(root):
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
    with (root / "lock").open("w") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        (root / "started").touch()
        time.sleep(5)


def block(root):
    # Keep the lock in a descendant that does not own either captured stream.
    child = subprocess.Popen(
        [sys.executable, __file__, "hold", str(root)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        child.wait(timeout=6)
    finally:
        if child.poll() is None:
            child.kill()
            child.wait()
    print("2.1.0")


mode = sys.argv[1]
root = Path(sys.argv[2])
if mode == "hold":
    hold(root)
elif mode == "unlocked":
    with (root / "lock").open() as handle:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
elif mode == "manager":
    def terminate(*_):
        (root / "terminated").touch()
        sys.exit(1)

    signal.signal(signal.SIGTERM, terminate)
    (root / "started").touch()
    deadline = time.monotonic() + 5
    while not (root / "continue").exists() and time.monotonic() < deadline:
        time.sleep(0.01)
    if not (root / "continue").exists():
        sys.exit(8)
    (root / "finished").touch()
    sys.exit(7)
elif mode == "second-probe" and not (root / "first").exists():
    (root / "first").touch()
    print("2.1.0")
elif mode == "download":
    curl = sys.argv[3:]
    output = Path(curl[curl.index("--output") + 1])
    if output.name != ".archive":
        os.execv(curl[0], curl)
    output.write_bytes(b"partial")
    block(root)
else:
    block(root)
