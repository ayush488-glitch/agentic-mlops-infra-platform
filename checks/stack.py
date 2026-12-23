"""Verify each live draft against the Genesis task sequence and local ancestry."""

import json
import re
from pathlib import Path
from delivery import run

tasks = re.findall(r"^### (V1-\d+[A-Z]?) ", Path(".genesis/PLAN.md").read_text(), re.M)
repo = json.loads(
    run("gh", "repo", "view", "--json", "nameWithOwner,isPrivate,defaultBranchRef")
)
assert (
    repo["nameWithOwner"] == "ayush488-glitch/agentic-mlops-infra-platform"
    and repo["isPrivate"]
)
issues = json.loads(
    run(
        "gh",
        "issue",
        "list",
        "--state",
        "open",
        "--limit",
        "100",
        "--json",
        "number,title",
    )
)
prs = json.loads(
    run(
        "gh",
        "pr",
        "list",
        "--state",
        "open",
        "--limit",
        "100",
        "--json",
        "number,title,body,headRefName,headRefOid,baseRefName,isDraft,isCrossRepository",
    )
)
base = repo["defaultBranchRef"]["name"]
previous = run("git", "rev-parse", "origin/" + base)
assert len(tasks) == len(set(tasks)) == 15
for task in tasks:
    (issue,) = [i for i in issues if i["title"].split()[0] == task]
    branch = f"task/{issue['number']}-{task.lower()}"
    (pr,) = [p for p in prs if p["headRefName"] == branch]
    assert pr["isDraft"] and not pr["isCrossRepository"] and pr["baseRefName"] == base
    assert (
        pr["title"].split()[0] == task
        and pr["body"].splitlines()[0] == f"Closes #{issue['number']}"
    )
    head = pr["headRefOid"]
    assert head == run("git", "rev-parse", "origin/" + branch) and previous != head
    run("git", "merge-base", "--is-ancestor", previous, head)
    print(task, issue["number"], pr["number"], head[:10])
    base, previous = branch, head
