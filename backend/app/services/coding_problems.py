"""Hand-written coding problems with test cases.

The first VISIBLE_TESTS tests of each problem are shown to the candidate; the
rest are hidden and only reported as a count. `reference` is a known-correct
solution used by scripts/test_runner.py to check that the tests themselves are
right. It is never sent to a client.
"""

import random
import string

VISIBLE_TESTS = 2
GENERATED_TESTS = 3
PROBLEMS_PER_ATTEMPT = 2


def _t(args: list, expected) -> dict:
    return {"args": args, "expected": expected}


PROBLEMS: list[dict] = [
    {
        "id": "reverse-words",
        "title": "Reverse the words",
        "difficulty": "easy",
        "statement": (
            "Given a string s, return the words in reverse order, separated by a single "
            "space. Ignore extra spaces at the start, end or between words."
        ),
        "function": "reverse_words",
        "starter": "def reverse_words(s):\n    pass\n",
        "tests": [
            _t(["the sky is blue"], "blue is sky the"),
            _t(["  hello   world  "], "world hello"),
            _t(["a"], "a"),
            _t([""], ""),
            _t(["one two  three   four"], "four three two one"),
        ],
        "reference": "def reverse_words(s):\n    return ' '.join(reversed(s.split()))\n",
    },
    {
        "id": "palindrome",
        "title": "Valid palindrome",
        "difficulty": "easy",
        "statement": (
            "Return True if s reads the same forwards and backwards after you remove "
            "every character that is not a letter or digit and ignore upper/lower case."
        ),
        "function": "is_palindrome",
        "starter": "def is_palindrome(s):\n    pass\n",
        "tests": [
            _t(["A man, a plan, a canal: Panama"], True),
            _t(["race a car"], False),
            _t([""], True),
            _t(["0P"], False),
            _t(["No 'x' in Nixon"], True),
        ],
        "reference": (
            "def is_palindrome(s):\n"
            "    t = [c.lower() for c in s if c.isalnum()]\n"
            "    return t == t[::-1]\n"
        ),
    },
    {
        "id": "two-sum",
        "title": "Two sum",
        "difficulty": "easy",
        "statement": (
            "Given a list of integers nums and an integer target, return the indices "
            "[i, j] with i < j such that nums[i] + nums[j] == target. Exactly one pair "
            "exists. Aim for better than checking every pair."
        ),
        "function": "two_sum",
        "starter": "def two_sum(nums, target):\n    pass\n",
        "tests": [
            _t([[2, 7, 11, 15], 9], [0, 1]),
            _t([[3, 2, 4], 6], [1, 2]),
            _t([[3, 3], 6], [0, 1]),
            _t([[-1, -2, -3, -4, -5], -8], [2, 4]),
            _t([[0, 4, 3, 0], 0], [0, 3]),
        ],
        "reference": (
            "def two_sum(nums, target):\n"
            "    seen = {}\n"
            "    for j, x in enumerate(nums):\n"
            "        if target - x in seen:\n"
            "            return [seen[target - x], j]\n"
            "        seen[x] = j\n"
        ),
    },
    {
        "id": "valid-brackets",
        "title": "Valid brackets",
        "difficulty": "easy",
        "statement": (
            "s contains only the characters ()[]{}. Return True if every bracket is "
            "closed by the same type, in the correct order."
        ),
        "function": "valid_brackets",
        "starter": "def valid_brackets(s):\n    pass\n",
        "tests": [
            _t(["()[]{}"], True),
            _t(["(]"], False),
            _t(["([{}])"], True),
            _t(["((("], False),
            _t([")("], False),
            _t([""], True),
        ],
        "reference": (
            "def valid_brackets(s):\n"
            "    pairs = {')': '(', ']': '[', '}': '{'}\n"
            "    stack = []\n"
            "    for c in s:\n"
            "        if c in pairs:\n"
            "            if not stack or stack.pop() != pairs[c]:\n"
            "                return False\n"
            "        else:\n"
            "            stack.append(c)\n"
            "    return not stack\n"
        ),
    },
    {
        "id": "max-subarray",
        "title": "Maximum subarray sum",
        "difficulty": "medium",
        "statement": (
            "Given a non-empty list of integers, return the largest sum of any "
            "contiguous, non-empty sub-list. It must run fast on 100,000 numbers."
        ),
        "function": "max_subarray",
        "starter": "def max_subarray(nums):\n    pass\n",
        "tests": [
            _t([[-2, 1, -3, 4, -1, 2, 1, -5, 4]], 6),
            _t([[1]], 1),
            _t([[-3, -1, -2]], -1),
            _t([[5, 4, -1, 7, 8]], 23),
            _t([[1] * 100000], 100000),
        ],
        "reference": (
            "def max_subarray(nums):\n"
            "    best = cur = nums[0]\n"
            "    for x in nums[1:]:\n"
            "        cur = max(x, cur + x)\n"
            "        best = max(best, cur)\n"
            "    return best\n"
        ),
    },
    {
        "id": "merge-intervals",
        "title": "Merge intervals",
        "difficulty": "medium",
        "statement": (
            "Given a list of [start, end] intervals, merge all that overlap or touch "
            "and return the result sorted by start. [1,3] and [3,5] touch, so they merge."
        ),
        "function": "merge_intervals",
        "starter": "def merge_intervals(intervals):\n    pass\n",
        "tests": [
            _t([[[1, 3], [2, 6], [8, 10], [15, 18]]], [[1, 6], [8, 10], [15, 18]]),
            _t([[[1, 4], [4, 5]]], [[1, 5]]),
            _t([[]], []),
            _t([[[5, 6], [1, 2], [2, 3]]], [[1, 3], [5, 6]]),
            _t([[[1, 10], [2, 3], [4, 5]]], [[1, 10]]),
        ],
        "reference": (
            "def merge_intervals(intervals):\n"
            "    out = []\n"
            "    for s, e in sorted(intervals):\n"
            "        if out and s <= out[-1][1]:\n"
            "            out[-1][1] = max(out[-1][1], e)\n"
            "        else:\n"
            "            out.append([s, e])\n"
            "    return out\n"
        ),
    },
    {
        "id": "longest-unique",
        "title": "Longest substring without repeats",
        "difficulty": "medium",
        "statement": (
            "Return the length of the longest substring of s that has no repeated "
            "character. It must run fast on strings of 100,000 characters."
        ),
        "function": "longest_unique",
        "starter": "def longest_unique(s):\n    pass\n",
        "tests": [
            _t(["abcabcbb"], 3),
            _t(["bbbbb"], 1),
            _t(["pwwkew"], 3),
            _t([""], 0),
            _t(["abcdefghijklmnopqrstuvwxyz" * 3000], 26),
        ],
        "reference": (
            "def longest_unique(s):\n"
            "    last, start, best = {}, 0, 0\n"
            "    for i, c in enumerate(s):\n"
            "        if c in last and last[c] >= start:\n"
            "            start = last[c] + 1\n"
            "        last[c] = i\n"
            "        best = max(best, i - start + 1)\n"
            "    return best\n"
        ),
    },
    {
        "id": "top-k",
        "title": "Top K frequent",
        "difficulty": "medium",
        "statement": (
            "Return the k most frequent numbers in nums. Order them by frequency, highest "
            "first; break ties with the smaller number first."
        ),
        "function": "top_k",
        "starter": "def top_k(nums, k):\n    pass\n",
        "tests": [
            _t([[1, 1, 1, 2, 2, 3], 2], [1, 2]),
            _t([[1], 1], [1]),
            _t([[4, 4, 5, 5, 6], 2], [4, 5]),
            _t([[3, 3, 2, 2, 1, 1], 3], [1, 2, 3]),
            _t([[7, 8, 8, 9, 9, 9], 1], [9]),
        ],
        "reference": (
            "from collections import Counter\n"
            "def top_k(nums, k):\n"
            "    c = Counter(nums)\n"
            "    return sorted(c, key=lambda x: (-c[x], x))[:k]\n"
        ),
    },
    {
        "id": "group-anagrams",
        "title": "Group anagrams",
        "difficulty": "medium",
        "statement": (
            "Group words that are anagrams of each other. Return a list of groups; sort "
            "the words inside each group, and sort the groups by their first word."
        ),
        "function": "group_anagrams",
        "starter": "def group_anagrams(words):\n    pass\n",
        "tests": [
            _t([["eat", "tea", "tan", "ate", "nat", "bat"]], [["ate", "eat", "tea"], ["bat"], ["nat", "tan"]]),
            _t([[""]], [[""]]),
            _t([["a"]], [["a"]]),
            _t([["listen", "silent", "enlist", "google", "gogole"]], [["enlist", "listen", "silent"], ["gogole", "google"]]),
            _t([[]], []),
        ],
        "reference": (
            "def group_anagrams(words):\n"
            "    d = {}\n"
            "    for w in words:\n"
            "        d.setdefault(''.join(sorted(w)), []).append(w)\n"
            "    return sorted(sorted(g) for g in d.values())\n"
        ),
    },
]


