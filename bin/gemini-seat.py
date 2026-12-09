#!/usr/bin/env python3
"""The Gemini reviewer seat (CR-51 in docs/codex-review-acs.md; harness item 13). Standard library only.

Usage: gemini-seat.py --worktree DIR --model M --effort low|medium|high --usage-out FILE [--max-tokens N] [--max-calls
N] [--cap SECONDS]
The protocol and the brief come on standard input, the key on file descriptor 3; the review goes to standard output,
one usage line to FILE.
Exit: 0 done; 2 usage; 3 over the time cap; 4 model not offered; 5 failed.
The model has three read-only tools (read_file, grep, glob) confined to the worktree and this program's working
directory, and no shell."""
import argparse
import fnmatch
import json
import os
import re
import signal
import socket
import sys
import time
import urllib.error
import urllib.request

API_HOST = "generativelanguage.googleapis.com"
READ_CAP, GREP_CAP, GLOB_CAP = 200000, 200, 500
# Unverified against the API: the first live answer settles the field names.
EFFORT_TABLE = {
    "low": {"thinkingLevel": "low"},
    "medium": {"thinkingLevel": "medium"},
    "high": {"thinkingLevel": "high"},
}
SUMS = ("promptTokenCount", "candidatesTokenCount", "thoughtsTokenCount", "toolUsePromptTokenCount",
        "cachedContentTokenCount", "totalTokenCount")
TOOLS = [{"functionDeclarations": [
    {"name": "read_file",
     "description": "Read a text file (path relative to the working directory or the worktree; optional start line "
                    "and line count).",
     "parameters": {"type": "OBJECT", "required": ["path"],
                    "properties": {"path": {"type": "STRING"}, "offset": {"type": "INTEGER"},
                                   "limit": {"type": "INTEGER"}}}},
    {"name": "grep", "description": "Search files with a regular expression; optional path.",
     "parameters": {"type": "OBJECT", "required": ["pattern"],
                    "properties": {"pattern": {"type": "STRING"}, "path": {"type": "STRING"}}}},
    {"name": "glob", "description": "List files matching a glob pattern such as src/**/*.py.",
     "parameters": {"type": "OBJECT", "properties": {"pattern": {"type": "STRING"}}, "required": ["pattern"]}},
]}]


class Stop(Exception):
    def __init__(self, code, status, msg):
        super().__init__(msg)
        self.code, self.status, self.msg = code, status, msg


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


