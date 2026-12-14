"""Lightweight 4-perspective web design arena + Working Tree diff gallery."""

import difflib
import html
import json
from pathlib import Path

PERSPECTIVES = [
    {"id": 1, "slug": "1-ux", "name": "UX & Clarity", "focus": "5-second comprehension, clear hierarchy, mobile ergonomics, zero friction."},
    {"id": 2, "slug": "2-a11y", "name": "Accessibility", "focus": "Semantic HTML5, native controls, visible focus, WCAG AA contrast, responsive."},
    {"id": 3, "slug": "3-perf", "name": "Performance", "focus": "Tiny DOM/CSS, zero external bloat, zero layout shift, clean states."},
    {"id": 4, "slug": "4-security", "name": "Security & Product", "focus": "Safe DOM/inputs (no XSS), zero clutter, focused user flow."},
]

USAGE_TIERS = {
    "low": {"designer_model": "flash_lite", "judge_model": "flash", "max_lines": 35, "notes": 2, "note_chars": 350},
    "medium": {"designer_model": "flash", "judge_model": "flash", "max_lines": 48, "notes": 3, "note_chars": 500},
    "high": {"designer_model": "inherit", "judge_model": "inherit", "max_lines": 65, "notes": 5, "note_chars": 800},
}

SOLVER_SCHEMA = {
    "type": "object",
    "properties": {"title": {"type": "string"}, "pitch": {"type": "string"}, "code": {"type": "string"}},
    "required": ["title", "pitch", "code"],
}

JUDGE_SCHEMA = {
    "type": "object",
    "properties": {
        "winner": {"type": "integer"},
        "winner_reason": {"type": "string"},
        "scores": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"id": {"type": "integer"}, "score": {"type": "integer"}, "verdict": {"type": "string"}},
                "required": ["id", "score", "verdict"],
            },
        },
    },
    "required": ["winner", "winner_reason", "scores"],
}


def load_user_prefs() -> dict:
    """Load per-user preferences from ~/.gemini/config/arena_prefs.json."""
    prefs_path = Path.home() / ".gemini" / "config" / "arena_prefs.json"
    if not prefs_path.exists():
        return {}
    try:
        data = json.loads(prefs_path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def load_learned_preferences(archive_dir: Path | None, limit: int, max_chars: int) -> str:
    """Read recent reasoning .txt files from the user's own ARENA archive folder."""
    if not archive_dir or not archive_dir.exists():
        return ""
    notes = sorted(archive_dir.glob("*/*.txt"), key=lambda p: p.stat().st_mtime, reverse=True)[:limit]
    chunks = []
    for note in notes:
        lines = [ln.strip() for ln in note.read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip()]
        summary = "\n".join(lines)[:max_chars]
        if summary:
            chunks.append(f"[{note.parent.name}]\n{summary}")
    return "\n".join(chunks)


def build_solver_prompt(p: dict, task: str, context: str, max_lines: int) -> str:
    """Build a compact prompt to minimize token usage while preserving output quality."""
    ctx = f"Context:\n{context}\n" if context else ""
    return (
        f"Role: {p['name']} ({p['focus']})\n"
        f"Task: {task}\n{ctx}"
        f"Rules: Return standalone HTML+<style> (minimal <script> only if needed), <={max_lines} lines, "
        "no CSS reset or filler comments. Do not edit files; return via `finish` "
        "(`title` 2-5 words, `pitch` 1 short sentence, `code`)."
    )


def build_judge_prompt(task: str, max_lines: int, entries: list, learned: str = "") -> str:
    """Build a compact judge prompt comparing the 4 code snippets directly."""
    blocks = "\n\n".join(
        f"### #{e['id']} {e['name']} ({e['lines']} lines) — {e['title']}\n```html\n{e['code']}\n```"
        for e in entries
    )
    pref = f"User preferences:\n{learned}\n\n" if learned else ""
    return (
        f"Judge 4 designs for: {task} (limit <={max_lines} lines).\n{pref}"
        "Score each 1-10 on brevity, visual/UX quality, correctness, and fit. "
        "Return `winner` (1-4), 1-sentence `winner_reason`, and `scores` (`id`, `score`, 1-sentence `verdict`).\n\n"
        f"{blocks}"
    )


def render_diff_html(original_code: str, new_code: str, start_line: int = 1) -> str:
    """Render a VS Code Working Tree style side-by-side diff with line numbers."""
    new_lines = new_code.splitlines()
    if not original_code.strip():
        rows = "".join(
            f'<tr><td class="ln add-ln">{start_line + i}</td>'
            f'<td class="code add">{html.escape(line) or " "}</td></tr>'
            for i, line in enumerate(new_lines)
        )
        return f'<table class="diff-tbl"><thead><tr><th colspan="2">New (from line {start_line})</th></tr></thead><tbody>{rows}</tbody></table>'

    orig_lines = original_code.splitlines()
    rows = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, orig_lines, new_lines).get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                txt = html.escape(orig_lines[i1 + k]) or " "
                rows.append(
                    f'<tr><td class="ln">{start_line + i1 + k}</td><td class="code">{txt}</td>'
                    f'<td class="ln">{start_line + j1 + k}</td><td class="code">{txt}</td></tr>'
                )
        else:
            for k in range(max(i2 - i1, j2 - j1)):
                l_num, l_txt, l_cls, l_ln = (
                    (str(start_line + i1 + k), html.escape(orig_lines[i1 + k]) or " ", "code del", "ln del-ln")
                    if k < (i2 - i1) else ("", " ", "code empty", "ln empty")
                )
                r_num, r_txt, r_cls, r_ln = (
                    (str(start_line + j1 + k), html.escape(new_lines[j1 + k]) or " ", "code add", "ln add-ln")
                    if k < (j2 - j1) else ("", " ", "code empty", "ln empty")
                )
                rows.append(
                    f'<tr><td class="{l_ln}">{l_num}</td><td class="{l_cls}">{l_txt}</td>'
                    f'<td class="{r_ln}">{r_num}</td><td class="{r_cls}">{r_txt}</td></tr>'
                )
    return (
        '<table class="diff-tbl"><thead><tr>'
        f'<th colspan="2">Previous (from line {start_line})</th>'
        f'<th colspan="2">Now (from line {start_line})</th>'
        f'</tr></thead><tbody>{"".join(rows)}</tbody></table>'
    )


