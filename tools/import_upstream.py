#!/usr/bin/env python3
"""Bring an app up to the upstream HEAD while keeping the Tulika changes (see docs/UPSTREAM.md).

Usage: tools/import_upstream.py <vector|photo|pdf|film> <import-commit> [work-dir]
  <import-commit> is the commit in THIS repo that first added apps/<app> (the rebranded upstream snapshot).

It rebuilds the old import from upstream to learn what was changed by hand (brand art, README, ids),
prepares the new upstream tree the same way, commits it on branch `upstream-<app>` as a child of the
import commit and merges that branch into the current branch (stops on conflicts for manual fixing).
"""
import os, re, shutil, subprocess as sp, sys, filecmp

app, base = sys.argv[1], sys.argv[2]
work = sys.argv[3] if len(sys.argv) > 3 else "/tmp/upstream-import"
repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
slug = {"vector": "vectorcraft", "photo": "photocraft", "pdf": "pdfcraft", "film": "filmcraft"}[app]
run = lambda *a, **k: sp.run(a, check=True, **k)
out = lambda *a, **k: sp.run(a, check=True, capture_output=True, text=True, **k).stdout.strip()

rec = os.path.join(repo, "shared", "UPSTREAM_COMMITS.txt")
old = [l.split()[1] for l in open(rec) if l.split() and l.split()[0] == slug][0]
up = os.path.join(work, slug)
if not os.path.isdir(up):
    os.makedirs(work, exist_ok=True)
    run("git", "clone", "-q", "--filter=blob:none", "--no-checkout", f"https://github.com/storytold/{slug}", up)
else:
    run("git", "-C", up, "fetch", "-q", "origin")
new = out("git", "-C", up, "rev-parse", "origin/HEAD")
print(f"{app}: {old[:10]} -> {new[:10]} ({out('git', '-C', up, 'rev-list', '--count', old + '..' + new)} upstream commits)")

def export(rev, root):
    d = os.path.join(root, "apps", app); shutil.rmtree(root, ignore_errors=True); os.makedirs(d)
    sp.run(f"git -C {up} archive {rev} | tar -x -C {d}", shell=True, check=True)
    sp.run([sys.executable, os.path.join(repo, "tools", "rebrand.py"), d], capture_output=True)
    fin = open(os.path.join(repo, "tools", "finish_rebrand.py")).read().replace('REPO = "/home/claude/newcraft"', f'REPO = "{root}"')
    open(os.path.join(root, "finish.py"), "w").write(fin)
    sp.run([sys.executable, os.path.join(root, "finish.py")], capture_output=True)  # stops at the README step when other apps are absent
    return d

O = export(old, os.path.join(work, "old-" + app))
N = export(new, os.path.join(work, "new-" + app))
refroot = os.path.join(work, "ref-" + app); shutil.rmtree(refroot, ignore_errors=True); os.makedirs(refroot)
sp.run(f"git -C {repo} archive {base} apps/{app} | tar -x -C {refroot}", shell=True, check=True)
R = os.path.join(refroot, "apps", app)

def files(d):
    for dp, _, fns in os.walk(d):
        for fn in fns: yield os.path.relpath(os.path.join(dp, fn), d)
fo, fr, fn_ = set(files(O)), set(files(R)), set(files(N))
guid = lambda p: re.findall(r"[0-9A-F]{8}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{12}", open(p, encoding="utf-8", errors="ignore").read())
def is_text(p):
    try: open(p, encoding="utf-8").read(); return True
    except Exception: return False

# GUIDs the scripts invent differ per run: give the new tree the ones our import kept
gmap = {}
for f in sorted(fo & fr & fn_):
    if f.endswith((".wxs", ".json", ".toml", ".xml", ".in")) and is_text(os.path.join(N, f)):
        go, gr, gn = guid(os.path.join(O, f)), guid(os.path.join(R, f)), guid(os.path.join(N, f))
        if go != gr and len(go) == len(gr) == len(gn):
            gmap.update({a: b for a, b in zip(gn, gr) if a != b})
