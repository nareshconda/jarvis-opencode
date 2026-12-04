# Changelog

## 1.1.0 (2026-12-04): first public release
- Works on its own: settings in `~/.config/jnc/config.env`, no other app needed.
  Reading an existing `.env` with `JARVIS_ENV` still works, and a jnc 1.0 config in
  `~/.config/jarvis-code/` is picked up automatically.
- Waking PCs: Wake-on-LAN (`JNC_WOL_LIGHT`, `JNC_WOL_HEAVY`) or any Home Assistant
  button or switch (`JNC_WAKE_LIGHT_ENTITY`, `JNC_WAKE_HEAVY_ENTITY`).
- Restart command is optional; the menu shows `r` only when one is set.
- Project-specific rules moved out of the code: put them in your project's `AGENTS.md`.
- Review rules: grep for exact names, read at most 100 lines, keep findings in
  `.jnc-notes.md` so they survive context summaries.
- Unset slots are skipped in `--check`. Offline unit tests and CI added.

## 1.0 (2026-12-01): private
- Six slots (Mac, Light and Heavy × Fast and Better) on Ollama, OpenCode v2 config
  written per session, context baked into a `jc-<slot>:<n>k` model copy,
  `--test` edit check, Mac GPU-limit and purge over SSH, Home Assistant wake.