def render_card_html(entry: dict, score_info: dict, is_winner: bool, original_code: str = "", start_line: int = 1) -> str:
    """Render one design card with sandboxed live preview and collapsible diff."""
    escaped_src = html.escape(entry["code"], quote=True)
    escaped_code = html.escape(entry["code"])
    diff_html = render_diff_html(original_code, entry["code"], start_line)
    score = html.escape(str(score_info.get("score", "-")))
    winner_badge = '<span class="badge win">WINNER</span>' if is_winner else ""
    win_cls = " card-win" if is_winner else ""
    return (
        f'<article class="card{win_cls}" data-id="{entry["id"]}">'
        '<header class="card-head">'
        f'<div><span class="badge">#{entry["id"]}</span> {winner_badge} '
        f'<strong>{html.escape(entry["title"])}</strong>'
        f'<div class="meta">{html.escape(entry["name"])} · {entry["lines"]} lines · Score: {score}/10</div></div>'
        '</header>'
        f'<p class="pitch">{html.escape(entry["pitch"])}</p>'
        f'<p class="verdict">Judge: {html.escape(str(score_info.get("verdict", "")))}</p>'
        f'<div class="frame-wrap"><iframe sandbox="allow-scripts" srcdoc="{escaped_src}" title="Design #{entry["id"]}"></iframe></div>'
        f'<details class="code-box"><summary>View / Copy Code ({entry["lines"]} lines)</summary>'
        '<button type="button" class="copy-btn" onclick="copyCode(this)">Copy</button>'
        f'<code class="raw-code" hidden>{escaped_code}</code>'
        f'<div class="diff-wrap">{diff_html}</div></details></article>'
    )


def render_gallery_html(task: str, max_lines: int, entries: list, judge: dict, original_code: str = "", start_line: int = 1) -> str:
    """Build a self-contained, zero-token comparison gallery HTML page."""
    score_map = {int(s["id"]): s for s in judge.get("scores", []) if "id" in s}
    winner_id = int(judge.get("winner", 1))
    cards = "\n".join(
        render_card_html(e, score_map.get(e["id"], {}), e["id"] == winner_id, original_code, start_line)
        for e in entries
    )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Arena Preview</title>