class Seat:
    def __init__(self, a, key):
        self.a, self.key = a, key
        self.deadline = time.monotonic() + a.cap
        self.base = a.api_base or "https://" + API_HOST
        # empty ProxyHandler: an ambient HTTPS_PROXY would carry the key through another host
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect)
        self.sums = {k: 0 for k in SUMS}
        self.calls = 0
        self.roots = [os.path.realpath(a.worktree), os.path.realpath(os.getcwd())]

    def scrub(self, s):
        return str(s).replace(self.key, "***") if self.key else str(s)

    def http(self, method, path, body=None):
        for attempt in range(3):
            left = self.deadline - time.monotonic()
            if left <= 0:
                raise Stop(3, "hung", "over the time cap")
            data = None if body is None else json.dumps(body).encode()
            req = urllib.request.Request(self.base + path, data=data, method=method,
                                         headers={"x-goog-api-key": self.key, "Content-Type": "application/json"})
            try:
                with self.opener.open(req, timeout=left) as r:
                    return json.loads(r.read().decode("utf-8", "replace"))
            except urllib.error.HTTPError as e:
                if e.code in (301, 302, 303, 307, 308):
                    raise Stop(5, "failed", "the host answered with a redirect; refused")
                if e.code in (429, 503) and attempt < 2:
                    time.sleep(min(5 * (attempt + 1), max(0, self.deadline - time.monotonic())))
                    continue
                try:
                    msg = json.loads(e.read().decode("utf-8", "replace"))["error"]["message"]
                except Exception:
                    msg = ""
                raise Stop(5, "failed", "HTTP %d: %s" % (e.code, self.scrub(msg)[:300]))
            except (socket.timeout, TimeoutError):
                if time.monotonic() >= self.deadline - 0.05:
                    raise Stop(3, "hung", "over the time cap")
                raise Stop(5, "failed", "the host did not answer in time")
            except (urllib.error.URLError, OSError, ValueError) as e:
                if time.monotonic() >= self.deadline - 0.05:
                    raise Stop(3, "hung", "over the time cap")
                raise Stop(5, "failed", "the call failed: " + self.scrub(getattr(e, "reason", e)))
        raise Stop(5, "failed", "the host stayed busy")

    def check_model(self):
        token, want = "", "models/" + self.a.model
        while True:
            r = self.http("GET", "/v1beta/models?pageSize=1000" + ("&pageToken=" + token if token else ""))
            for m in r.get("models", []):
                if m.get("name") == want and "generateContent" in m.get("supportedGenerationMethods", []):
                    return
            token = r.get("nextPageToken", "")
            if not token:
                raise Stop(4, "not-offered", "the model %s is not offered with generateContent" % self.a.model)

    def add_usage(self, r):
        u = r.get("usageMetadata") or {}
        for k in SUMS:
            v = u.get(k, 0)
            self.sums[k] += v if isinstance(v, int) and v >= 0 else 0
        if self.sums["totalTokenCount"] > self.a.max_tokens:
            raise Stop(5, "failed", "more than %d tokens used" % self.a.max_tokens)

    def inside(self, real):
        return any(real == r or real.startswith(r + os.sep) for r in self.roots)

    def resolve(self, p):
        """(real path, None) or (None, error text): relative to the working directory first, then the
        worktree; the real path must lie inside a root."""
        if not isinstance(p, str) or not p or "\0" in p:
            return None, "refused: no usable path"
        cands = [p] if os.path.isabs(p) else [os.path.join(os.getcwd(), p), os.path.join(self.a.worktree, p)]
        for c in cands:
            if os.path.lexists(c):
                real = os.path.realpath(c)
                if not self.inside(real):
                    return None, "refused: the path is outside the worktree and the working directory"
                return real, None
        return None, "not found"

    def t_read_file(self, args):
        real, err = self.resolve(args.get("path"))
        if err:
            return {"error": err}
        if not os.path.isfile(real):
            return {"error": "not a file"}
        off, lim = args.get("offset", 0), args.get("limit", 0)
        off = off if isinstance(off, int) and off > 0 else 0
        lim = lim if isinstance(lim, int) and lim > 0 else None
        out, size, cut = [], 0, False
        with open(real, "rb") as f:
            for n, raw in enumerate(f):
                if n < off:
                    continue
                if lim is not None and len(out) >= lim:
                    break
                if size + len(raw) > READ_CAP:
                    raw, cut = raw[:READ_CAP - size], True
                out.append(raw)
                size += len(raw)
                if cut:
                    break
        text = b"".join(out).decode("utf-8", "replace")
        if text.endswith("\n"):
            text = text[:-1]
        return {"content": text, "truncated": cut}

    def files_under(self, real):
        if os.path.isfile(real):
            yield real
            return
        for d, dirs, names in os.walk(real, followlinks=False):
            dirs[:] = [x for x in dirs if x != ".git"]
            for n in names:
                f = os.path.realpath(os.path.join(d, n))
                if self.inside(f) and os.path.isfile(f):
                    yield f

    def t_grep(self, args):
        try:
            rx = re.compile(args.get("pattern", ""))
        except (re.error, TypeError) as e:
            return {"error": "bad pattern: %s" % e}
        if args.get("path"):
            real, err = self.resolve(args["path"])
            if err:
                return {"error": err}
            starts = [real]
        else:
            starts = self.roots
        out, seen = [], set()
        for s in starts:
            for f in self.files_under(s):
                if f in seen:
                    continue
                seen.add(f)
                try:
                    with open(f, encoding="utf-8", errors="replace") as handle:
                        for i, ln in enumerate(handle, 1):
                            if rx.search(ln):
                                out.append("%s:%d:%s" % (self.show(f), i, ln.rstrip("\n")[:300]))
                                if len(out) >= GREP_CAP:
                                    return {"matches": out, "truncated": True}
                except OSError:
                    continue
        return {"matches": out, "truncated": False}

    def show(self, real):
        for r in self.roots:
            if real == r or real.startswith(r + os.sep):
                return os.path.relpath(real, r)
        return real

    def t_glob(self, args):
        pat = args.get("pattern")
        if not isinstance(pat, str) or not pat or os.path.isabs(pat) or ".." in pat.split("/"):
            return {"error": "refused: a glob pattern is relative and has no .. part"}
        pats = [pat] + ([pat[3:]] if pat.startswith("**/") else [])
        out = []
        for r in self.roots:
            for f in self.files_under(r):
                rel = os.path.relpath(f, r)
                if any(fnmatch.fnmatchcase(rel, x) for x in pats):
                    out.append(rel)
                    if len(out) >= GLOB_CAP:
                        return {"paths": out, "truncated": True}
        return {"paths": out, "truncated": False}

    def run_tool(self, name, args):
        fn = {"read_file": self.t_read_file, "grep": self.t_grep, "glob": self.t_glob}.get(name)
        if fn is None:
            return {"error": "refused: unknown tool"}
        try:
            return fn(args if isinstance(args, dict) else {})
        except OSError as e:
            return {"error": "could not read: %s" % e.strerror}

    def answer(self, fc):
        got = {"name": fc.get("name", ""), "response": {"result": self.run_tool(fc.get("name"), fc.get("args"))}}
        if "id" in fc:
            got["id"] = fc["id"]
        return {"functionResponse": got}

    def review(self, prompt):
        self.check_model()
        contents = [{"role": "user", "parts": [{"text": prompt}]}]
        tool_calls = 0
        path = "/v1beta/models/%s:generateContent" % self.a.model
        while True:
            thinking = {"thinkingConfig": EFFORT_TABLE[self.a.effort]}
            body = {"contents": contents, "tools": TOOLS, "generationConfig": thinking}
            r = self.http("POST", path, body)
            self.calls += 1
            try:
                self.add_usage(r)
            finally:
                # on disk after every call: a seat stopped from outside still leaves its spend
                self.write_usage("running")
            cands = r.get("candidates") or []
            if not cands or not isinstance(cands[0].get("content"), dict):
                raise Stop(5, "failed", "the answer holds no candidate")
            content = cands[0]["content"]
            reason = cands[0].get("finishReason")
            parts = content.get("parts") or []
            fcs = [p["functionCall"] for p in parts if isinstance(p, dict) and "functionCall" in p]
            if not fcs:
                if reason != "STOP":
                    raise Stop(5, "failed", "the answer ended early (finishReason %s)" % reason)
                final = "".join(p.get("text", "") for p in parts if isinstance(p, dict) and not p.get("thought"))
                if not final.strip():
                    raise Stop(5, "failed", "the answer holds no text")
                return self.scrub(final)
            if tool_calls + len(fcs) > self.a.max_calls:
                raise Stop(5, "failed", "more than %d tool calls" % self.a.max_calls)
            tool_calls += len(fcs)
            contents.append(content)
            contents.append({"role": "user", "parts": [self.answer(fc) for fc in fcs]})

    def write_usage(self, status):
        line = {"model": self.a.model, "effort": self.a.effort, "calls": self.calls, "status": status}
        line.update(self.sums)
        with open(self.a.usage_out, "w") as f:
            f.write(json.dumps(line, sort_keys=True) + "\n")


