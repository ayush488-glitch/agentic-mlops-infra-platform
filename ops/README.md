# Local synthetic workspace

Use Python 3.12 with api/requirements.txt installed. Run commands from the repository root with the virtual environment active and `export PYTHONPATH="$PWD"`. Use the existing Docker context, Tiger read identity and approved W&B project. Keep secrets out of shell history, Git and screenshots.

The exact licensed Prototype V2 export (seven screens, app-shell and all referenced *-clean.tsx components) must be present in .genesis/local/references/v2. The export and generated files stay private. Regenerate from that export whenever the adapter changes. Line edits depend on that revision.

```sh
python ops/screens.py
npm --prefix web ci
npm --prefix web test
npm --prefix web run build
python ops/password.py  # first setup only
ops/compose up -d db
ops/compose build app
```

The full rehearsal also needs verified .local/download, snapshot, registration.json and active.json from the source, validation, snapshot, compare, registry and release checks. Preserve .local/db with the PostgreSQL volume and keep all prior call accounting. Never replay writes after a missing receipt. Registry publication, live evaluations and local slot switching have side effects. Review their exact destinations, permissions and budget first.

With WANDB_API_KEY and ANTHROPIC_API_KEY available to the process and the Tiger CLI authenticated, run `python ops/stack.py`. This recreates the three application services and loads credentials into memory. Wait for MLflow readiness. Sign in at http://127.0.0.1:18180 with the password from .local/workspace-password.txt. No email service, username or registration is needed. The avatar menu includes Log out. Sessions last eight hours. Six failed attempts trigger a short cooldown.

The owner password is a generated secret with a user-only file on this machine. Store it in a password manager. Keep both credential files private. Only the salted scrypt verifier is injected into the app's temporary memory filesystem. Run `python ops/password.py --rotate` followed by `python ops/stack.py` to change the password and invalidate earlier sessions. After container recreation, use the same stack bootstrap to reload secrets. The base Compose file alone does not supply secrets. Keep the default origin on loopback. For an approved HTTPS deployment set WORKSPACE_ORIGIN to the exact HTTPS hostname without a trailing slash and terminate TLS at a trusted reverse proxy.

Use New request → Predict churn → Review approvals. Check the limits, then approve the local comparison. Immediately run `REQUEST_PREFIX=<first-eight-characters> python checks/rehearsal.py`. Close and reopen the page, match the request ID and verify decisions, tool results and prediction. With no prefix the check revalidates the stored probe record against the live API and container limits. It does not repeat training. The HTTPS rollback check uses separate host test slots 18501 and 18502 and a trusted local TLS fixture on 18443.
