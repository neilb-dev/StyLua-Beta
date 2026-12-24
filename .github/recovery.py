"""Handle completed CI runs from the trusted default branch only."""
import json
import os
from pathlib import Path
import subprocess


def api(path, *, method="GET", **fields):
    cmd = ["gh", "api", "-X", method, f"repos/{os.environ['GITHUB_REPOSITORY']}/{path}"]
    for key, value in fields.items():
        cmd.extend(["-f", f"{key}={value}"])
    return json.loads(subprocess.check_output(cmd) or b"null")


def runner_shortage(job):
    if (job["conclusion"] not in ("cancelled", "failure") or job.get("runner_name")
            or job.get("steps")):
        return False
    annotations = api(f"check-runs/{job['id']}/annotations")
    return any("job was not acquired by runner" in a["message"].lower()
               for a in annotations)


def report(run, reason):
    branch = run["head_branch"]
    if (run["event"] == "pull_request" or os.environ["ISSUES"] != "true"
            or not (branch == "main" or branch.startswith("v"))):
        return
    title = "CI failure in " + run["name"]
    if branch != "main":
        title += " on " + branch
    issues = api("issues?state=open&creator=github-actions%5Bbot%5D&per_page=100")
    matches = [i for i in issues if i["title"] == title
               and i["user"]["login"] == "github-actions[bot]" and "pull_request" not in i]
    if reason:
        body = reason + "\n\n" + run["html_url"]
        if matches:
            api(f"issues/{matches[0]['number']}", method="PATCH", body=body)
        else:
            api("issues", title=title, method="POST", body=body)
    else:
        for issue in matches:
            api(f"issues/{issue['number']}", method="PATCH", state="closed", state_reason="completed")


def handle(run):
    # Ignore stale deliveries and old reruns after a newer commit has landed.
    path = f"actions/runs/{run['id']}"
    current = api(path)
    if current["run_attempt"] != run["run_attempt"] or current["status"] != "completed":
        return
    if run["head_branch"] == "main" and run["event"] != "pull_request":
        if api("branches/main")["commit"]["sha"] != run["head_sha"]:
            return
    if run["conclusion"] == "success":
        report(run, None)
        return
    if run["conclusion"] != "failure":
        return

    jobs = api(path + "/jobs?per_page=100")["jobs"]
    failed = [j for j in jobs if j["conclusion"] not in ("success", "skipped")]
    capacity = [j for j in failed if runner_shortage(j)]
    if capacity and len(capacity) == len(failed):
        reason = "Hosted runner unavailable for " + ", ".join(j["name"] for j in capacity)
        print(reason)
        if run["run_attempt"] == 1:
            # Retry only unstarted jobs and their dependents. No PR code runs here.
            try:
                if len(capacity) == 1:
                    api(f"actions/jobs/{capacity[0]['id']}/rerun", method="POST")
                else:
                    api(path + "/rerun-failed-jobs", method="POST")
                return
            except subprocess.CalledProcessError:
                report(run, reason + ". GitHub rejected the retry.")
                raise
        reason += ". Retry limit reached."
    else:
        reason = "CI checks did not pass. Inspect the run before retrying."
        if failed:
            reason += "\n\nAffected jobs: " + ", ".join(j["name"] for j in failed)
    report(run, reason)


if __name__ == "__main__":
    handle(json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())["workflow_run"])
