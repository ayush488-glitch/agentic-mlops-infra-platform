# Local workspace

Use Python 3.12 in a virtual environment and install api/requirements.txt.
Copy the licensed Affect UI Pro clean components button, text-field, spinner and stat-card (each named NAME-clean.tsx) to web/pro locally. Keep licensed sources and bundles out of Git.
Run `npm --prefix web ci && npm --prefix web run build`, then `ops/compose up -d --build`.
Open http://127.0.0.1:18180 and use pilot@example.test with Mailpit at http://127.0.0.1:18025. These addresses and HTTP cookies are for loopback development only.
Run `python checks/workspace.py`. Preserve .local/db with the database volume.
