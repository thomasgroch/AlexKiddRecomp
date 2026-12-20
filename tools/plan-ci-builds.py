#!/usr/bin/env python3
"""Plan a release for each new commit on main's first-parent history."""
import json
import os
import subprocess

BASE_TAG = "linux-v0.7.0"
MAIN = "refs/heads/main"


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def main():
    ref = os.environ["GITHUB_REF"]
    sha = os.environ["GITHUB_SHA"]
    event = os.environ["EVENT"]
    retry = os.environ.get("RETRY_COMMIT", "")
    if retry and (ref != MAIN or event != "workflow_dispatch"):
        raise SystemExit("Release retries must run via workflow_dispatch on main")
    if ref != MAIN or (event != "push" and not retry):
        return [{"revision": sha, "version": "", "android_version_code": ""}]

    baseline = git("rev-parse", f"{BASE_TAG}^{{commit}}")
    history = git("rev-list", "--first-parent", "--reverse", sha).splitlines()
    if baseline not in history:
        raise SystemExit(f"{BASE_TAG} must be on main's first-parent history")
    start = history.index(baseline)
    if retry:
        revision = git("rev-parse", "--verify", "--end-of-options", f"{retry}^{{commit}}")
        if revision not in history[start + 1:]:
            raise SystemExit("The retry must name a main commit after the release baseline")
        targets = [revision]
    else:
        before = os.environ["BEFORE"]
        if before not in history:
            raise SystemExit("Release publishing requires an append-only main history")
        targets = history[max(start, history.index(before)) + 1:]

    if not 1 <= len(targets) <= 256:
        raise SystemExit("Expected 1 to 256 new main commits in a release run")
    return [
        {
            "revision": revision,
            "version": f"0.7.{history.index(revision) - start}",
            "android_version_code": str(100000 + history.index(revision) - start),
        }
        for revision in targets
    ]


if __name__ == "__main__":
    print(json.dumps(main(), separators=(",", ":")))
