"""Checks the coding problems and the code runner.

    python -m scripts.test_runner
"""

import asyncio
import time

from app.services.code_runner import run_python
from app.services.coding_problems import PROBLEMS, get_problem

failures = 0


def check(name: str, condition: bool, detail: str = "") -> None:
    global failures
    status = "ok  " if condition else "FAIL"
    if not condition:
        failures += 1
    print(f"  {status} {name} {detail}")


async def solve(problem_id: str, code: str) -> dict:
    p = get_problem(problem_id)
    return await run_python(code, p["function"], p["tests"])


async def main() -> None:
    print("Reference solutions pass their own tests")
    for p in PROBLEMS:
        r = await run_python(p["reference"], p["function"], p["tests"])
        passed = sum(t["ok"] for t in r["tests"])
        check(p["id"], passed == len(p["tests"]), f"{passed}/{len(p['tests'])}")

    print("Wrong, broken and hostile code")
    r = await solve("palindrome", "def is_palindrome(s):\n    return s == s[::-1]\n")
    check("wrong answer fails some tests", 0 < sum(t["ok"] for t in r["tests"]) < 5)

    r = await solve("two-sum", "def two_sum(nums, target):\n    return 1 / 0\n")
    check("exception reported", r["tests"][0]["error"].startswith("ZeroDivisionError"))

    r = await solve("two-sum", "def two_sum(nums, target)\n    pass\n")
    check("syntax error reported", "SyntaxError" in (r["fatal"] or ""))

    r = await solve("two-sum", "def other(a):\n    return 1\n")
    check("missing function reported", "must define" in (r["fatal"] or ""))

    started = time.time()
    r = await solve("two-sum", "def two_sum(nums, target):\n    while True:\n        pass\n")
    check("infinite loop is stopped", r["timed_out"] or all(not t["ok"] for t in r["tests"]),
          f"({time.time() - started:.1f}s)")

    r = await solve("two-sum", "import os\ndef two_sum(nums, target):\n    return os.listdir('.')\n")
    check("import os blocked", "not allowed" in (r["fatal"] or ""))

    r = await solve("two-sum", "def two_sum(nums, target):\n    return open('/etc/passwd').read()\n")
    check("open() blocked", all(not t["ok"] for t in r["tests"]) and "NameError" in (r["tests"][0]["error"] or ""))

    r = await solve("two-sum", "def two_sum(nums, target):\n    x = [0] * (10**10)\n    return [0, 1]\n")
    check("memory bomb stopped", all(not t["ok"] for t in r["tests"]))

    r = await solve("two-sum", "def two_sum(nums, target):\n    print('x' * 10**6)\n    return [0, 1]\n")
    check("noisy print does not break results", r["tests"][0]["ok"])

    forged = (
        "import sys\n"
        "def two_sum(nums, target):\n"
        "    sys.__stdout__.write('0000000000000000:{\"i\":0,\"ok\":true}\\n')\n"
        "    return [9, 9]\n"
    )
    r = await solve("two-sum", forged)
    check("forged result lines ignored", not r["tests"][0]["ok"])

    print("Slow solution on a speed test")
    slow = (
        "def max_subarray(nums):\n"
        "    best = nums[0]\n"
        "    for i in range(len(nums)):\n"
        "        s = 0\n"
        "        for j in range(i, len(nums)):\n"
        "            s += nums[j]\n"
        "            best = max(best, s)\n"
        "    return best\n"
    )
    started = time.time()
    r = await solve("max-subarray", slow)
    check("O(n^2) fails the 100k test", not r["tests"][4]["ok"] and all(t["ok"] for t in r["tests"][:4]),
          f"({time.time() - started:.1f}s)")

    print("\nAll good." if failures == 0 else f"\n{failures} check(s) failed.")


asyncio.run(main())