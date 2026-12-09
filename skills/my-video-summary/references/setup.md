# Onboarding

Runs on the first use, when watch is missing, or with `--setup`. The watch plugin owns its own settings: the questions and flags come from **watch's `SKILL.md`, section "First run and setup"**, at `<watch_skill_dir>/SKILL.md`. Read that section before asking anything; this file only decides *which* path to take.

## 1. Install watch if missing

If preflight says `watch_installed: false`:

```bash
claude plugin marketplace add bradautomates/claude-video
claude plugin install watch@claude-video
```

Tell the user it was installed (new slash commands appear after `/reload-plugins`; this skill calls watch's scripts directly, so no reload is needed). Re-run preflight. If it is still not found, stop and show the user the command output.

## 2. Choose the path

| Preflight state | What to do |
|---|---|
| Just installed, or `watch_setup.first_run: true` | **Ask** the questions in watch's "First run and setup": engine first, then (local engine only) detail and transcription backend. Apply each answer with watch's `setup.py` exactly as that section describes, including API-key handling. |
| `watch_setup.first_run: false` | **Confirm.** Ask one AskUserQuestion round with the same questions, putting the current value first in each, labelled "(current)": engine = `watch_setup.engine`, detail = `watch_setup.watch_detail`, backend = `watch_setup.configured_backend`. Skip detail and backend when the engine is gemini. If everything stays the same, change nothing. If something changes, apply it with watch's `setup.py` flags (`--engine`, `--detail`, `--backend`). |

Never print or echo API keys; key entry follows watch's instructions.

## 3. Record onboarding

When watch's setup exits 0 and preflight shows `first_run: false`:

```bash
mkdir -p ~/.config/my-video-summary && printf 'ONBOARDED=true\n' > ~/.config/my-video-summary/config
```

Done when preflight reports `onboarded: true`. If only `--setup` was passed (no URL), stop here and report the saved settings. Otherwise return to step 2 of `SKILL.md`.