def _gen_reverse_words(r: random.Random) -> list:
    words = ["".join(r.choices(string.ascii_lowercase, k=r.randint(1, 7))) for _ in range(r.randint(1, 8))]
    text = " " * r.randint(0, 2)
    for w in words:
        text += w + " " * r.randint(1, 3)
    return [text]


def _gen_palindrome(r: random.Random) -> list:
    half = "".join(r.choices(string.ascii_letters + string.digits, k=r.randint(2, 10)))
    core = half + (r.choice(string.ascii_lowercase) if r.random() < 0.5 else "") + half[::-1]
    if r.random() < 0.5:
        i = r.randrange(len(core))
        core = core[:i] + r.choice("xyz789") + core[i + 1:]
    noisy = "".join(c + (r.choice(" ,.!-") if r.random() < 0.3 else "") for c in core)
    return [noisy]


def _gen_two_sum(r: random.Random) -> list:
    while True:
        n = r.randint(4, 12)
        nums = r.sample(range(-40, 41), n)
        i, j = sorted(r.sample(range(n), 2))
        target = nums[i] + nums[j]
        pairs = sum(1 for a in range(n) for b in range(a + 1, n) if nums[a] + nums[b] == target)
        if pairs == 1:
            return [nums, target]


def _gen_valid_brackets(r: random.Random) -> list:
    pairs = ["()", "[]", "{}"]
    if r.random() < 0.5:
        out = ""
        for _ in range(r.randint(1, 6)):
            p = r.choice(pairs)
            out = p[0] + out + p[1] if r.random() < 0.5 else out + p
        return [out]
    return ["".join(r.choices("()[]{}", k=r.randint(1, 10)))]


