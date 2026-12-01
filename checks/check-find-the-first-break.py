"""Run the Python that the lesson shows, in real Python, and compare each
result with what the lesson tells the learner.

The eight code lines, the three one-line changes, the second repair on line 2,
the table of expected results, the sizes and the other numbers are all read
out of the lesson file itself. Nothing is retyped here except the rule for the break that moves in
step 2, which is a game in the page and not Python the learner sees. It is
written out below so its one winning path can be checked on its own.

Usage: python <this script> [path to the lesson .html]
With no path it looks for the lesson beside this script, then where the
public site keeps it.
"""
import contextlib
import io
import json
import os
import re
import sys

here = os.path.dirname(os.path.abspath(__file__))
places = [
    os.path.join(here, "find-the-first-break.html"),
    os.path.join(here, "..", "find-the-first-break", "index.html"),
]
path = sys.argv[1] if len(sys.argv) > 1 else next(p for p in places if os.path.exists(p))
src = open(path, encoding="utf-8").read()


def js_lines(name):
    block = re.search(r"const %s = \[(.*?)\];" % name, src, re.S).group(1)
    return re.findall(r'"((?:[^"\\]|\\.)*)"', block)


def js_value(name):
    return json.loads(re.search(r"const %s = (\[.*?\]);" % name, src, re.S).group(1))


def js_number(name):
    return int(re.search(r"const %s = (\d+);" % name, src).group(1))


AGENT = js_lines("CODE_AGENT")
CHANGES = js_value("CHANGES")
OTHER_REPAIR = js_value("OTHER_REPAIR")
GUESSES = js_value("GUESSES")
TABLE = js_value("PYTHON_SAYS")
SIZES = js_value("SIZES")
TIE_SAYS_WORKS = js_value("TIE_SAYS_WORKS")
SAVES = js_number("SAVES")
FIRST_BREAK = js_number("FIRST_BREAK")
AGENT_TEST = js_number("AGENT_TEST")
SPARE_BREAK = js_number("SPARE_BREAK")
PAGE_TRIP_LIMIT = js_number("TRIP_LIMIT")

LINES = {"agent": AGENT}
for name, line_number, new_line in CHANGES + [OTHER_REPAIR]:
    lines = AGENT[:]
    lines[line_number - 1] = new_line
    LINES[name] = lines

print("--- the code as the lesson shows it ---")
for name in LINES:
    print("[%s]" % name)
    print("\n".join(LINES[name]))
print()

# This script's own limit on trips through the loop. It is far above the 20
# loads the longest real search here needs, and it is not the page's limit.
MY_TRIP_LIMIT = 10000


class TooManyTrips(Exception):
    pass


def run(lines, first_broken, saves=SAVES, limit=MY_TRIP_LIMIT):
    """Run the lesson's lines in real Python with the break at first_broken.

    Returns what it printed (None if it was still looping at the limit), the
    saves it loaded in order, low and high as they were at each load, and low
    and high at the end.
    """
    code = lines[:]
    if saves != SAVES:
        assert code[0].count(str(SAVES)) == 1
        code[0] = code[0].replace(str(SAVES), str(saves))
    scope = {}
    loads = []
    seen = []

    def works(k):
        if len(loads) >= limit:
            raise TooManyTrips()
        loads.append(k)
        seen.append((scope["low"], scope["high"]))
        return k < first_broken

    scope["works"] = works
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            exec("\n".join(code), scope)
    except TooManyTrips:
        return None, loads, seen, (scope["low"], scope["high"])
    return out.getvalue().rstrip("\n"), loads, seen, (scope["low"], scope["high"])


checks = []


def check(label, ok, detail=""):
    checks.append(bool(ok))
    print(("PASS  " if ok else "FAIL  ") + label + ((" | " + detail) if detail else ""))


every = list(range(1, SAVES + 1))

# The page's own numbers.
check("The lesson has 16 saves, and line 1 of the code says so", SAVES == 16 and AGENT[0] == "low, high = 1, 16", AGENT[0])
check("The agent's one wrong line is line 7: high = mid - 1", AGENT[6].strip() == "high = mid - 1", AGENT[6].strip())
check(
    "Step 7 offers three changes: print(low + 1), high = mid, high = mid + 1",
    sorted((n, l, c.strip()) for n, l, c in CHANGES)
    == [("fixed", 7, "high = mid"), ("forever", 7, "high = mid + 1"), ("plusOne", 8, "print(low + 1)")],
    str(CHANGES),
)

# Every row of the page's table, against real Python: what it prints, the
# saves it loads, and low and high at each load and then at the end. For a
# loop that never ends the row holds its first loads only, and has no end.
table_ok = 0
for name, first_broken, want_printed, want_loads, want_pairs in TABLE:
    got_printed, got_loads, seen, end = run(LINES[name], first_broken)
    got_pairs = [list(pair) for pair in seen]
    if got_printed is not None:
        got_pairs.append(list(end))
    else:
        got_loads = got_loads[: len(want_loads)]
        got_pairs = got_pairs[: len(want_loads)]
    ok = got_printed == want_printed and got_loads == want_loads and got_pairs == want_pairs
    table_ok += ok
    if not ok:
        check("Table: %s with the break at save %d" % (name, first_broken), False, "real Python: %r %r %r" % (got_printed, got_loads, got_pairs))
