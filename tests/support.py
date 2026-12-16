"""Fixtures of test_review.py: a test case with a temporary tree and a folder of fake programs, a loopback
GitHub that records every request, and a helper that writes an executable file."""
import http.server
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.parse
from pathlib import Path

PROGRAM = Path(__file__).resolve().parents[1] / "bin" / "review"


def write_exec(path, text):
    """Writes `text` to `path` (folders made as needed) with mode 0755 and returns the path as a string."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    path.chmod(0o755)
    return str(path)


def as_bytes(body):
    """A route's body on the wire: bytes as they are, text encoded, anything else as JSON."""
    if isinstance(body, bytes):
        return body
    return (body if isinstance(body, str) else json.dumps(body)).encode()


class Base(unittest.TestCase):
    """A temporary tree `root` with a folder `fakes` of fake programs (first on PATH), an empty `tmp` that is the
    program's temporary folder, and `table_file`, the place the table seam names."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="review-")).resolve()
        self.fakes = self.root / "fakes"
        self.fakes.mkdir()
        self.tmp = self.root / "tmp"
        self.tmp.mkdir()
        self.table_file = self.root / "review" / "reviewers.json"

    def tearDown(self):
        for folder, dirs, _ in os.walk(self.root):  # a test may leave a folder unreadable
            for d in (os.path.join(folder, name) for name in dirs):
                if not os.path.islink(d):
                    os.chmod(d, 0o700)
        shutil.rmtree(self.root)

    def env(self, **more):
        """A program's environment under test: the fakes first on PATH, the table seam, the temporary folder."""
        path = "%s:/usr/bin:/bin" % self.fakes
        env = {"PATH": path, "LC_ALL": "C", "REVIEW_TABLE": str(self.table_file), "TMPDIR": str(self.tmp)}
        env.update((key, str(value)) for key, value in more.items())
        return env

    def prog(self, *args, stdin=None, env=None, timeout=60, program=PROGRAM):
        """Runs the program with `args` under env() unless `env` is given, `stdin` as text (none is end of file),
        in the root, with a time limit. Returns the CompletedProcess (text, errors replaced)."""
        try:
            return subprocess.run([sys.executable, "-I", str(program)] + [str(a) for a in args], input=stdin or "",
                                  cwd=self.root, env=self.env() if env is None else env, capture_output=True,
                                  text=True, errors="replace", timeout=timeout)
        except subprocess.TimeoutExpired:
            raise AssertionError("the program ran past %s seconds" % timeout) from None

    def fake(self, name, script):
        """Writes <fakes>/NAME: a sh program logging `NAME ARGS...` as a line of <fakes>/calls.log, then `script`."""
        prelude = "#!/bin/sh\nprintf '%%s\\n' \"%s${*:+ $*}\" >>'%s'\n" % (name, self.fakes / "calls.log")
        return write_exec(self.fakes / name, prelude + script)

    def calls(self, name):
        """The calls.log lines of fake NAME, `NAME ARGS...`, in order; none when it never ran."""
        log = self.fakes / "calls.log"
        lines = log.read_text().splitlines() if log.exists() else []
        return [line for line in lines if line == name or line.startswith(name + " ")]

    def write(self, relpath, text, mode=0o644):
        """Writes `text` to ROOT/RELPATH (folders made as needed) with `mode` and returns the Path."""
        path = self.root / relpath
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        path.chmod(mode)
        return path


class FakeGitHub:
    """A loopback GitHub: `url` is its base; answer() sets a route; `requests` lists every (method, path, headers,
    body) it saw, the headers as the request's HTTPMessage; an unrouted request gets 404 and `{}`; close() stops it.
    One request is served at a time and a client that stalls is dropped after 5 seconds. page() cuts a list as
    GitHub pages it."""

    def __init__(self):
        self.routes = {}
        self.requests = []
        fake = self

        class Handler(http.server.BaseHTTPRequestHandler):
            timeout = 5

            def log_message(self, *args):
                pass  # `requests` has it all

            def do_GET(self):
                fake.serve(self)

            do_POST = do_PUT = do_PATCH = do_DELETE = do_GET

        self.server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        self.url = "http://127.0.0.1:%d" % self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def answer(self, method, path, status, body=None, headers=None):
        """Routes METHOD PATH (exact, or every path under it when PATH ends in /) to STATUS, BODY (JSON data, or
        text and bytes as they are) and HEADERS. STATUS may instead be a function of (method, path with its query,
        body text) that returns (status, body) or (status, body, headers)."""
        self.routes[(method, path)] = status if callable(status) else (status, body, headers)

    def route(self, method, path):
        """The route of a request, matched without the query string; the longest prefix wins."""
        bare = path.split("?")[0]
        hits = [p for m, p in self.routes if m == method and (p == bare or (p.endswith("/") and bare.startswith(p)))]
        return self.routes[(method, max(hits, key=len))] if hits else (404, {}, None)

    def page(self, items, path):
        """(the items of the page PATH's query asks, the headers): `page` and `per_page` as GitHub reads them (1
        and 30 when absent, per_page at most 100), and a Link field naming the next and last pages while one is
        left."""
        bare, _, query = path.partition("?")
        asked = dict(urllib.parse.parse_qsl(query))
        number, size = int(asked.get("page", 1)), min(int(asked.get("per_page", 30)), 100)
        last = max(1, -(-len(items) // size))

        def at(n):
            return "<%s%s?%s>" % (self.url, bare, urllib.parse.urlencode(dict(asked, page=n, per_page=size)))
        link = {} if number >= last else {"Link": '%s; rel="next", %s; rel="last"' % (at(number + 1), at(last))}
        return list(items[(number - 1) * size:number * size]), link

    def serve(self, h):
        body = h.rfile.read(int(h.headers.get("Content-Length") or 0)).decode(errors="replace")
        self.requests.append((h.command, h.path, h.headers, body))
        found = self.route(h.command, h.path)
        status, answer, headers = (tuple(found(h.command, h.path, body)) + (None,))[:3] if callable(found) else found
        data = b"" if answer is None else as_bytes(answer)
        h.send_response(status)
        h.send_header("Content-Type", "application/json")
        for name, value in (headers or {}).items():
            h.send_header(name, value)
        h.send_header("Content-Length", str(len(data)))
        h.end_headers()
        h.wfile.write(data)

    def close(self):
        self.server.shutdown()
        self.server.server_close()