def read_key():
    try:
        chunks = []
        while True:
            b = os.read(3, 4096)
            if not b:
                break
            chunks.append(b)
        return b"".join(chunks).decode("utf-8", "replace").translate({ord(c): None for c in " \t\r\n\v\f"})
    except OSError:
        return ""


def main(argv):
    ap = argparse.ArgumentParser(prog="gemini-seat.py", add_help=False, allow_abbrev=False)
    ap.add_argument("--worktree", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--effort", required=True, choices=sorted(EFFORT_TABLE))
    ap.add_argument("--usage-out", required=True, dest="usage_out")
    ap.add_argument("--max-tokens", type=int, default=2000000, dest="max_tokens")
    ap.add_argument("--max-calls", type=int, default=60, dest="max_calls")
    ap.add_argument("--cap", type=int, default=5400)
    ap.add_argument("--api-base", default="", dest="api_base")
    a = ap.parse_args(argv)
    # the model name is a plain token: matches gemini-2.5-flash, refuses -x, a name with a slash or a space
    model_ok = re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", a.model)
    if not model_ok or not os.path.isdir(a.worktree) or min(a.max_tokens, a.max_calls, a.cap) < 1:
        ap.error("bad model, worktree or cap")
    if a.api_base and os.environ.get("HARNESS_TEST") != "1":
        ap.error("--api-base is for the tests only")
    key = read_key()
    if not key:
        print("the gemini key is not readable; the Gemini seat was not run", file=sys.stderr)
        return 5
    seat = Seat(a, key)

    def on_signal(signum, frame):
        raise Stop(3, "hung", "over the time cap" if signum == signal.SIGALRM else "stopped by signal %d" % signum)
    signal.signal(signal.SIGTERM, on_signal)
    signal.signal(signal.SIGINT, on_signal)
    signal.signal(signal.SIGALRM, on_signal)
    # the alarm also stops a single regex search: the matcher checks for signals
    signal.alarm(a.cap)
    status, code = "ok", 0
    try:
        prompt = sys.stdin.read()
        if not prompt.strip():
            raise Stop(5, "failed", "no brief on standard input")
        final = seat.review(prompt)
        sys.stdout.write(final)
        sys.stdout.flush()
    except Stop as e:
        status, code = e.status, e.code
        print("gemini-seat: %s" % seat.scrub(e.msg), file=sys.stderr)
    except Exception as e:     # never a traceback that could carry the key; the class name only
        status, code = "failed", 5
        print("gemini-seat: failed (%s)" % type(e).__name__, file=sys.stderr)
    signal.alarm(0)     # an alarm during the final usage write would lose the spend line
    seat.write_usage(status)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
