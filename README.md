# Arena — Lightweight `/arena` Skill for Antigravity

Compare **4 short web UI designs** in parallel (UX, Accessibility, Performance, Security) + **1 judge**, preview them side-by-side with a **Working Tree diff** in `.arena/gallery.html` (zero extra usage), and let Arena learn what *you* prefer over time.

## Install (1 command)

**Windows (PowerShell):**
```powershell
git clone https://github.com/maxitaxi200967/arena.git "$env:USERPROFILE\.gemini\config\plugins\arena"
```

**macOS / Linux / WSL:**
```bash
git clone https://github.com/maxitaxi200967/arena.git ~/.gemini/config/plugins/arena
```

*(Using Antigravity inside WSL? Clone into `~/.gemini/config/plugins/arena` or symlink your Windows clone into `~/.gemini/config/plugins/arena`.)*

## Usage

Type `/arena` followed by what you want to change:

```text
/arena make the navbar dropdown cleaner
/arena low redesign the login card
/arena high build a pricing comparison section
```

On your first `/arena` run, Antigravity asks two quick questions (saved locally in `~/.gemini/config/arena_prefs.json`, never in this repo):
1. **Archive & Learning folder:** Whether to create an `ARENA` folder on your Desktop (`Desktop/ARENA/<subject>/`) storing past galleries and `reasoning.txt` so future runs adapt to *your* taste.
2. **Usage tier:**
   - **Low:** `flash_lite` designers + `flash` judge (lowest usage, concise `<=35` lines)
   - **Medium (Recommended):** `flash` designers + `flash` judge (best quality-to-usage balance, `<=48` lines)
   - **High:** Your active chat model for all 5 agents (`<=65` lines)

## Workflow

1. Run `/arena <what to change>` — generates `.arena/gallery.html` with 4 live previews + Working Tree side-by-side diff.
2. Open `.arena/gallery.html` in any browser (zero token usage).
3. Reply `apply #2` (or `#1`–`#4`, or `merge #1 and #3`) to apply the exact code.
4. When done, reply `archive` / `done` to move `.arena/` to `Desktop/ARENA/<subject>/` with a `reasoning.txt` summary and keep your project clean.