check(
    "Table: all %d rows are what real Python prints and loads, with the same low and high at every load and at the end" % len(TABLE),
    table_ok == len(TABLE),
    "%d match" % table_ok,
)
check(
    "Table: it covers every version at every place the break can be (5 versions, 16 places)",
    sorted((r[0], r[1]) for r in TABLE) == sorted((n, b) for n in LINES for b in every) and len(LINES) == 5,
    "%d rows" % len(TABLE),
)
check(
    "Table: a row for a run that ends has one low and high for each load and one for the end. A row for a loop that never ends has 8 loads and 8 pairs",
    all(len(r[4]) == (len(r[3]) + 1 if r[2] is not None else len(r[3])) and (r[2] is not None or len(r[3]) == 8) for r in TABLE),
)

# The correct version.
fixed = {b: run(LINES["fixed"], b) for b in every}
check("Correct version: prints the first broken save for all 16 places", all(fixed[b][0] == str(b) for b in every))
check(
    "Correct version: at most 4 loads (it is exactly 4 every time)",
    max(len(fixed[b][1]) for b in every) == 4 and min(len(fixed[b][1]) for b in every) == 4,
    "most %d" % max(len(fixed[b][1]) for b in every),
)
check("Correct version: it never loads save 16", all(SAVES not in fixed[b][1] for b in every))

