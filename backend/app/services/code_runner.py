"""Run a candidate's Python solution against test cases in a separate process.

What this gives you: a child process with a hard timeout, CPU and memory limits
(where the OS supports them), no file writes, an isolated interpreter (-I -S),
a minimal environment, and a short list of importable modules.

What it does NOT give you: a real security boundary. Python cannot be fully
sandboxed from inside Python, so a determined attacker could still escape.
For a production system you would run this inside a container with no network
(for example `docker run --network none --memory 128m`). Say so in the report.
"""

import asyncio
import json
import os
import secrets
import subprocess
import sys
import tempfile

TIME_LIMIT_SECONDS = 5.0
MAX_CODE_CHARS = 8000
MAX_OUTPUT_BYTES = 200_000
MEMORY_LIMIT_BYTES = 256 * 1024 * 1024

ALLOWED_MODULES = [
    "math", "collections", "itertools", "heapq", "bisect", "re", "functools",
    "string", "operator", "typing", "copy", "statistics", "fractions", "decimal",
]

_HARNESS = r'''
import builtins, io, json, sys, time

payload = json.loads(sys.stdin.read())
NONCE = payload["nonce"]
out = sys.__stdout__
ALLOWED = set(payload["allowed"])

def emit(obj):
    out.write(NONCE + json.dumps(obj) + "\n")
    out.flush()

real_import = builtins.__import__
def safe_import(name, globals=None, locals=None, fromlist=(), level=0):
    if level != 0 or name.split(".")[0] not in ALLOWED:
        raise ImportError("module '%s' is not allowed here" % name)
    return real_import(name, globals, locals, fromlist, level)

blocked = {"open", "exec", "eval", "compile", "input", "breakpoint", "exit",
           "quit", "help", "memoryview", "globals", "locals", "vars"}
safe_builtins = {k: v for k, v in vars(builtins).items() if k not in blocked}
safe_builtins["__import__"] = safe_import
namespace = {"__builtins__": safe_builtins, "__name__": "solution"}

try:
    exec(compile(payload["code"], "solution.py", "exec"), namespace)
except BaseException as exc:
    emit({"fatal": "%s: %s" % (type(exc).__name__, str(exc).splitlines()[0] if str(exc) else "")})
    sys.exit(0)

fn = namespace.get(payload["function"])
if not callable(fn):
    emit({"fatal": "Your code must define a function named %s" % payload["function"]})
    sys.exit(0)

for i, test in enumerate(payload["tests"]):
    sys.stdout = io.StringIO()
    started = time.perf_counter()
    try:
        result = fn(*test["args"])
        ok = json.loads(json.dumps(result)) == test["expected"]
        error = None
        got = json.dumps(result)[:200]
    except BaseException as exc:
        ok, error, got = False, "%s: %s" % (type(exc).__name__, str(exc).splitlines()[0] if str(exc) else ""), None
    finally:
        sys.stdout = out
    emit({"i": i, "ok": ok, "error": error, "got": got,
          "ms": round((time.perf_counter() - started) * 1000)})
'''


def _limit_resources() -> None:  # runs in the child, POSIX only
    import resource

    resource.setrlimit(resource.RLIMIT_CPU, (int(TIME_LIMIT_SECONDS) + 1,) * 2)
    resource.setrlimit(resource.RLIMIT_AS, (MEMORY_LIMIT_BYTES,) * 2)
    resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
    resource.setrlimit(resource.RLIMIT_NOFILE, (16, 16))


def _run_sync(code: str, function: str, tests: list[dict]) -> dict:
    nonce = secrets.token_hex(8) + ":"
    payload = json.dumps(
        {"code": code, "function": function, "tests": tests,
         "nonce": nonce, "allowed": ALLOWED_MODULES}
    )
    kwargs = {}
    if os.name == "posix":
        kwargs["preexec_fn"] = _limit_resources

    timed_out = False
    with tempfile.TemporaryDirectory() as workdir:
        harness_path = os.path.join(workdir, "harness.py")
        with open(harness_path, "w", encoding="utf-8") as f:
            f.write(_HARNESS)
        try:
            proc = subprocess.run(
                [sys.executable, "-I", "-S", harness_path],
                input=payload,
                capture_output=True,
                text=True,
                timeout=TIME_LIMIT_SECONDS,
                cwd=workdir,
                env={"PATH": os.environ.get("PATH", ""), "SYSTEMROOT": os.environ.get("SYSTEMROOT", "")},
                **kwargs,
            )
            stdout, stderr = proc.stdout, proc.stderr
        except subprocess.TimeoutExpired as exc:
            timed_out = True
            stdout = (exc.stdout or b"")
            stdout = stdout.decode("utf-8", "replace") if isinstance(stdout, bytes) else stdout
            stderr = ""

    results: dict[int, dict] = {}
    fatal = None
    for line in stdout[:MAX_OUTPUT_BYTES].splitlines():
        if not line.startswith(nonce):
            continue
        try:
            item = json.loads(line[len(nonce):])
        except ValueError:
            continue
        if "fatal" in item:
            fatal = item["fatal"]
        elif "i" in item:
            results[item["i"]] = item

    rows = []
    for i in range(len(tests)):
        item = results.get(i)
        if item is not None:
            rows.append({"ok": bool(item["ok"]), "error": item["error"], "got": item["got"]})
        elif fatal:
            rows.append({"ok": False, "error": fatal, "got": None})
        elif timed_out:
            rows.append({"ok": False, "error": "Time limit exceeded", "got": None})
        else:
            hint = "Stopped early (out of memory or crashed)"
            if "MemoryError" in stderr:
                hint = "MemoryError: used too much memory"
            rows.append({"ok": False, "error": hint, "got": None})

    return {"tests": rows, "timed_out": timed_out, "fatal": fatal}


async def run_python(code: str, function: str, tests: list[dict]) -> dict:
    """Returns {"tests": [{ok, error, got}], "timed_out": bool, "fatal": str|None}."""
    if len(code) > MAX_CODE_CHARS:
        return {
            "tests": [{"ok": False, "error": "Code is too long", "got": None} for _ in tests],
            "timed_out": False,
            "fatal": "Code is too long",
        }
    return await asyncio.to_thread(_run_sync, code, function, tests)