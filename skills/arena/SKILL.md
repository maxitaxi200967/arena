---
name: arena
description: >-
  Run a lightweight 4-perspective web UI design arena (/arena <what to change>)
  with Low/Medium/High usage tiers, a Working Tree diff HTML gallery, and
  optional local Desktop/ARENA preference learning.
---

# Arena (`/arena <what to change>`)

Runs 4 specialized UI designers in parallel + 1 judge via `run_workflow` (5 calls total), writes `.arena/gallery.html` with live previews + a Working Tree side-by-side diff, and learns from the user's own `Desktop/ARENA` notes (if opted in).

## Step 1: First-Run Setup (`~/.gemini/config/arena_prefs.json`)

Check if `~/.gemini/config/arena_prefs.json` exists. If it does **not** exist yet, use `ask_question` before running the first arena:

1. **Archive & learning folder:** Ask whether to create an `ARENA` folder on their Desktop (`Desktop/ARENA/<subject>/`) to save finished designs and `reasoning.txt` so `/arena` learns what they like best.
   - Options: `["Yes — save to Desktop/ARENA (Recommended)", "No — only use temporary .arena/ preview"]`
2. **Usage tier:** Ask which usage tier to use by default.
   - Options: `["Medium — Flash designers + Flash judge (Recommended)", "Low — Flash-Lite designers + Flash judge (lowest usage)", "High — Active model for all 5 agents"]`

Resolve the Desktop path dynamically (on WSL: `wslpath "$(cmd.exe /C 'echo %USERPROFILE%' 2>/dev/null | tr -d '\r')/Desktop/ARENA"`, otherwise `~/Desktop/ARENA`) and save `~/.gemini/config/arena_prefs.json`:
```json
{"archive_enabled": true, "archive_dir": "/resolved/path/to/Desktop/ARENA", "usage": "medium"}
```
Never store personal paths or preferences inside the plugin directory.

## Step 2: Run the Arena

1. Parse `task` from the user's `/arena ...` prompt (and any inline tier override like `low`, `medium`, or `high`).
2. If modifying an existing file, read **only** the relevant lines and pass:
   - `context`: concise stack/style notes
   - `original_code`: exact existing snippet being replaced
   - `start_line`: starting line number in the file
   - `file_labels` / `file_lines` (optional): `{"css": "style.css", "html": "page.php"}` and `{"css": 160, "html": 177}` so each changed file gets its own closed diff dropdown with real line numbers.
3. Resolve the absolute path to `scripts/web_arena.py` inside this skill directory and call `run_workflow`:
   - `ScriptPath`: `<resolved-path-to>/skills/arena/scripts/web_arena.py`
   - `Description`: `Run 4-perspective web design arena`
   - `Args`:
     ```json
     {
       "task": "<user design request>",
       "context": "<concise stack/style notes>",
       "original_code": "<optional existing code snippet>",
       "start_line": 1,
       "usage": "medium",
       "output_dir": ".arena"
     }
     ```
4. Wait for `run_workflow` to finish. Link `.arena/gallery.html` and list the Judge's winner, scores, and line counts. Tell the user they can preview `.arena/gallery.html` in any browser (or VS Code Live Preview) with zero extra usage.

## Step 3: Apply a Chosen Design (Zero Re-generation)

When the user replies with a choice (e.g., `apply #2`, `use #4`, or `merge #1 and #3`):
1. Read only the chosen `.arena/design-<n>-*.html` file(s).
2. Apply that exact short design to the target file without re-running the arena.

## Step 4: Archive & Learn When Finished

When the user finishes with the task (says `done`, `archive`, or confirms it works):
1. Check `~/.gemini/config/arena_prefs.json`:
   - If `archive_enabled` is `true`, create `<archive_dir>/<subject-slug>/`, move `.arena/*` (`gallery.html` and `design-*.html`) into it, delete `.arena/`, and write `reasoning.txt` recording:
     - Subject & date
     - Chosen design (`#n`) and why
     - Follow-up tweaks requested (what to keep, remove, or simplify)
     - Reusable style/UX preferences
   - If `archive_enabled` is `false`, simply delete `.arena/` when asked to clean up.
