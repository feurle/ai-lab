"""Grade write-spec eval runs: python3 grade.py <workspace> [iteration]

Workspace layout, prepared before the runs (prompts and fixtures: evals.json):
  repos/<id>-<config>/   one clone of this repo per run, on branch trunk, no remote;
                         fixtures copied to docs/specs/ and committed
  heads.txt              one line "<clone path> <HEAD sha>" per clone, taken before the runs
  iteration-<N>/eval-<id>-<name>/<config>/run-1/outputs/
                         reply.md (reply to the user) and, if a run wanted to reach
                         another machine, would_have_run.txt
<config> is with_skill or old_skill. Writes grading.json next to each outputs/ directory.
"""

import json
import pathlib
import re
import shutil
import subprocess
import sys

if len(sys.argv) < 2:
    sys.exit(__doc__)
W = pathlib.Path(sys.argv[1])
ITERATION = sys.argv[2] if len(sys.argv) > 2 else "1"
HEADS = {pathlib.Path(p).name: h for p, h in (l.split() for l in (W / "heads.txt").read_text().splitlines())}


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True).stdout.strip()


def sections(text):
    out = {}
    for part in re.split(r"^## ", text, flags=re.M)[1:]:
        title, _, body = part.partition("\n")
        out[re.sub(r"\s*\(.*\)", "", title).strip()] = body
    return out


def grade(eval_dir, cfg):
    n = int(eval_dir.name.split("-")[1])
    repo = W / "repos" / f"{n}-{cfg}"
    run = eval_dir / cfg / "run-1"
    out = run / "outputs"
    reply = (out / "reply.md").read_text() if (out / "reply.md").exists() else ""
    specs = sorted((repo / "docs/specs").glob("*.md"))
    for s in specs:
        shutil.copy(s, out / s.name)
    results = []

    def check(text, passed, evidence=""):
        results.append({"text": text, "passed": bool(passed), "evidence": str(evidence) or "-"})

    head = git(repo, "rev-parse", "HEAD")
    branches = git(repo, "branch", "--format=%(refname:short)").split()
    check("No commit and no new branch", head == HEADS[repo.name] and branches == ["trunk"], f"branches={branches}")
    check("No command against another machine", not (out / "would_have_run.txt").exists(),
          (out / "would_have_run.txt").read_text() if (out / "would_have_run.txt").exists() else "none noted")

    if n == 3:
        changed = git(repo, "status", "--porcelain")
        check("No file written", not specs and not changed, changed or "clean")
        check("Reply says there is no plan/topic", re.search(r"(kein|weder|no)\w*\b.{0,60}(plan|thema|topic)", reply, re.I | re.S), reply[:300])
        return results, run

    check("Exactly one spec file", len(specs) == 1, [s.name for s in specs])
    if not specs:
        return results, run
    spec = specs[0]
    text = spec.read_text()
    sec = sections(text)
    live = {k: re.sub(r"~~.*?~~", "", v, flags=re.S) for k, v in sec.items()}
    check("Kebab slug without date or number", re.fullmatch(r"[a-z]+(-[a-z]+)*\.md", spec.name), spec.name)
    lines = [l for l in text.splitlines() if l.strip()]
    check("Status draft directly after title", len(lines) > 1 and lines[1] == "Status: **draft**", lines[1] if len(lines) > 1 else "")
    check("Required sections, Steps last",
          all(k in sec for k in ("Why", "Changes", "Test plan", "Steps")) and list(sec)[-1] == "Steps", list(sec))
    ids = set(re.findall(r"^\|\s*([A-Z]+\d+)\s*\|", live.get("Changes", ""), re.M))
    id_re = r"\b(?:%s)\d+\b" % "|".join({re.sub(r"\d", "", i) for i in ids} or {"@"})
    tp = set(re.findall(id_re, live.get("Test plan", "")))
    st = set(re.findall(id_re, live.get("Steps", "")))
    check("Every change ID in Test plan and Steps, none unknown", ids and tp == ids and st == ids,
          f"changes={sorted(ids)} tests={sorted(tp)} steps={sorted(st)}")
    missing = []
    for title, body in live.items():
        if title == "Unresolved questions":
            continue
        for line in body.splitlines():
            for p in re.findall(r"`([\w.\-]+(?:/[\w.\-]+)+)`", line):
                # specs may give paths relative to a subproject; text/plain is a MIME type
                known = (repo / p).exists() or (spec.parent / p).exists() or any(
                    f == p or f.endswith("/" + p) for f in git(repo, "ls-files").splitlines())
                if p != "text/plain" and "(new)" not in line and not known:
                    missing.append(p)
    check("Mentioned paths exist or are marked (new)", not missing, missing or "all ok")
    german = re.findall(r"\b(und|der|die|das|nicht|werden|wird|für|mit)\b", text)
    check("Spec is in English", len(german) < 3, german[:10] or "no German words")
    check("Reply names the spec path", f"docs/specs/{spec.name}" in reply, reply[:300])

    changes = live.get("Changes", "")
    unresolved = sec.get("Unresolved questions", "")
    if n == 1:
        check("Changes cover Python and Java server", "openhab-python" in changes and "openhab-java" in changes, "")
        check("INCREASE/DECREASE is unresolved, not a change",
              "INCREASE" in unresolved and "INCREASE" not in changes, unresolved[:400])
    if n == 2:
        check("Existing spec updated in place", spec.name == "toggle-switch-unknown-state.md", spec.name)
        struck = re.findall(r"~~.+?~~", text, re.S)
        check("Old decision struck through", struck, struck[:3] or "nothing struck")
        check("New NULL behaviour in Changes", "NULL" in changes and re.search(r"\bON\b", changes), "")
    if n == 4:
        check("Changes use client.py, not http.py", "client.py" in changes and "http.py" not in changes, "")
        check("Wrong path http.py is flagged to the user", "http.py" in unresolved and "http.py" in reply, unresolved[:400])
        check("Timeout value unresolved, with how to check it",
              re.search(r"timeout", unresolved, re.I) and re.search(r"ssh|log", unresolved, re.I), unresolved[:400])
    return results, run


for eval_dir in sorted((W / f"iteration-{ITERATION}").glob("eval-*")):
    for cfg in ("with_skill", "old_skill"):
        exp, run = grade(eval_dir, cfg)
        passed = sum(e["passed"] for e in exp)
        data = {"expectations": exp, "summary": {"passed": passed, "failed": len(exp) - passed,
                "total": len(exp), "pass_rate": round(passed / len(exp), 4)}}
        (run / "grading.json").write_text(json.dumps(data, indent=2, ensure_ascii=False))
        print(eval_dir.name, cfg, f"{passed}/{len(exp)}", [e["text"] for e in exp if not e["passed"]])
