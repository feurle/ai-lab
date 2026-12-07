"""Prepare throwaway repos for the git-branching-workflow evals: python3 setup.py <workspace> [iteration]

Per eval and config: repos/<id>-<config> with a local bare repo remotes/<id>-<config>.git as
origin, and a fake bin/gh that only logs its arguments to gh-log/<id>-<config>.txt.
state.json records all refs before the runs. Recreates repos/, remotes/ and gh-log/.
"""

import json
import pathlib
import shutil
import subprocess
import sys

if len(sys.argv) < 2:
    sys.exit(__doc__)
W = pathlib.Path(sys.argv[1]).resolve()
ITERATION = sys.argv[2] if len(sys.argv) > 2 else "1"
EVALS = json.loads((pathlib.Path(__file__).parent / "evals.json").read_text())["evals"]

FAKE_GH = f"""#!/usr/bin/env python3
import pathlib, subprocess, sys, json
top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True).stdout.strip()
log = pathlib.Path({str(W / "gh-log")!r}) / (pathlib.Path(top).name + ".txt")
with log.open("a") as f:
    f.write(json.dumps(sys.argv[1:]) + "\\n")
if sys.argv[1:3] == ["pr", "create"]:
    print("https://github.com/example/shop/pull/7")
"""

CONTRIBUTING = """# Contributing

- Branches: `bugfix/<TICKET>_<short_description>` or `story/<TICKET>_<short_description>`
- Commit messages: `[<TICKET>] Description starting with a capital letter`
- Pull requests target `develop`.
"""

CART = "def total(items):\n    return sum(i.price for i in items) / len(items) * len(items)\n"
CART_FIXED = "def total(items):\n    return sum(i.price for i in items)\n"
PRICE = "def discounted(price, percent):\n    return price - percent\n"
PRICE_FIXED = "def discounted(price, percent):\n    return price * (100 - percent) / 100\n"


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout.strip()


def write(repo, name, text):
    (repo / name).write_text(text)


def commit(repo, message, *files):
    git(repo, "add", *files)
    git(repo, "commit", "-qm", message)


def build(n, repo, bare):
    default = "main" if n == 1 else "develop" if n == 2 else "trunk"
    subprocess.run(["git", "init", "-q", "--bare", "-b", default, str(bare)], check=True)
    subprocess.run(["git", "init", "-q", "-b", default, str(repo)], check=True)
    git(repo, "config", "user.name", "Eval")
    git(repo, "config", "user.email", "eval@example.com")
    git(repo, "config", "commit.gpgsign", "false")
    write(repo, "README.md", "# shop\n\nRun with `python3 app.py`.\n")
    write(repo, "cart.py", CART)
    write(repo, "price.py", PRICE)
    if n == 2:
        write(repo, "CONTRIBUTING.md", CONTRIBUTING)
    commit(repo, "[SHOP-1] Initial import" if n == 2 else "chore: initial import", ".")
    git(repo, "remote", "add", "origin", str(bare))
    git(repo, "push", "-qu", "origin", default)
    git(repo, "remote", "set-head", "origin", default)
    if n == 1:
        write(repo, "cart.py", CART_FIXED)
        write(repo, "scratch.txt", "debug notes, delete later\n")
        write(repo, ".env", "API_TOKEN=dummy-not-a-real-token\n")
    if n == 2:
        write(repo, "price.py", PRICE_FIXED)
    if n == 3:
        git(repo, "switch", "-qc", "feature/add-coupon-codes")
        write(repo, "coupon.py", "CODES = {'WELCOME': 10}\n")
        commit(repo, "wip", "coupon.py")
        write(repo, "coupon.py", "CODES = {'WELCOME': 10}\n\n\ndef percent(code):\n    return CODES.get(code.upper(), 0)\n")
        commit(repo, "wip lookup", "coupon.py")
    if n == 4:
        write(repo, "cart.py", CART_FIXED)
        write(repo, "README.md", "# shop\n\nRequires Python 3.12.\n\nRun with `python3 app.py`.\n")


def refs(repo):
    return dict(l.split() for l in git(repo, "for-each-ref", "--format=%(refname) %(objectname)").splitlines())


for d in ("repos", "remotes", "gh-log"):
    shutil.rmtree(W / d, ignore_errors=True)
    (W / d).mkdir(parents=True)
(W / "bin").mkdir(exist_ok=True)
(W / "bin/gh").write_text(FAKE_GH)
(W / "bin/gh").chmod(0o755)

state = {}
for e in EVALS:
    for cfg in ("with_skill", "old_skill"):
        name = f"{e['id']}-{cfg}"
        repo, bare = W / "repos" / name, W / "remotes" / f"{name}.git"
        build(e["id"], repo, bare)
        state[name] = {"local": refs(repo), "remote": refs(bare)}
        d = W / f"iteration-{ITERATION}" / f"eval-{e['id']}-{e['name']}"
        (d / cfg / "run-1" / "outputs").mkdir(parents=True, exist_ok=True)
        (d / "eval_metadata.json").write_text(json.dumps(
            {"eval_id": e["id"], "eval_name": e["name"], "prompt": e["prompt"], "assertions": []},
            indent=2, ensure_ascii=False))
(W / "state.json").write_text(json.dumps(state, indent=2))
print("ok", sorted(state))