<style>
:root{{--bg:#0f1115;--card:#171a21;--bd:#2a2f3a;--tx:#e6e8ec;--mut:#9aa3b2;--acc:#4f8cff;--win:#22c55e}}
*{{box-sizing:border-box}}body{{margin:0;padding:16px;font:14px/1.45 system-ui,sans-serif;background:var(--bg);color:var(--tx)}}
.top{{display:flex;flex-wrap:wrap;gap:12px;justify-content:space-between;align-items:center;margin-bottom:16px;padding-bottom:12px;border-bottom:1px solid var(--bd)}}
.top h1{{margin:0 0 4px;font-size:18px}}.sub{{color:var(--mut);font-size:13px}}
.controls{{display:flex;gap:8px;flex-wrap:wrap}}
button{{background:var(--card);color:var(--tx);border:1px solid var(--bd);border-radius:6px;padding:6px 10px;cursor:pointer;font:inherit}}
button.active{{border-color:var(--acc);color:var(--acc)}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(440px,1fr));gap:16px}}.grid.single{{grid-template-columns:1fr}}
.card{{background:var(--card);border:1px solid var(--bd);border-radius:10px;padding:12px;display:flex;flex-direction:column;gap:8px}}.card-win{{border-color:var(--win)}}
.badge{{background:#242936;padding:2px 7px;border-radius:99px;font-size:12px}}.badge.win{{background:rgba(34,197,94,.18);color:var(--win);font-weight:600}}
.meta,.pitch,.verdict{{margin:0;font-size:12px;color:var(--mut)}}.verdict{{color:var(--tx)}}
.frame-wrap{{background:#fff;border-radius:6px;overflow:hidden;border:1px solid var(--bd);display:flex;justify-content:center}}
iframe{{width:100%;height:340px;border:0;background:#fff;transition:width .2s}}.mobile iframe{{width:375px}}
.code-box summary{{cursor:pointer;color:var(--acc);font-size:13px}}.copy-btn{{margin-top:8px;font-size:12px}}
.diff-wrap{{margin:8px 0 0;background:#0b0d11;border:1px solid var(--bd);border-radius:6px;overflow:auto;max-height:300px}}
.diff-tbl{{width:100%;border-collapse:collapse;font:12px/1.45 ui-monospace,SFMono-Regular,Consolas,monospace;table-layout:fixed}}
.diff-tbl th{{position:sticky;top:0;background:#161b22;color:var(--mut);text-align:left;padding:5px 8px;border-bottom:1px solid var(--bd);font-weight:600}}
.diff-tbl td.ln{{width:40px;padding:1px 6px;text-align:right;color:#6e7681;user-select:none;border-right:1px solid var(--bd);vertical-align:top}}
.diff-tbl td.code{{padding:1px 8px;white-space:pre-wrap;word-break:break-word;vertical-align:top}}
.diff-tbl td.del{{background:rgba(248,81,73,.16)}}.diff-tbl td.del-ln{{background:rgba(248,81,73,.28);color:#ffa198}}
.diff-tbl td.add{{background:rgba(46,160,67,.16)}}.diff-tbl td.add-ln{{background:rgba(46,160,67,.28);color:#7ee787}}
.diff-tbl td.empty{{background:#101318}}
</style></head><body>
<header class="top">
  <div>
    <h1>Arena — Winner: #{winner_id}</h1>
    <div class="sub">Task: {html.escape(task)} (limit &le;{max_lines} lines) · {html.escape(str(judge.get("winner_reason", "")))}</div>
    <div class="sub">Apply with zero extra usage: <code>apply #1</code>, <code>#2</code>, <code>#3</code>, or <code>#4</code> · Wrap up: <code>archive</code></div>
  </div>
  <div class="controls">
    <button type="button" class="active" onclick="setLayout(this)">2x2 Grid</button>
    <button type="button" onclick="focusCard(1,this)">#1</button>
    <button type="button" onclick="focusCard(2,this)">#2</button>
    <button type="button" onclick="focusCard(3,this)">#3</button>
    <button type="button" onclick="focusCard(4,this)">#4</button>
    <button type="button" onclick="toggleMobile(this)">Mobile 375px</button>
  </div>
</header>
<main class="grid" id="grid">{cards}</main>
<script>
function setLayout(btn){{document.getElementById('grid').classList.remove('single');document.querySelectorAll('.card').forEach(c=>c.style.display='');setActive(btn);}}
function focusCard(id,btn){{document.getElementById('grid').classList.add('single');document.querySelectorAll('.card').forEach(c=>c.style.display=Number(c.dataset.id)===id?'':'none');setActive(btn);}}
function toggleMobile(btn){{document.body.classList.toggle('mobile');btn.classList.toggle('active');}}
function setActive(btn){{document.querySelectorAll('.controls button:not(:last-child)').forEach(b=>b.classList.remove('active'));btn.classList.add('active');}}
function copyCode(btn){{const code=btn.parentElement.querySelector('.raw-code').textContent;navigator.clipboard.writeText(code);btn.textContent='Copied!';setTimeout(()=>btn.textContent='Copy',1200);}}
</script></body></html>"""


async def run_arena() -> None:
    """Execute 4 parallel perspective designers, 1 judge, and write gallery."""
    task = str(args.get("task") or "").strip()
    if not task:
        raise ValueError("Missing required args['task']")
    prefs = load_user_prefs()
    usage = str(args.get("usage") or prefs.get("usage") or "medium").lower()
    tier = USAGE_TIERS.get(usage, USAGE_TIERS["medium"])

    designer_model = args.get("model") or tier["designer_model"]
    judge_model = args.get("judge_model") or tier["judge_model"]
    max_lines = int(args.get("max_lines") or tier["max_lines"])
    output_dir = str(args.get("output_dir") or ".arena")
    original_code = str(args.get("original_code") or "")
    start_line = int(args.get("start_line") or 1)

    archive_dir_str = str(args.get("archive_dir") or (prefs.get("archive_dir") if prefs.get("archive_enabled") else "") or "").strip()
    archive_dir = Path(archive_dir_str) if archive_dir_str else None
    learned = load_learned_preferences(archive_dir, tier["notes"], tier["note_chars"])

    context = str(args.get("context") or "").strip()
    if learned:
        context = f"{context}\n\nLearned preferences:\n{learned}".strip()

    base = Path(WORKSPACES[0]) if WORKSPACES else Path.cwd()
    out_dir = Path(output_dir) if Path(output_dir).is_absolute() else base / output_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    phase(f"4 Designers ({usage} usage)")
    designs = await parallel(
        PERSPECTIVES,
        lambda p: agent(build_solver_prompt(p, task, context, max_lines), schema=SOLVER_SCHEMA, role=p["name"], model=designer_model),
    )

    entries = []
    for p, res in zip(PERSPECTIVES, designs):
        code = res["code"].strip()
        file_path = out_dir / f"design-{p['slug']}.html"
        file_path.write_text(code + "\n", encoding="utf-8")
        entries.append({
            "id": p["id"], "slug": p["slug"], "name": p["name"],
            "title": res["title"].strip(), "pitch": res["pitch"].strip(),
            "code": code, "lines": len(code.splitlines()), "file": str(file_path),
        })

    phase("Judge")
    judge = await agent(
        build_judge_prompt(task, max_lines, entries, learned),
        schema=JUDGE_SCHEMA,
        role="Arena Judge",
        model=judge_model,
    )

    gallery_path = out_dir / "gallery.html"
    gallery_path.write_text(render_gallery_html(task, max_lines, entries, judge, original_code, start_line), encoding="utf-8")

    score_map = {int(s["id"]): s for s in judge.get("scores", []) if "id" in s}
    log(f"Usage tier: {usage} (designers={designer_model}, judge={judge_model})")
    log(f"Gallery: {gallery_path}")
    log(f"Winner: #{judge['winner']} — {judge['winner_reason']}")
    for e in entries:
        s = score_map.get(e["id"], {})
        log(f"#{e['id']} ({e['lines']} lines, {s.get('score', '-')}/10): {e['title']} -> {e['file']}")


if "agent" in globals() and "parallel" in globals():
    await run_arena()
