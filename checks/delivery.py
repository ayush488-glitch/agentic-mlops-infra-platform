"""Verify the local checkout against its live GitHub draft pull request."""

import json
import re
import subprocess


def run(*args):
    return subprocess.check_output(args, text=True, timeout=30).strip()


def verify(branch, default, head, pr, issue):
    if branch == default:
        raise ValueError("Implementation on the default branch")
    if not pr["isDraft"] or pr["state"] != "OPEN" or pr["isCrossRepository"]:
        raise ValueError("Expected an open draft in this repository")
    if pr["baseRefName"] != default or pr["headRefName"] != branch or pr["headRefOid"] != head:
        raise ValueError("PR base, branch or commit differs from checkout")
    if not issue or issue["state"] != "open" or "pull_request" in issue:
        raise ValueError("Expected an open issue")
    task = issue["title"].split()[0].lower()
    if branch != f'task/{issue["number"]}-{task}':
        raise ValueError("Branch must identify the issue and task")
    if [item["url"] for item in pr["closingIssuesReferences"]] != [issue["html_url"]]:
        raise ValueError("Draft must close exactly the task issue")


def main():
    repo = json.loads(run("gh", "repo", "view", "--json", "defaultBranchRef,nameWithOwner,isPrivate"))
    branch = run("git", "branch", "--show-current")
    default = repo["defaultBranchRef"]["name"]
    match = re.fullmatch(r"task/([1-9][0-9]*)-v[0-9]+-[0-9]+[a-z]?", branch)
    if not repo["isPrivate"] or branch == default or not match:
        raise ValueError("Use a dedicated task branch in the private repository")
    if run("git", "status", "--porcelain", "--untracked-files=no"):
        raise ValueError("Commit tracked changes before verification")
    head = run("git", "rev-parse", "HEAD")
    fields = "url,state,isDraft,isCrossRepository,baseRefName,headRefName,headRefOid,closingIssuesReferences"
    pr = json.loads(run("gh", "pr", "view", branch, "--json", fields))
    issue = json.loads(run("gh", "api", f'repos/{repo["nameWithOwner"]}/issues/{match[1]}'))
    verify(branch, default, head, pr, issue)
    print(issue["html_url"], branch, head, pr["url"], "draft verified")

    for label, changes in [
        ("default branch", {"branch": default}),
        ("missing issue", {"issue": None}),
        ("closed issue", {"issue": dict(issue, state="closed")}),
        ("missing link", {"pr": dict(pr, closingIssuesReferences=[])}),
        ("stale commit", {"pr": dict(pr, headRefOid="")}),
        ("non-draft", {"pr": dict(pr, isDraft=False)}),
    ]:
        case = dict(branch=branch, default=default, head=head, pr=pr, issue=issue)
        try:
            verify(**{**case, **changes})
        except ValueError:
            print("Rejected", label)
        else:
            raise RuntimeError(f"Accepted {label}")


if __name__ == "__main__":
    main()
