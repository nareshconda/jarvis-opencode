# Project notes for the agent

OpenCode reads `AGENTS.md` from the project folder on every request, so keep this
file short (under ~1,000 words). Put only what the agent can't find by grepping.

- The live entry point is `server.py` (about 10,000 lines). Ignore `old/` and `*_backup.py`.
- Templates are in `templates/`, static files in `static/`, Kubernetes manifests in `k8s/`.
- Settings come from `.env`. Never open it; ask me if you need a value.
- Run the unit tests with `python3 -m pytest -q tests/` after changing anything in `app/`.