removed, copied, merged, review = [], [], [], []
for f in sorted(fo - fr):                       # the import deleted these (agent files)
    p = os.path.join(N, f)
    if os.path.exists(p): os.remove(p); removed.append(f)
for f in sorted(fr - fo):                       # the import added these (our brand files)
    os.makedirs(os.path.dirname(os.path.join(N, f)), exist_ok=True); shutil.copyfile(os.path.join(R, f), os.path.join(N, f)); copied.append(f)
for f in sorted(fo & fr):
    if filecmp.cmp(os.path.join(O, f), os.path.join(R, f), shallow=False): continue
    n = os.path.join(N, f)
    if not os.path.exists(n): review.append("gone upstream: " + f); continue
    if not is_text(os.path.join(R, f)) or f.endswith((".attribution", "README.md", ".svg")) or "/app-icon/" in "/" + f:
        shutil.copyfile(os.path.join(R, f), n); copied.append(f); continue
    s = open(n, encoding="utf-8").read()
    for a, b in gmap.items(): s = s.replace(a, b)
    open(n, "w", encoding="utf-8").write(s)
    o2 = open(os.path.join(O, f), encoding="utf-8").read()
    for a, b in zip(guid(os.path.join(O, f)), guid(os.path.join(R, f))): o2 = o2.replace(a, b)
    tmp = os.path.join(work, "base.tmp"); open(tmp, "w", encoding="utf-8").write(o2)
    r = sp.run(["git", "merge-file", n, tmp, os.path.join(R, f)])
    (merged if r.returncode == 0 else review).append(f if r.returncode == 0 else "hand-merge: " + f)
for f in sorted(fn_ - fo):                      # new upstream files that may be brand art
    if re.search(r"(^|/)(app-icon|brand)/", f) or re.search(r"(logo|favicon|wordmark)", f, re.I): review.append("new upstream art? " + f)
for f in list(files(N)):
    if os.path.basename(f) in ("AGENTS.md", "CLAUDE.md"): os.remove(os.path.join(N, f)); removed.append(f)
print(f"removed {len(removed)}, copied from our import {len(copied)}, merged {merged}")
print("REVIEW:\n  " + "\n  ".join(review) if review else "nothing to review")

cur = out("git", "-C", repo, "rev-parse", "--abbrev-ref", "HEAD")
br = "upstream-" + app
run("git", "-C", repo, "checkout", "-q", "-B", br, base)
shutil.rmtree(os.path.join(repo, "apps", app)); shutil.copytree(N, os.path.join(repo, "apps", app))
# The rebrand drops upstream's .github, but xtask may include_str! its ci.yml (Vector's shards.rs does; the web
# build's post_build hook compiles xtask). A nested .github is never run by GitHub, so keeping the file is harmless.
if sp.run(["grep", "-rqs", ".github/workflows/ci.yml", os.path.join(repo, "apps", app, "xtask", "src")]).returncode == 0:
    os.makedirs(os.path.join(repo, "apps", app, ".github", "workflows"), exist_ok=True)
    open(os.path.join(repo, "apps", app, ".github", "workflows", "ci.yml"), "w").write(out("git", "-C", up, "show", new + ":.github/workflows/ci.yml") + "\n")
run("git", "-C", repo, "add", "-A", "apps/" + app)
run("git", "-C", repo, "commit", "-q", "-m", f"{app}: upstream snapshot {new[:10]} (rebranded), on the original import base")
run("git", "-C", repo, "checkout", "-q", cur)
lines = [(l if l.split()[:1] != [slug] else f"{slug} {new}\n") for l in open(rec)]
m = sp.run(["git", "-C", repo, "merge", "--no-commit", "--no-ff", br], capture_output=True, text=True)
open(rec, "w").writelines(lines)
print(m.stdout[-3000:], m.stderr[-500:])
