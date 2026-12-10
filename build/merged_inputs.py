#!/usr/bin/env python3
"""Inputs of the merged document of one environment, hashed: written by build/regen_dist.sh, checked by
build/assemble_site.sh (CI), so a change in base/ or overlay/ without regenerating dist/ fails the check.

    build/merged_inputs.py write <env>     > dist/<env>/inputs.sha256
    build/merged_inputs.py check <env>       exit 1 + list when dist/<env>/inputs.sha256 is stale
"""
import glob
import hashlib
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SCRIPTS = ["apply_overlay.py", "apply_confluence_links.py", "merge_services.py", "apply_confluence_tree.py", "yaml_io.py"]


def inputs(env):
    os.chdir(ROOT)  # python 3.9: glob has no root_dir
    files = sorted(glob.glob(f"base/*/{env}.yaml"))
    files += sorted(f for f in glob.glob("overlay/**", recursive=True) if os.path.isfile(f))
    files += [f"build/{s}" for s in SCRIPTS]
    return {f: hashlib.sha256(open(f, "rb").read()).hexdigest() for f in files}


def main(cmd, env):
    cur = inputs(env)
    if cmd == "write":
        print("\n".join(f"{h}  {f}" for f, h in cur.items()))
        return
    path = os.path.join("dist", env, "inputs.sha256")
    rec = dict(reversed(line.split("  ", 1)) for line in open(path, encoding="utf-8").read().splitlines() if line)
    bad = sorted(f for f in set(cur) | set(rec) if cur.get(f) != rec.get(f))
    if bad:
        sys.exit(f"dist/{env} is stale (run build/regen_dist.sh {env}); changed: " + ", ".join(bad))
    print(f"  dist/{env}: inputs unchanged ({len(cur)} files)")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("write", "check"):
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
