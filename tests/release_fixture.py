"""Serve synthetic release assets on an ephemeral loopback port."""

import hashlib
import io
from pathlib import Path
import sys
import tarfile
import zipfile
from http.server import BaseHTTPRequestHandler
from socketserver import TCPServer

PROGRAM = b'#!/bin/sh\nprintf "%s\\n" "fixture-tool version 2.1.0"\n'
OLD_PROGRAM = PROGRAM.replace(b"2.1.0", b"1.0.0")
PROBE_PROGRAM = b'#!/bin/sh\nexec "$@"\n'
RELEASES = "/fixtures/tools/releases"
MARKERS = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def tar_gzip():
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as archive:
        info = tarfile.TarInfo("dist/fixture-tool")
        info.size = len(PROGRAM)
        archive.addfile(info, io.BytesIO(PROGRAM))
    return buffer.getvalue()


def self_update_archive():
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as archive:
        info = tarfile.TarInfo("app")
        info.size = len(PROGRAM)
        archive.addfile(info, io.BytesIO(PROGRAM))
    return buffer.getvalue()


def zip_tree(conflict=False):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("yt-dlp_macos", PROGRAM)
        archive.writestr("_internal/library", "synthetic")
        if conflict:
            archive.writestr("_internal/LIBRARY", "ambiguous")
        link = zipfile.ZipInfo("_internal/link")
        link.create_system = 3
        link.external_attr = 0o120777 << 16
        archive.writestr(link, "library")
    return buffer.getvalue()


ASSETS = {
    "fixture-tool.tar.gz": tar_gzip(),
    "yt-dlp_macos.zip": zip_tree(),
    "raw": PROGRAM,
    "conflict.zip": zip_tree(conflict=True),
    "outdated": OLD_PROGRAM,
    "slow": PROGRAM,
    "probe": PROBE_PROGRAM,
}
MANIFEST = "".join(
    f"{hashlib.sha256(data).hexdigest()}  {name}\n"
    for name, data in ASSETS.items()
).encode()


class Handler(BaseHTTPRequestHandler):
    def do_HEAD(self):
        if MARKERS and self.path == "/fixtures/slow-tags/releases/latest":
            self.park("tag")
            return
        if self.path == RELEASES + "/latest":
            self.send_response(302)
            self.send_header("Location", RELEASES + "/tag/v2.1.0")
            self.end_headers()
        else:
            self.send_error(404)

    def do_GET(self):
        prefix = RELEASES + "/download/v2.1.0/"
        if not self.path.startswith(prefix):
            self.send_error(404)
            return
        name = self.path[len(prefix):]
        data = MANIFEST if name == "SHA2-256SUMS" else ASSETS.get(name)
        # A program published under its own name rather than the repository's.
        if name.startswith("app_2.1.0_") and name.endswith(".tar.gz"):
            data = self_update_archive()
        if data is None:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if MARKERS and name == "slow":
            self.wfile.write(data[:1])
            self.wfile.flush()
            self.park("asset")
            return
        self.wfile.write(data)

    def park(self, name):
        (MARKERS / f"{name}-started").touch()
        self.connection.settimeout(6)
        try:
            if not self.connection.recv(1):
                (MARKERS / f"{name}-closed").touch()
        except ConnectionResetError:
            (MARKERS / f"{name}-closed").touch()
        except TimeoutError:
            pass

    def log_message(self, *_):
        pass


with TCPServer(("127.0.0.1", 0), Handler) as server:
    print(server.server_address[1], flush=True)
    server.serve_forever()
