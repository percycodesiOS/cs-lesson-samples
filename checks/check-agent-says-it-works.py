"""Run the Python that the lesson shows, in real Python, and compare each
result with what the lesson tells the learner.

The code lines, the table of expected results, the test cards and the table of
what each test catches are all read out of the lesson file itself. Nothing is
retyped here except the four hidden wrong versions in step 7, which the lesson
only describes in words. They are written out below as real Python.

Usage: python <this script> [path to the lesson .html]
With no path it looks for the lesson beside this script, then where the
public site keeps it.
"""
import itertools
import json
import os
import re
import sys

here = os.path.dirname(os.path.abspath(__file__))
places = [
    os.path.join(here, "agent-says-it-works.html"),
    os.path.join(here, "..", "agent-says-it-works", "index.html"),
]
path = sys.argv[1] if len(sys.argv) > 1 else next(p for p in places if os.path.exists(p))
src = open(path, encoding="utf-8").read()


def js_lines(name):
    block = re.search(r"const %s = \[(.*?)\];" % name, src, re.S).group(1)
    return re.findall(r'"((?:[^"\\]|\\.)*)"', block)


def js_value(name):
    return json.loads(re.search(r"const %s = (\[.*?\]);" % name, src, re.S).group(1))


def load(lines, name):
    scope = {}
    exec("\n".join(lines), scope)
    return scope[name]


def out(fn, arg):
    """What Python prints for fn(arg): the value, or the error it stops with."""
    try:
        return repr(fn(arg))
    except Exception as exc:  # noqa: BLE001 - the kind of error is the thing under test
        return "%s: %s" % (type(exc).__name__, exc)


V1 = js_lines("CODE_V1")
AVG = js_lines("CODE_AVG")
V2 = V1[:]
V2[1] = re.search(r'CODE_V2\[1\] = "([^"]*)";', src).group(1)
MINUS = V1[:]
MINUS[1] = "    best = -999"
OREQ = V1[:]
OREQ[3] = "        if n >= best:"

print("--- the code as the lesson shows it ---")
for title, lines in (("first version", V1), ("fixed version", V2), ("average", AVG)):
    print("[%s]" % title)
    print("\n".join(lines))
print()

FN = {
    "v1": load(V1, "biggest"),
    "minus999": load(MINUS, "biggest"),
    "orEqual": load(OREQ, "biggest"),
    "v2": load(V2, "biggest"),
    "average": load(AVG, "average"),
}

checks = []


def check(label, ok, detail=""):
    checks.append(ok)
    print(("PASS  " if ok else "FAIL  ") + label + ((" | " + detail) if detail else ""))


# The three changes offered in step 5 are on screen with these exact words.
for words in ('"best = -999"', '"if n >= best:"', '"best = nums[0]"'):
    check("Step 5: the lesson offers the change %s" % words, words in src)

# Every call the lesson shows, against real Python.
table = js_value("PYTHON_SAYS")
for name, arg, want in table:
    got = out(FN[name], arg)
    check("Table: %s(%s) prints %s" % (name, arg, want), got == want, got)

# Step 2: the value of best after each trip is the function run on the list so far.
turns = [tuple(map(int, t)) for t in re.findall(r"\{ n: (-?\d+), before: (-?\d+), after: (-?\d+),", src)]
seen = [3, 9, 4]
real_after = [FN["v1"](seen[: k + 1]) for k in range(3)]
real_before = [0] + real_after[:-1]
check(
    "Step 2: the lesson's three (n, before, after) rows match the real loop",
    turns == [(seen[k], real_before[k], real_after[k]) for k in range(3)],
    "lesson %s" % turns,
)