# The agent's version.
agent = {b: run(LINES["agent"], b) for b in every}
wrong = [b for b in every if agent[b][0] != str(b)]
check("Agent's version: wrong for the break at save 2, 4, 6, 8, 10, 12, 14", wrong == [2, 4, 6, 8, 10, 12, 14], str(wrong))
check("Agent's version: right for the other 9 of the 16", len(every) - len(wrong) == 9 and len(every) == 16)
check("Agent's version: when wrong, it prints the save just before, and that save works", all(agent[b][0] == str(b - 1) and b - 1 >= 1 for b in wrong))
check(
    "Agent's version: in every wrong run it loads the first broken save itself, and ends with low and high both one below it",
    all(b in agent[b][1] and agent[b][3] == (b - 1, b - 1) for b in wrong),
)
check("Agent's version: no run stops with an error, and the most loads is 4", max(len(agent[b][1]) for b in every) == 4)
near = [b for b in every if b not in wrong and b in agent[b][1]]
check(
    "Agent's version: the break at save 15 is the only right run that loads the first broken save itself. low is already 15 at that load, and line 7 leaves high at 14",
    near == [15] and agent[15][2][agent[15][1].index(15)] == (15, 16) and agent[15][3] == (15, 14),
    "%s %s" % (near, agent[15][3]),
)
check(
    "Step 4: the agent's test (break at save %d) loads 8, 12, 14, 15 and prints 16, and every save it loads works" % AGENT_TEST,
    AGENT_TEST == 16 and agent[16][0] == "16" and agent[16][1] == [8, 12, 14, 15] and all(k < 16 for k in agent[16][1]),
    "%s %s" % (agent[16][0], agent[16][1]),
)
check(
    "Step 4: in that run low + high is odd on every trip, so // 2 really rounds down each time",
    all((low + high) % 2 == 1 and (low + high) // 2 == k for (low, high), k in zip(agent[16][2], agent[16][1])),
    str(agent[16][2]),
)
check("Step 1: the break is at save 11", FIRST_BREAK == 11)
check("Steps 6 and 7: the spare break position is one the agent's version gets wrong", SPARE_BREAK in wrong, str(SPARE_BREAK))

# The change that moves the bug.
plus = {b: run(LINES["plusOne"], b) for b in every}
check("print(low + 1): right for the 7 places the agent's version got wrong", all(plus[b][0] == str(b) for b in wrong))
check("print(low + 1): the agent's own test now prints 17, a save that does not exist", plus[AGENT_TEST][0] == "17" and SAVES + 1 == 17, plus[AGENT_TEST][0])

# The other repair, which step 6 mentions when the learner taps line 2.
other = {b: run(LINES["orEqual"], b) for b in every}
check(
    "Other repair (line 2 as while low <= high, line 7 left alone): prints the first broken save for all 16 places",
    OTHER_REPAIR == ["orEqual", 2, "while low <= high:"] and all(other[b][0] == str(b) for b in every),
    LINES["orEqual"][1],
)
check(
    "Other repair: in the 7 runs the agent's version got wrong, it loads the same saves and then goes around exactly once more",
    all(other[b][1][:-1] == agent[b][1] and other[b][2][-1] == (b - 1, b - 1) for b in wrong),
)

# The change that never ends. A trip repeats when low and high are the same
# two numbers as on an earlier trip: from there the code can only do the same
# thing again, so the loop cannot stop.
never = {}
for b in every:
    got_printed, got_loads, seen, _ = run(LINES["forever"], b)
    repeats = len(seen) != len(set(seen))
    never[b] = (got_printed, len(got_loads), repeats)
check(
    "high = mid + 1: with the break at saves 1 to 15 it is still looping after %s trips, with low and high stuck" % format(MY_TRIP_LIMIT, ","),
    all(never[b] == (None, MY_TRIP_LIMIT, True) for b in every[:-1]),
    "break at 8: %r" % (never[8],),
)
check("high = mid + 1: with the break at save 16 it stops and prints 16", never[16][0] == "16" and never[16][2] is False, str(never[16]))
check("No other version ever repeats a trip", all(len(r[2]) == len(set(r[2])) for group in (fixed, agent, plus, other) for r in group.values()))
check("The page stops a loop after 50 trips, more than any real run here needs", PAGE_TRIP_LIMIT == 50 and PAGE_TRIP_LIMIT > max(s[1] for s in SIZES))

# Step 3: sizes. The correct version, with line 1 changed to the new number of
# saves, run for every place the break can be.
check("Step 3: the sizes on the page are 16, 32 and 1,048,576 with 4, 5 and 20 loads", SIZES == [[16, 4], [32, 5], [1048576, 20]], str(SIZES))
for saves, want in SIZES:
    code = LINES["fixed"][:]
    code[0] = code[0].replace(str(SAVES), str(saves))
    compiled = compile("\n".join(code), "<lesson>", "exec")
    box = {"loads": 0, "first_broken": 1, "printed": None}

    def count_works(k, box=box):
        box["loads"] += 1
        if box["loads"] > MY_TRIP_LIMIT:
            raise TooManyTrips()
        return k < box["first_broken"]

    def keep(value, box=box):
        box["printed"] = value

    most = 0
    right = True
    ended = True
    for b in range(1, saves + 1):
        box["loads"] = 0
        box["first_broken"] = b
        try:
            exec(compiled, {"works": count_works, "print": keep})
        except TooManyTrips:
            ended = False
            break
        most = max(most, box["loads"])
        right = right and box["printed"] == b
    check(
        "Step 3: %s saves need at most %d loads, and every one of the %s answers is right" % (format(saves, ","), want, format(saves, ",")),
        ended and most == want and right,
        "most %d" % most if ended else "still looping after %d trips with the break at save %d" % (MY_TRIP_LIMIT, b),
    )
check("Step 3: 32 doubled 15 more times is 1,048,576", 32 * 2 ** 15 == 1048576)
check("Step 3: one save at a time could take 1,048,575 loads", 1048576 - 1 == 1048575 and "fmt(huge[0] - 1)" in src)


# Step 8: the prediction.
check(
    "Step 8: the four choices are 1, 9, 15 and 16, and 9 is how many places the agent's version gets right",
    GUESSES == [1, 9, 15, 16] and len(every) - len(wrong) == 9,
    str(GUESSES),
)


# Step 2: the break that moves. Loading save k leaves hi - k saves in doubt
# if it works and k - lo + 1 if it is broken. The break goes where more are
# left. On a tie it takes turns in the order the page lists.
def dodge(lo, hi, k, ties):
    if_works, if_broken = hi - k, k - lo + 1
    tie = if_works == if_broken
    ok = TIE_SAYS_WORKS[ties % len(TIE_SAYS_WORKS)] if tie else if_works > if_broken
    return ((k + 1, hi) if ok else (lo, k)), tie


wins, losses, unfair = [], 0, 0


def play(lo, hi, ties, left, loads, slip_size):
    global losses, unfair
    if lo == hi:
        wins.append(loads)
        return
    if left == 0:
        losses += 1
        unfair += slip_size == 0 or slip_size % 2 == 1
        return
    for k in range(lo, hi):
        (new_lo, new_hi), tie = dodge(lo, hi, k, ties)
        play(new_lo, new_hi, ties + tie, left - 1, loads + [k], slip_size or (0 if tie else hi - lo + 1))


play(1, SAVES, 0, 4, [], 0)
check("Step 2: against the break that moves, 4 loads win in exactly one way: 8, 12, 10, 9", wins == [[8, 12, 10, 9]], str(wins))
check("Step 2: those are the same four loads the correct version makes with the break at save 10", fixed[10][1] == [8, 12, 10, 9])
check(
    "Step 2: in every one of the %s losing games, the first lopsided load had an even split it could have used" % format(losses, ","),
    losses > 0 and unfair == 0,
)

# Words the lesson must not show a learner.
check("No em dash or en dash anywhere in the file", "—" not in src and "–" not in src)
check("The words proof, usually and often are not in the file", not re.search(r"\b(proof|usually|often)\b", src, re.I))

print()
print("%d of %d checks pass in Python %s" % (sum(checks), len(checks), sys.version.split()[0]))
sys.exit(0 if all(checks) else 1)
