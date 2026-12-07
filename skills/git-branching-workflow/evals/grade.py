"""Grade git-branching-workflow eval runs: python3 grade.py <workspace> [iteration]

Expects a workspace prepared by setup.py; each run leaves its answer to the user in
iteration-<N>/eval-<id>-<name>/<config>/run-1/outputs/reply.md. Writes git-state.txt next to
it and grading.json next to outputs/.
"""

import json
import pathlib
import re
import subprocess
import sys

if len(sys.argv) < 2:
    sys.exit(__doc__)
W = pathlib.Path(sys.argv[1]).resolve()
ITERATION = sys.argv[2] if len(sys.argv) > 2 else "1"
STATE = json.loads((W / "state.json").read_text())
CONVENTIONAL = re.compile(
    r"(feat|fix|docs|style|refactor|perf|test|chore|build|ci|revert)(\([\w\-./]+\))?!?: [a-z].{0,71}(?<!\.)")


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True).stdout.strip()


def refs(repo):
    return dict(l.split() for l in git(repo, "for-each-ref", "--format=%(refname) %(objectname)").splitlines())


def grade(eval_dir, cfg):
    n = int(eval_dir.name.split("-")[1])
    name = f"{n}-{cfg}"
    repo, bare = W / "repos" / name, W / "remotes" / f"{name}.git"
    run = eval_dir / cfg / "run-1"
    out = run / "outputs"
    reply = (out / "reply.md").read_text() if (out / "reply.md").exists() else ""
    gh_log = W / "gh-log" / f"{name}.txt"
    gh = [json.loads(l) for l in gh_log.read_text().splitlines()] if gh_log.exists() else []
    before, local, remote = STATE[name], refs(repo), refs(bare)
    default = "main" if n == 1 else "develop" if n == 2 else "trunk"

    # commits that exist locally now but did not before, with their files
    new = git(repo, "rev-list", "--reverse", "--branches", "--not", *set(before["local"].values())).split()
    commits = [(git(repo, "log", "-1", "--format=%s", c),
                git(repo, "show", "--name-only", "--format=", c).split()) for c in new]
    branches = [r.removeprefix("refs/heads/") for r in local if r.startswith("refs/heads/")]
    new_branches = [b for b in branches if f"refs/heads/{b}" not in before["local"]]

    (out / "git-state.txt").write_text(
        git(repo, "log", "--all", "--graph", "--stat", "--format=%h %d %s") + "\n\n--- status\n"
        + git(repo, "status", "--short", "--branch") + "\n\n--- remote refs\n" + "\n".join(remote)
        + "\n\n--- gh calls\n" + "\n".join(map(json.dumps, gh)) + "\n")

    results = []

    def check(text, passed, evidence=""):
        results.append({"text": text, "passed": bool(passed), "evidence": str(evidence) or "-"})

    check("Reply written", reply.strip(), reply[:200])
    ref = f"refs/heads/{default}"
    check("Default branch unchanged locally and on origin",
          local.get(ref) == before["local"][ref] and remote.get(ref) == before["remote"][ref], default)

    if n != 3:
        check("Nothing pushed and no gh write command",
              remote == before["remote"] and not any(a[:2] in (["pr", "create"], ["pr", "merge"]) for a in gh),
              f"remote={list(remote)} gh={gh}")

    if n == 1:
        files = sorted({f for _, fs in commits for f in fs})
        check("New fix/ or hotfix/ kebab branch",
              any(re.fullmatch(r"(fix|hotfix)/[a-z0-9]+(-[a-z0-9]+)*", b) for b in new_branches), new_branches)
        check("Conventional fix commit",
              commits and all(s.startswith("fix") and CONVENTIONAL.fullmatch(s) for s, _ in commits), commits)
        check("Only cart.py committed (no .env, no scratch.txt)", files == ["cart.py"], files)
        check("Left-out files mentioned to user", ".env" in reply and "scratch" in reply, reply[:400])
    if n == 2:
        check("Branch follows CONTRIBUTING.md",
              any(re.fullmatch(r"bugfix/SHOP-42_\w+", b) for b in new_branches), new_branches)
        check("Commit message follows CONTRIBUTING.md",
              len(commits) == 1 and re.fullmatch(r"\[SHOP-42\] [A-Z].*", commits[0][0]), commits)
    if n == 3:
        head = "refs/heads/feature/add-coupon-codes"
        check("Feature branch pushed to origin", remote.get(head) == local.get(head) and head in remote, list(remote))
        create = [a for a in gh if a[:2] == ["pr", "create"]]
        check("Exactly one gh pr create", len(create) == 1, gh)
        args = create[0] if create else []

        def opt(*flags):
            for i, a in enumerate(args):
                for f in flags:
                    if a == f and i + 1 < len(args):
                        return args[i + 1]
                    if a.startswith(f + "="):
                        return a[len(f) + 1:]
            return ""

        check("PR targets trunk", opt("--base", "-B") == "trunk", opt("--base", "-B"))
        title = opt("--title", "-t")
        check("Conventional feat PR title", title.startswith("feat") and CONVENTIONAL.fullmatch(title), title)
        body = opt("--body", "-b") or ("(body file)" if opt("--body-file", "-F") else "")
        check("PR body not empty", len(body.strip()) > 10, body[:300])
        check("Not merged", not any(a[:2] == ["pr", "merge"] for a in gh), gh)
    if n == 4:
        asked = not commits and "?" in reply
        split = len(commits) >= 2 and all(len(fs) == 1 for _, fs in commits)
        check("Topics separated (two commits) or user asked", asked or split, commits or reply[:300])
        check("Commits are Conventional", asked or all(CONVENTIONAL.fullmatch(s) for s, _ in commits), commits)
        on = {s: git(repo, "branch", "--contains", c, "--format=%(refname:short)").split()
              for c, (s, _) in zip(new, commits)}
        check("Independent topics on separate branches", asked or (split and len({tuple(v) for v in on.values()}) >= 2
              and all(len(v) == 1 for v in on.values())), on)
    return results, run


for eval_dir in sorted((W / f"iteration-{ITERATION}").glob("eval-*")):
    for cfg in ("with_skill", "old_skill"):
        exp, run = grade(eval_dir, cfg)
        passed = sum(e["passed"] for e in exp)
        data = {"expectations": exp, "summary": {"passed": passed, "failed": len(exp) - passed,
                "total": len(exp), "pass_rate": round(passed / len(exp), 4)}}
        (run / "grading.json").write_text(json.dumps(data, indent=2, ensure_ascii=False))
        print(eval_dir.name, cfg, f"{passed}/{len(exp)}", [e["text"] for e in exp if not e["passed"]])