# Step 3: every list the three sliders can make.
span = range(-9, 10)
triples = [list(t) for t in itertools.product(span, repeat=3)]
wrong = [t for t in triples if FN["v1"](t) != max(t)]
all_neg = [t for t in triples if all(v < 0 for v in t)]
check("Step 3: the sliders can make 6,859 lists", len(triples) == 6859, str(len(triples)))
check("Step 3: the first version is wrong exactly when all three numbers are negative", wrong == all_neg, "%d wrong lists" % len(wrong))
check("Step 3: every wrong answer it gives is 0, and 0 is never in that list", all(FN["v1"](t) == 0 and 0 not in t for t in wrong))
check("Step 3 hint: every list that does not break it has a number that is 0 or more", all(any(v >= 0 for v in t) for t in triples if t not in all_neg))
check("Step 3 hint: when it returns 0 and is right, 0 is in the list", all(0 in t for t in triples if FN["v1"](t) == 0 and max(t) == 0))

# Step 5.
check("Step 5: with if n >= best, every all-negative list still returns 0", all(FN["orEqual"](t) == 0 for t in all_neg))
check("Step 5: with best = nums[0], all 6,859 lists are right", all(FN["v2"](t) == max(t) for t in triples))


# Step 7: the four hidden wrong versions, as real Python.
def w1(nums):
    """It starts by assuming the biggest is 0."""
    if not nums:
        return None
    best = 0
    for n in nums:
        if n > best:
            best = n
    return best


def w2(nums):
    """It starts with the first number, then checks every number except the last."""
    if not nums:
        return None
    best = nums[0]
    for n in nums[:-1]:
        if n > best:
            best = n
    return best


def w3(nums):
    """It starts with the last number, then checks every number except the first."""
    if not nums:
        return None
    best = nums[-1]
    for n in nums[1:]:
        if n > best:
            best = n
    return best


w4 = FN["v2"]  # It has no plan for a list with nothing in it: the step 5 fix, as is.


def rule(nums):
    return max(nums) if nums else None


hidden = [w1, w2, w3, w4]
described = [
    "It starts by assuming the biggest is 0.",
    "It starts with the first number, then checks every number except the last.",
    "It starts with the last number, then checks every number except the first.",
    "It has no plan for a list with nothing in it.",
]
for words in described:
    check("Step 7: the lesson describes a wrong version as: %s" % words, ('is: "%s"' % words) in src)

cards = js_value("CARDS")
page_matrix = js_value("PYTHON_CATCHES")
real_matrix = ["".join("1" if out(w, c) != out(rule, c) else "0" for w in hidden) for c in cards]
check("Step 7: all four wrong versions return 9 for the agent's test [3, 9, 4]", all(out(w, [3, 9, 4]) == "9" for w in hidden))
check("Step 7: for the one-number list [7], all four wrong versions return 7, so that card catches none", all(out(w, [7]) == "7" for w in hidden))
check("Step 7: the page's table of what each test catches is what real Python reports", page_matrix == real_matrix, "real %s" % real_matrix)
kits = list(itertools.combinations(range(len(cards)), 4))
winners = [k for k in kits if all(any(real_matrix[c][v] == "1" for c in k) for v in range(4))]
check("Step 7: there are 8 cards and 70 kits of four", len(cards) == 8 and len(kits) == 70)
check("Step 7: exactly one kit catches all four wrong versions", len(winners) == 1, str([[cards[c] for c in k] for k in winners]))
if len(winners) == 1:
    win = winners[0]
    needed = all(
        any(real_matrix[c][v] == "1" and all(real_matrix[o][v] == "0" for o in win if o != c) for v in range(4))
        for c in win
    )
    check("Step 7: in that kit, each test catches a version the other three miss", needed)
idle = [cards[c] for c in range(len(cards)) if real_matrix[c] == "0000"]
check("Step 7: the agent's own test [3, 9, 4] catches none of them", [3, 9, 4] in idle, "catch nothing: %s" % idle)

print()
print("%d of %d checks pass in Python %s" % (sum(checks), len(checks), sys.version.split()[0]))
sys.exit(0 if all(checks) else 1)