def _gen_max_subarray(r: random.Random) -> list:
    return [[r.randint(-50, 50) for _ in range(r.randint(1, 60))]]


def _gen_merge_intervals(r: random.Random) -> list:
    out = []
    for _ in range(r.randint(0, 8)):
        a = r.randint(0, 40)
        out.append([a, a + r.randint(0, 8)])
    return [out]


def _gen_longest_unique(r: random.Random) -> list:
    return ["".join(r.choices("abcdefg", k=r.randint(0, 60)))]


def _gen_top_k(r: random.Random) -> list:
    nums = [r.randint(1, 8) for _ in range(r.randint(3, 25))]
    return [nums, r.randint(1, len(set(nums)))]


def _gen_group_anagrams(r: random.Random) -> list:
    bases = r.sample(["listen", "stone", "care", "mile", "tops", "ear", "dog", "act"], r.randint(1, 4))
    words = []
    for b in bases:
        for _ in range(r.randint(1, 3)):
            letters = list(b)
            r.shuffle(letters)
            words.append("".join(letters))
    r.shuffle(words)
    return [words]


GENERATORS = {
    "reverse-words": _gen_reverse_words,
    "palindrome": _gen_palindrome,
    "two-sum": _gen_two_sum,
    "valid-brackets": _gen_valid_brackets,
    "max-subarray": _gen_max_subarray,
    "merge-intervals": _gen_merge_intervals,
    "longest-unique": _gen_longest_unique,
    "top-k": _gen_top_k,
    "group-anagrams": _gen_group_anagrams,
}

_BY_ID = {p["id"]: p for p in PROBLEMS}


def get_problem(problem_id: str) -> dict | None:
    return _BY_ID.get(problem_id)


def public_view(problem: dict) -> dict:
    """What a candidate may see: the statement, starter code and visible tests."""
    return {
        "id": problem["id"],
        "title": problem["title"],
        "difficulty": problem["difficulty"],
        "statement": problem["statement"],
        "function": problem["function"],
        "starter": problem["starter"],
        "visible_tests": problem["tests"][:VISIBLE_TESTS],
        "hidden_test_count": len(problem["tests"]) - VISIBLE_TESTS + GENERATED_TESTS,
    }


def _reference_fn(problem: dict):
    """Compile the trusted reference solution (never candidate code)."""
    namespace: dict = {}
    exec(compile(problem["reference"], f"reference-{problem['id']}", "exec"), namespace)
    return namespace[problem["function"]]


def build_tests(problem: dict, seed: int) -> list[dict]:
    """Fixed tests plus GENERATED_TESTS random ones; same seed, same tests.

    Expected values for generated inputs come from the reference solution.
    """
    tests = list(problem["tests"])
    gen = GENERATORS.get(problem["id"])
    if gen is None:
        return tests
    rng = random.Random(f"{seed}:{problem['id']}")
    ref = _reference_fn(problem)
    for _ in range(GENERATED_TESTS):
        args = gen(rng)
        expected = ref(*[__import__("copy").deepcopy(a) for a in args])
        tests.append({"args": args, "expected": expected})
    return tests


def pick_problems(seed: int, exclude: set[str] | None = None) -> list[dict]:
    """Choose PROBLEMS_PER_ATTEMPT problems: one easy, then the rest at random."""
    rng = random.Random(seed)
    pool = [p for p in PROBLEMS if p["id"] not in (exclude or set())]
    if len(pool) < PROBLEMS_PER_ATTEMPT:
        pool = list(PROBLEMS)
    easy = [p for p in pool if p["difficulty"] == "easy"]
    first = rng.choice(easy or pool)
    rest = [p for p in pool if p["id"] != first["id"]]
    return [first] + rng.sample(rest, PROBLEMS_PER_ATTEMPT - 1)