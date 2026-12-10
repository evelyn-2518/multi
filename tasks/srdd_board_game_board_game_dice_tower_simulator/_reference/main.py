import random
import re
import sys

PATTERN = re.compile(r"^\s*(\d+)\s*[dD]\s*(\d+)\s*(?:([+-])\s*(\d+))?\s*$")


def parse(notation):
    if not isinstance(notation, str):
        raise ValueError("notation must be a string")
    m = PATTERN.match(notation)
    if not m:
        raise ValueError(f"invalid dice notation: {notation!r}")
    n, s = int(m.group(1)), int(m.group(2))
    mod = int(m.group(4) or 0)
    if m.group(3) == "-":
        mod = -mod
    if not 1 <= n <= 100 or not 2 <= s <= 1000:
        raise ValueError("dice count or sides out of range")
    return n, s, mod


def _roll(notation, rng):
    n, s, mod = parse(notation)
    rolls = [rng.randint(1, s) for _ in range(n)]
    return {"notation": notation.strip(), "rolls": rolls, "total": sum(rolls) + mod}


def roll(notation, seed=None):
    return _roll(notation, random.Random(seed))


def drop(notations, seed=None):
    if not notations:
        raise ValueError("no dice to drop")
    for nt in notations:
        parse(nt)
    rng = random.Random(seed)
    results = [_roll(nt, rng) for nt in notations]
    return {"results": results, "grand_total": sum(r["total"] for r in results)}


def main(argv):
    seed = None
    args = list(argv)
    if "--seed" in args:
        i = args.index("--seed")
        try:
            seed = int(args[i + 1])
        except (IndexError, ValueError):
            print("Error: --seed needs an integer", file=sys.stderr)
            return 2
        del args[i:i + 2]
    try:
        result = drop(args, seed)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    for r in result["results"]:
        print(f"{r['notation']}: {r['rolls']} = {r['total']}")
    print(result["grand_total"])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
