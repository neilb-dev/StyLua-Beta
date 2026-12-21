"""Generate beta bumps and check candidate PRs without running PR code."""
from pathlib import Path
import json
import os
import re
import subprocess
import sys
import tomllib


def git(*args):
    return subprocess.check_output(["git", *args], text=True)


def bump(files):
    old = tomllib.loads(files["Cargo.toml"])["package"]["version"]
    match = re.fullmatch(r"(\d+\.\d+\.\d+-beta\.)(\d+)", old)
    if not match:
        raise ValueError(old)
    new = match[1] + str(int(match[2]) + 1)
    result = {}
    for path, data in files.items():
        marker = f'name = "stylua"\nversion = "{old}"'
        if data.count(marker) != 1:
            raise ValueError(path)
        result[path] = data.replace(marker, marker.replace(old, new))
    return old, new, result


def patch_only(before, after):
    """Only one existing registry package may change, including its checksum."""
    a, b = map(tomllib.loads, (before, after))
    old, new = a.pop("package"), b.pop("package")
    if a != b or len(old) != len(new):
        return False
    changes = [(x, y) for x, y in zip(old, new) if x != y]
    if len(changes) != 1:
        return False
    x, y = changes[0]
    if x["name"].startswith("full_moon") or x.get("source") != "registry+https://github.com/rust-lang/crates.io-index":
        return False
    versions = [p.pop("version") for p in (x, y)]
    if not all(re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", v) for v in versions):
        return False
    left, right = [list(map(int, v.split("."))) for v in versions]
    checksums = [p.pop("checksum", "") for p in (x, y)]
    return (x == y and left[:2] == right[:2] and left < right
            and checksums[0] != checksums[1]
            and all(re.fullmatch("[0-9a-f]{64}", c) for c in checksums))


def main():
    files = {p: Path(p).read_text() for p in ("Cargo.toml", "Cargo.lock")}
    old, new, expected = bump(files)
    if sys.argv[1] == "prepare":
        tag = "v" + old
        if not git("tag", "-l", tag).strip():
            return
        git("merge-base", "--is-ancestor", tag, "HEAD")
        if git("diff", "--name-only", tag, "HEAD", "--", "src", *files):
            for path, data in expected.items():
                Path(path).write_text(data)
            print(new)
        return

    run = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())["workflow_run"]
    if len(run["pull_requests"]) != 1:
        return
    number = run["pull_requests"][0]["number"]
    repo = os.environ["GITHUB_REPOSITORY"]
    pr = json.loads(subprocess.check_output(["gh", "api", f"repos/{repo}/pulls/{number}"]))
    head = run["head_sha"]
    if (pr["state"] != "open" or pr["draft"] or pr["base"]["ref"] != "main"
            or pr["head"]["repo"]["full_name"] != repo or pr["head"]["sha"] != head
            or run["pull_requests"][0]["base"]["sha"] != git("rev-parse", "HEAD").strip()
            or pr["mergeable_state"] != "clean"):
        return
    git("fetch", "origin", f"refs/pull/{number}/head")
    if git("rev-parse", "FETCH_HEAD").strip() != head:
        return
    if git("merge-base", "HEAD", head) != git("rev-parse", "HEAD"):
        return
    paths = set(git("diff", "--name-only", "HEAD", head).splitlines())
    if not paths or not paths <= files.keys() or git("diff", "--summary", "HEAD", head):
        return
    candidate = {p: git("show", f"{head}:{p}") for p in files}
    if pr["user"]["login"] == "dependabot[bot]":
        allowed = paths == {"Cargo.lock"} and patch_only(files["Cargo.lock"], candidate["Cargo.lock"])
    else:
        allowed = (pr["head"]["ref"] == "automation/beta-" + new and candidate == expected
                   and os.environ.get("AUTO_RELEASE") == "true")
    if allowed:
        subprocess.run(["gh", "api", "-X", "PUT", f"repos/{repo}/pulls/{number}/merge",
                        "-f", "sha=" + head, "-f", "merge_method=squash"], check=True)


if __name__ == "__main__":
    main()
