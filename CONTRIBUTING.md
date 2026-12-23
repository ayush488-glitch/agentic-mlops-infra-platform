# Delivering a Genesis task

1. Run `genesis brief .` in the project workspace. Work only on the active task. Open one issue titled with the task ID, outcome, requirement and acceptance checks.
2. Branch from the agreed base using `task/<issue-number>-<lowercase-task-id>`, for example `task/1-v1-01`. Never push changes directly to the default branch. Stage only reviewed task files. Keep secrets, local references, traces and unlicensed assets out of Git.
3. Push the branch and open a draft PR against the default branch. Include a standalone `Closes #1` line using the actual issue number. Keep it in draft through verification.
4. With GitHub CLI authenticated, run `python3 checks/delivery.py` and `genesis gate .`. Record the commit, Genesis source hash, results and gaps in the PR. Repeat after changes. Run `genesis checkpoint .` before handoff.
5. An independent human must inspect the diff and current proof before approving the Genesis independent-review gate. Record the reviewer and rationale. Keep the task open until all gates pass. Only then use `genesis task complete` and checkpoint again.

Review does not authorize merge or deployment. Each needs explicit permission.
