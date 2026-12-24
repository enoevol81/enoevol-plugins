"""Agent Loadout Console — a local control panel for Claude Code, Codex and Hermes.

Scans what each AI tool loads (skills, plugins, MCP servers, agents, commands),
estimates how much text that adds to every session, counts what was actually
used in the last 30 days, and lets you turn things on/off, open their folder,
or delete them (deletes are moved to a recoverable trash folder).

Usage:
    python console.py                  # start the console at http://127.0.0.1:4317
    python console.py --summary        # print a short read-only report and exit
    python console.py --snapshot out.json   # write a scan to a file and exit

Your scan never leaves your machine. Every config edit is backed up first to
~/.agent-console/backups.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
import webbrowser
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

try:
    import yaml  # PyYAML, used only for reading Hermes config
except ImportError:  # pragma: no cover
    yaml = None

HOME = Path.home()
CLAUDE = HOME / ".claude"
CLAUDE_JSON = HOME / ".claude.json"
CODEX = HOME / ".codex"
# Hermes lives in %LOCALAPPDATA% on Windows and ~/.hermes elsewhere
HERMES = Path(os.environ.get("LOCALAPPDATA", HOME / "AppData/Local")) / "hermes" if os.name == "nt" else HOME / ".hermes"
STATE_DIR = HOME / ".agent-console"
BACKUPS = STATE_DIR / "backups"
TRASH = STATE_DIR / "trash"
STASH_FILE = STATE_DIR / "stash.json"
HERE = Path(__file__).resolve().parent
WINDOW_DAYS = 30
PORT = 4317

AGENTS = {
    "claude": {"name": "Claude Code", "home": CLAUDE},
    "codex": {"name": "Codex", "home": CODEX},
    "hermes": {"name": "Hermes", "home": HERMES},
}


# ───────────────────────── helpers ─────────────────────────

def now_ms() -> int:
    return int(time.time() * 1000)


def cutoff_ts() -> float:
    return time.time() - WINDOW_DAYS * 86400


def est_tokens(text: str) -> int:
    """Rough token estimate: ~4 characters per token, plus a little overhead per entry."""
    return max(1, round(len(text) / 4)) + 8 if text else 0


def read_json(p: Path, default=None):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return default


def frontmatter(md_path: Path) -> dict:
    """Read name/description from a SKILL.md / agent .md YAML front matter."""
    try:
        text = md_path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return {}
    m = re.match(r"^---\s*\n(.*?)\n---", text, re.S)
    if not m:
        return {}
    block = m.group(1)
    if yaml:
        try:
            data = yaml.safe_load(block)
            if isinstance(data, dict):
                return {k: (v if isinstance(v, str) else json.dumps(v)) for k, v in data.items() if v is not None}
        except Exception:
            pass
    # No PyYAML: read top-level keys, joining indented lines (folded ">-" descriptions)
    out, key = {}, None
    for line in block.splitlines():
        mm = re.match(r"^(\w[\w-]*):\s*(.*)$", line)
        if mm:
            key, val = mm.group(1), mm.group(2).strip()
            out[key] = "" if re.fullmatch(r"[>|][+-]?", val) else val.strip('"\'')
        elif key and line.startswith((" ", "\t")) and line.strip():
            out[key] = (out[key] + " " + line.strip()).strip()
    return out


def toml_frontish(path: Path) -> dict:
    out = {}
    try:
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            mm = re.match(r'^(name|description)\s*=\s*"(.*)"\s*$', line)
            if mm:
                out[mm.group(1)] = mm.group(2)
    except Exception:
        pass
    return out


def tilde(p) -> str:
    s = str(p)
    h = str(HOME)
    return "~" + s[len(h):] if s.lower().startswith(h.lower()) else s


def iso(ts_ms):
    if not ts_ms:
        return None
    return datetime.fromtimestamp(ts_ms / 1000, tz=timezone.utc).isoformat(timespec="seconds")


def write_keeping_newlines(path: Path, lines: list[str]):
    """Write lines back using the file's existing line ending (CRLF on most Windows configs)."""
    raw = path.read_bytes() if path.exists() else b""
    nl = "\r\n" if b"\r\n" in raw else "\n"
    with path.open("w", encoding="utf-8", newline="") as fh:
        fh.write(nl.join(lines) + nl)


def backup(path: Path):
    if not path.exists():
        return
    BACKUPS.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    shutil.copy2(path, BACKUPS / f"{stamp}__{path.parent.name}__{path.name}")


def load_stash() -> dict:
    return read_json(STASH_FILE, {}) or {}


def save_stash(d: dict):
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    STASH_FILE.write_text(json.dumps(d, indent=2), encoding="utf-8")


def move_to_trash(src: Path, label: str) -> str:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    dest_dir = TRASH / f"{stamp}__{label}"
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / src.name
    shutil.move(str(src), str(dest))
    (dest_dir / "_origin.json").write_text(json.dumps({"from": str(src), "label": label, "at": stamp}), encoding="utf-8")
    return str(dest)


def open_folder(target: Path):
    if hasattr(os, "startfile"):
        os.startfile(str(target))
    else:
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(target)])


def run_cli(args: list[str], cwd=None, stdin: str | None = None) -> tuple[bool, str]:
    exe = shutil.which(args[0])
    if not exe:
        return False, f"{args[0]} command not found"
    try:
        p = subprocess.run([exe, *args[1:]], cwd=cwd, input=stdin, capture_output=True, text=True, timeout=90)
        out = (p.stdout + p.stderr).strip()
        return p.returncode == 0, out[-600:]
    except Exception as e:  # pragma: no cover
        return False, str(e)


def item(agent, kind, name, **kw) -> dict:
    d = {
        "id": f"{agent}:{kind}:{kw.get('scope', 'user')}:{name}",
        "agent": agent, "kind": kind, "name": name,
        "description": "", "source": "standalone", "scope": "user",
        "enabled": True, "tokens": 0, "tokensKnown": True, "uses": 0, "lastUsed": None,
        "path": None, "folder": None, "canToggle": False, "canDelete": False, "note": "",
    }
    d.update(kw)
    d["id"] = f"{agent}:{kind}:{d['scope']}:{d['source']}:{name}"
    return d


# ───────────────────────── Claude Code ─────────────────────────

def claude_usage():
    """Count tool calls in Claude Code session logs from the last 30 days."""
    skills, mcp, agents = {}, {}, {}
    sessions, calls = 0, 0
    cut = cutoff_ts()
    root = CLAUDE / "projects"
    if not root.exists():
        return skills, mcp, agents, sessions, calls
    for f in root.rglob("*.jsonl"):
        try:
            if f.stat().st_mtime < cut:
                continue
        except OSError:
            continue
        if "subagents" not in f.parts:
            sessions += 1
        try:
            with f.open(encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    if "<command-name>/" in line:
                        # skills started by typing /name (or /plugin:name)
                        tsm = re.search(r'"timestamp":"([^"]+)"', line)
                        for cmd in re.findall(r"<command-name>/([\w:.-]+)</command-name>", line):
                            bump(skills, cmd, tsm.group(1) if tsm else None)
                    if '"tool_use"' not in line:
                        continue
                    try:
                        rec = json.loads(line)
                    except Exception:
                        continue
                    ts = rec.get("timestamp")
                    content = (rec.get("message") or {}).get("content")
                    if not isinstance(content, list):
                        continue
                    for c in content:
                        if not isinstance(c, dict) or c.get("type") != "tool_use":
                            continue
                        calls += 1
                        n = c.get("name") or ""
                        inp = c.get("input") or {}
                        if n == "Skill":
                            key = str(inp.get("skill") or inp.get("command") or "")
                            if key:
                                bump(skills, key, ts)
                        elif n.startswith("mcp__"):
                            parts = n.split("__")
                            if len(parts) >= 3:
                                bump(mcp, parts[1], ts)
                        elif n in ("Agent", "Task"):
                            key = str(inp.get("subagent_type") or "general-purpose")
                            bump(agents, key, ts)
        except OSError:
            continue
    return skills, mcp, agents, sessions, calls


def bump(d, key, ts):
    e = d.setdefault(key, {"uses": 0, "last": None})
    e["uses"] += 1
    if ts and (e["last"] is None or ts > e["last"]):
        e["last"] = ts


def lookup_use(table: dict, *keys, tail: bool = True):
    for k in keys:
        if k in table:
            return table[k]
    if not tail:
        return {"uses": 0, "last": None}
    # plugin skills are logged as "plugin:skill"; match on the tail too
    for k in keys:
        for tk, v in table.items():
            if tk.split(":")[-1] == k:
                return v
    return {"uses": 0, "last": None}


def scan_claude():
    items = []
    s_use, m_use, a_use, sessions, calls = claude_usage()
    settings = read_json(CLAUDE / "settings.json", {}) or {}
    enabled_map = settings.get("enabledPlugins") or {}
    installed = (read_json(CLAUDE / "plugins" / "installed_plugins.json", {}) or {}).get("plugins", {})

    for key, entries in installed.items():
        if not entries:
            continue
        ent = entries[0]
        pdir = Path(ent.get("installPath", ""))
        pname = key.split("@")[0]
        on = bool(enabled_map.get(key, False))
        children = []
        for skill_md in sorted(pdir.glob("skills/*/SKILL.md")):
            fm = frontmatter(skill_md)
            nm = fm.get("name") or skill_md.parent.name
            desc = fm.get("description", "")
            u = lookup_use(s_use, f"{pname}:{nm}", nm, tail=False)
            children.append(item("claude", "skill", nm, description=desc, source=pname, enabled=on,
                                 tokens=est_tokens(nm + desc) if on else 0, potentialTokens=est_tokens(nm + desc),
                                 uses=u["uses"], lastUsed=u["last"], path=tilde(skill_md.parent), folder=str(skill_md.parent),
                                 note="Turned on/off with its plugin"))
        for md in sorted(pdir.glob("agents/*.md")):
            fm = frontmatter(md)
            nm = fm.get("name") or md.stem
            desc = fm.get("description", "")
            u = lookup_use(a_use, f"{pname}:{nm}", nm, tail=False)
            children.append(item("claude", "agent", nm, description=desc, source=pname, enabled=on,
                                 tokens=est_tokens(nm + desc) if on else 0, potentialTokens=est_tokens(nm + desc),
                                 uses=u["uses"], lastUsed=u["last"], path=tilde(md), folder=str(md.parent),
                                 note="Turned on/off with its plugin"))
        for md in sorted(pdir.glob("commands/*.md")):
            fm = frontmatter(md)
            nm = md.stem
            desc = fm.get("description", "")
            u = lookup_use(s_use, f"{pname}:{nm}", nm, tail=False)
            children.append(item("claude", "command", nm, description=desc, source=pname, enabled=on,
                                 tokens=est_tokens(nm + desc) if on else 0, potentialTokens=est_tokens(nm + desc),
                                 uses=u["uses"], lastUsed=u["last"], path=tilde(md), folder=str(md.parent),
                                 note="Turned on/off with its plugin"))
        mcp_cfg = read_json(pdir / ".mcp.json", {}) or {}
        servers = mcp_cfg.get("mcpServers", mcp_cfg) if isinstance(mcp_cfg, dict) else {}
        for sname in servers if isinstance(servers, dict) else []:
            u = lookup_use(m_use, f"plugin_{pname}_{sname}", sname, tail=False)
            children.append(item("claude", "mcp", sname, source=pname, enabled=on, tokensKnown=False,
                                 uses=u["uses"], lastUsed=u["last"], path=tilde(pdir / ".mcp.json"), folder=str(pdir),
                                 note="Turned on/off with its plugin"))
        tot = sum(c["tokens"] for c in children)
        uses = sum(c["uses"] for c in children)
        last = max([c["lastUsed"] for c in children if c["lastUsed"]] or [None]) if any(c["lastUsed"] for c in children) else None
        items.append(item("claude", "plugin", pname, description=f"{len(children)} parts · v{ent.get('version', '?')}",
                          source=key.split("@")[-1], enabled=on, tokens=tot,
                          potentialTokens=sum(c.get("potentialTokens", 0) for c in children),
                          uses=uses, lastUsed=last, path=tilde(pdir), folder=str(pdir),
                          canToggle=True, canDelete=True, pluginKey=key, parts=len(children)))
        link_parts(items[-1], children)
        items.extend(children)

    # standalone skills (and ones this console switched off)
    for base, on in ((CLAUDE / "skills", True), (CLAUDE / "skills-disabled", False)):
        for skill_md in sorted(base.glob("*/SKILL.md")) if base.exists() else []:
            fm = frontmatter(skill_md)
            nm = fm.get("name") or skill_md.parent.name
            desc = fm.get("description", "")
            u = lookup_use(s_use, nm, skill_md.parent.name)
            items.append(item("claude", "skill", nm, description=desc, enabled=on,
                              tokens=est_tokens(nm + desc) if on else 0, potentialTokens=est_tokens(nm + desc),
                              uses=u["uses"], lastUsed=u["last"], path=tilde(skill_md.parent), folder=str(skill_md.parent),
                              canToggle=True, canDelete=True, dirName=skill_md.parent.name))
    for base, on in ((CLAUDE / "agents", True), (CLAUDE / "agents-disabled", False)):
        for md in sorted(base.glob("*.md")) if base.exists() else []:
            fm = frontmatter(md)
            nm = fm.get("name") or md.stem
            desc = fm.get("description", "")
            u = lookup_use(a_use, nm)
            items.append(item("claude", "agent", nm, description=desc, enabled=on,
                              tokens=est_tokens(nm + desc) if on else 0, potentialTokens=est_tokens(nm + desc),
                              uses=u["uses"], lastUsed=u["last"], path=tilde(md), folder=str(md.parent),
                              canToggle=True, canDelete=True, fileName=md.name))

    # MCP servers: user scope and per-project scope in ~/.claude.json, plus ~/.claude/mcp.json
    cj = read_json(CLAUDE_JSON, {}) or {}
    stash = load_stash().get("claude-mcp", {})
    for sname in (cj.get("mcpServers") or {}):
        u = lookup_use(m_use, sname)
        items.append(item("claude", "mcp", sname, scope="user", enabled=True, tokensKnown=False,
                          uses=u["uses"], lastUsed=u["last"], path="~/.claude.json", folder=str(HOME),
                          canToggle=True, canDelete=True))
    for proj, pdata in (cj.get("projects") or {}).items():
        for sname in (pdata.get("mcpServers") or {}):
            u = lookup_use(m_use, sname)
            items.append(item("claude", "mcp", sname, scope=proj, enabled=True, tokensKnown=False,
                              uses=u["uses"], lastUsed=u["last"], path=f"~/.claude.json → {proj}", folder=proj,
                              canToggle=True, canDelete=True, note=f"Only loads in {proj}"))
    for scope, servers in stash.items():
        for sname in servers:
            u = lookup_use(m_use, sname)
            items.append(item("claude", "mcp", sname, scope=scope, enabled=False, tokensKnown=False,
                              uses=u["uses"], lastUsed=u["last"], path="~/.agent-console/stash.json",
                              folder=str(STATE_DIR), canToggle=True, canDelete=True,
                              note="Switched off by this console"))
    return items, sessions, calls


# ───────────────────────── Codex ─────────────────────────

def toml_sections(text: str):
    """Yield (header, start_line, end_line) for each [section] in a TOML file."""
    lines = text.splitlines()
    heads = [(i, l.strip()) for i, l in enumerate(lines) if re.match(r"^\s*\[[^\[]", l)]
    for idx, (i, h) in enumerate(heads):
        end = heads[idx + 1][0] if idx + 1 < len(heads) else len(lines)
        yield h, i, end


def codex_config():
    p = CODEX / "config.toml"
    text = p.read_text(encoding="utf-8") if p.exists() else ""
    plugins, mcps = {}, {}
    lines = text.splitlines()
    for h, s, e in toml_sections(text):
        body = "\n".join(lines[s + 1:e])
        en = re.search(r"^\s*enabled\s*=\s*(true|false)", body, re.M)
        m = re.match(r'^\[plugins\."([^"]+)"\]$', h)
        if m:
            plugins[m.group(1)] = (en.group(1) == "true") if en else True
        m = re.match(r'^\[mcp_servers\.([^.\]]+|"[^"]+")\]$', h)
        if m:
            mcps[m.group(1).strip('"')] = (en.group(1) == "true") if en else True
    return plugins, mcps


def codex_usage(skill_names, mcp_names):
    s_use, m_use = {}, {}
    sessions, calls = 0, 0
    cut = cutoff_ts()
    root = CODEX / "sessions"
    if not root.exists():
        return s_use, m_use, sessions, calls
    for f in root.rglob("*.jsonl"):
        try:
            if f.stat().st_mtime < cut:
                continue
            fh = f.open(encoding="utf-8", errors="replace")
        except OSError:
            continue
        sessions += 1
        # Only look inside actual tool calls: session headers also *list* every skill,
        # which would otherwise count as a use.
        with fh:
            for line in fh:
                if '"function_call"' not in line and '"custom_tool_call"' not in line:
                    continue
                try:
                    rec = json.loads(line)
                except Exception:
                    continue
                p = rec.get("payload") or {}
                if p.get("type") not in ("function_call", "custom_tool_call"):
                    continue
                calls += 1
                ts = rec.get("timestamp")
                name = str(p.get("name") or "")
                body = str(p.get("arguments") or p.get("input") or "")
                for n in skill_names:
                    if re.search(r"[\\/]" + re.escape(n) + r"[\\/]+SKILL\.md", body):
                        bump(s_use, n, ts)
                for n in mcp_names:
                    if name.startswith(f"mcp__{n}__") or name.startswith(f"{n}__") or p.get("namespace") == n:
                        bump(m_use, n, ts)
    return s_use, m_use, sessions, calls


def scan_codex():
    items = []
    if not CODEX.exists():
        return items, 0, 0
    plugins, mcps = codex_config()
    skill_dirs = []
    for base, on in ((CODEX / "skills", True), (CODEX / "skills-disabled", False)):
        for md in sorted(base.glob("*/SKILL.md")) if base.exists() else []:
            skill_dirs.append((md, on))
    plugin_skill = {}
    cache = CODEX / "plugins" / "cache"
    for key in plugins:
        name, _, mkt = key.partition("@")
        cands = [d for d in (cache / mkt / name,) if d.exists()]
        if not cands:
            cands = list(cache.glob(f"*/{name}"))
        plugin_skill[key] = sorted(cands[0].rglob("SKILL.md")) if cands else []
    all_skill_names = {md.parent.name for md, _ in skill_dirs} | {md.parent.name for v in plugin_skill.values() for md in v}
    s_use, m_use, sessions, calls = codex_usage(all_skill_names, list(mcps))

    for md, on in skill_dirs:
        fm = frontmatter(md)
        nm = fm.get("name") or md.parent.name
        desc = fm.get("description", "")
        u = s_use.get(md.parent.name, {"uses": 0, "last": None})
        items.append(item("codex", "skill", nm, description=desc, enabled=on,
                          tokens=est_tokens(nm + desc) if on else 0, potentialTokens=est_tokens(nm + desc),
                          uses=u["uses"], lastUsed=u["last"], path=tilde(md.parent), folder=str(md.parent),
                          canToggle=True, canDelete=True, dirName=md.parent.name))
    for key, on in plugins.items():
        name, _, mkt = key.partition("@")
        children = []
        for md in plugin_skill.get(key, []):
            fm = frontmatter(md)
            nm = fm.get("name") or md.parent.name
            desc = fm.get("description", "")
            u = s_use.get(md.parent.name, {"uses": 0, "last": None})
            children.append(item("codex", "skill", nm, description=desc, source=name, enabled=on,
                                 tokens=est_tokens(nm + desc) if on else 0, potentialTokens=est_tokens(nm + desc),
                                 uses=u["uses"], lastUsed=u["last"], path=tilde(md.parent), folder=str(md.parent),
                                 note="Turned on/off with its plugin"))
        # dedupe skills that appear in several versions of a cached plugin
        seen, uniq = set(), []
        for c in children:
            if c["name"] in seen:
                continue
            seen.add(c["name"])
            uniq.append(c)
        pdir = next(iter(cache.glob(f"*/{name}")), None)
        last = max([c["lastUsed"] for c in uniq if c["lastUsed"]], default=None)
        items.append(item("codex", "plugin", name, description=f"{len(uniq)} skills", source=mkt, enabled=on,
                          tokens=sum(c["tokens"] for c in uniq), potentialTokens=sum(c["potentialTokens"] for c in uniq),
                          uses=sum(c["uses"] for c in uniq), lastUsed=last,
                          path=tilde(pdir) if pdir else "~/.codex/config.toml", folder=str(pdir or CODEX),
                          canToggle=True, canDelete=True, pluginKey=key, parts=len(uniq)))
        link_parts(items[-1], uniq)
        items.extend(uniq)
    for sname, on in mcps.items():
        u = m_use.get(sname, {"uses": 0, "last": None})
        items.append(item("codex", "mcp", sname, enabled=on, tokensKnown=False, uses=u["uses"], lastUsed=u["last"],
                          path="~/.codex/config.toml", folder=str(CODEX), canToggle=True, canDelete=True))
    for base, on in ((CODEX / "agents", True), (CODEX / "agents-disabled", False)):
        for t in sorted(base.glob("*.toml")) if base.exists() else []:
            fm = toml_frontish(t)
            nm = fm.get("name") or t.stem
            desc = fm.get("description", "")
            items.append(item("codex", "agent", nm, description=desc, enabled=on,
                              tokens=est_tokens(nm + desc) if on else 0, potentialTokens=est_tokens(nm + desc),
                              path=tilde(t), folder=str(t.parent), canToggle=True, canDelete=True, fileName=t.name))
    return items, sessions, calls


# ───────────────────────── Hermes ─────────────────────────

def hermes_config() -> dict:
    p = HERMES / "config.yaml"
    if not p.exists():
        return {}
    if not yaml:
        return hermes_config_basic(p.read_text(encoding="utf-8", errors="replace"))
    try:
        return yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    except Exception:
        return {}


def hermes_config_basic(text: str) -> dict:
    """Without PyYAML, read only what the scan needs: section keys and their string lists."""
    cfg, section, key = {}, None, None
    for line in text.splitlines():
        if m := re.match(r"^([\w-]+):\s*$", line):
            section, key = cfg.setdefault(m.group(1), {}), None
        elif re.match(r"^\S", line):
            section = None
        elif section is not None and (m := re.match(r"^  ([\w-]+):\s*(?:\[(.*)\])?\s*$", line)):
            key = m.group(1)
            section[key] = [x.strip().strip("'\"") for x in (m.group(2) or "").split(",") if x.strip()]
        elif section is not None and key and (m := re.match(r"^\s+- (.+)$", line)):
            section[key].append(m.group(1).strip().strip("'\""))
    return cfg


def scan_hermes():
    items = []
    if not HERMES.exists():
        return items, 0, 0
    cfg = hermes_config()
    disabled = set(((cfg.get("skills") or {}).get("disabled") or []))
    usage = read_json(HERMES / "skills" / ".usage.json", {}) or {}
    cut = cutoff_ts()
    for md in sorted((HERMES / "skills").rglob("SKILL.md")):
        rel = md.relative_to(HERMES / "skills")
        if rel.parts[0].startswith("."):
            continue  # .archive etc.
        fm = frontmatter(md)
        nm = fm.get("name") or md.parent.name
        desc = fm.get("description", "")
        on = nm not in disabled and md.parent.name not in disabled
        u = usage.get(nm) or usage.get(md.parent.name) or {}
        last = u.get("last_used_at")
        recent = 0
        if last:
            try:
                recent = u.get("use_count", 0) if datetime.fromisoformat(last).timestamp() >= cut else 0
            except Exception:
                recent = 0
        category = rel.parts[0] if len(rel.parts) > 2 else "standalone"
        items.append(item("hermes", "skill", nm, description=desc, source=category, enabled=on,
                          tokens=est_tokens(nm + desc) if on else 0, potentialTokens=est_tokens(nm + desc),
                          uses=recent, usesAllTime=u.get("use_count", 0), lastUsed=last,
                          path=tilde(md.parent), folder=str(md.parent), canToggle=True, canDelete=True,
                          dirName=md.parent.name))
    pcfg = cfg.get("plugins") or {}
    en = set(pcfg.get("enabled") or [])
    for d in sorted((HERMES / "plugins").iterdir()) if (HERMES / "plugins").exists() else []:
        if not d.is_dir():
            continue
        y = {}
        if (d / "plugin.yaml").exists() and yaml:
            try:
                y = yaml.safe_load((d / "plugin.yaml").read_text(encoding="utf-8")) or {}
            except Exception:
                y = {}
        desc = str(y.get("description", "")) if isinstance(y, dict) else ""
        items.append(item("hermes", "plugin", d.name, description=desc, source="hermes", enabled=d.name in en,
                          tokensKnown=False, path=tilde(d), folder=str(d), canToggle=True, canDelete=True))
    for sname in (cfg.get("mcp_servers") or {}):
        items.append(item("hermes", "mcp", sname, tokensKnown=False, path="config.yaml", folder=str(HERMES),
                          canToggle=False, canDelete=False, note="Edit in Hermes settings"))
    sessions = 0
    sdir = HERMES / "sessions"
    if sdir.exists():
        for f in sdir.iterdir():
            try:
                if f.stat().st_mtime >= cut:
                    sessions += 1
            except OSError:
                pass
    calls = sum(i["uses"] for i in items if i["kind"] == "skill")
    return items, sessions, calls


# ───────────────────────── scan ─────────────────────────

def scan() -> dict:
    t0 = time.time()
    out_items, agents = [], []
    for key, fn in (("claude", scan_claude), ("codex", scan_codex), ("hermes", scan_hermes)):
        try:
            its, sessions, calls = fn()
            err = None
        except Exception as e:  # keep the console alive if one tool's layout changes
            its, sessions, calls, err = [], 0, 0, f"{type(e).__name__}: {e}"
        out_items.extend(its)
        agents.append({"id": key, "name": AGENTS[key]["name"], "installed": AGENTS[key]["home"].exists(),
                       "sessions": sessions, "calls": calls, "error": err})
    # shared across tools: same kind + name installed in more than one tool
    by_name = {}
    for i in out_items:
        by_name.setdefault((i["kind"], i["name"].lower()), set()).add(i["agent"])
    for i in out_items:
        i["alsoIn"] = sorted(by_name.get((i["kind"], i["name"].lower()), set()) - {i["agent"]})
        i["unused"] = i["enabled"] and i["uses"] == 0
        # One plain-words state per entry:
        #   off        - not loaded; costs nothing
        #   on-used    - loaded every session and called at least once in the window
        #   on-unused  - loaded every session but never called in the window (paying for nothing)
        i["state"] = "off" if not i["enabled"] else ("on-used" if i["uses"] else "on-unused")
    return {"generatedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"), "windowDays": WINDOW_DAYS,
            "scanSeconds": round(time.time() - t0, 2), "agents": agents, "items": out_items}


def link_parts(plugin: dict, children: list[dict]):
    """Tie a plugin's skills/agents/commands/MCP servers to the plugin that loads them."""
    plugin["partIds"] = [c["id"] for c in children]
    for c in children:
        c["parentId"] = plugin["id"]
        c["parentName"] = plugin["name"]


# ───────────────────────── actions ─────────────────────────

def edit_codex_section(header_re: str, fn):
    p = CODEX / "config.toml"
    text = p.read_text(encoding="utf-8")
    lines = text.splitlines()
    for h, s, e in toml_sections(text):
        if re.match(header_re, h):
            backup(p)
            write_keeping_newlines(p, fn(lines, s, e))
            return True
    return False


def set_enabled_in_section(value: bool):
    def fn(lines, s, e):
        for i in range(s + 1, e):
            if re.match(r"^\s*enabled\s*=", lines[i]):
                lines[i] = f"enabled = {'true' if value else 'false'}"
                return lines
        return lines[: s + 1] + [f"enabled = {'true' if value else 'false'}"] + lines[s + 1:]
    return fn


def drop_section(lines, s, e):
    # also drop nested sub-tables like [mcp_servers.x.env]
    head = lines[s].strip()[1:-1]
    end = e
    for h, s2, e2 in toml_sections("\n".join(lines)):
        if s2 >= e and h[1:-1].startswith(head + "."):
            end = e2
        elif s2 >= e:
            break
    return lines[:s] + lines[end:]


def hermes_list_edit(section: str, key: str, name: str, add: bool):
    """Add/remove `name` in a two-level YAML list like skills.disabled, by text edit (keeps file layout)."""
    p = HERMES / "config.yaml"
    text = p.read_text(encoding="utf-8")
    lines = text.splitlines()
    try:
        si = next(i for i, l in enumerate(lines) if l.rstrip() == f"{section}:")
    except StopIteration:
        lines += [f"{section}:", f"  {key}: []"]
        si = len(lines) - 2
    se = next((i for i in range(si + 1, len(lines)) if lines[i] and not lines[i].startswith(" ")), len(lines))
    ki = next((i for i in range(si + 1, se) if re.match(rf"^  {key}:", lines[i])), None)
    if ki is None:
        lines.insert(si + 1, f"  {key}: []")
        ki, se = si + 1, se + 1
    current = []
    m = re.match(rf"^  {key}:\s*\[(.*)\]\s*$", lines[ki])
    ke = ki + 1
    if m:
        current = [x.strip().strip("'\"") for x in m.group(1).split(",") if x.strip()]
    else:
        while ke < se and re.match(r"^    - ", lines[ke]):
            current.append(lines[ke].strip()[2:].strip().strip("'\""))
            ke += 1
    if add and name not in current:
        current.append(name)
    if not add:
        current = [c for c in current if c != name]
    block = [f"  {key}: []"] if not current else [f"  {key}:"] + [f"    - {c}" for c in current]
    backup(p)
    write_keeping_newlines(p, lines[:ki] + block + lines[ke:])


def find_item(item_id: str) -> dict | None:
    for i in scan()["items"]:
        if i["id"] == item_id:
            return i
    return None


def act(item_id: str, op: str) -> tuple[bool, str]:
    it = find_item(item_id)
    if not it:
        return False, "Item not found — rescan and try again."
    agent, kind, name = it["agent"], it["kind"], it["name"]

    if op == "open":
        target = it.get("folder")
        if target and Path(target).exists():
            open_folder(Path(target))
            return True, f"Opened {tilde(target)}"
        return False, "Folder not found"

    if op not in ("enable", "disable", "delete"):
        return False, "Unknown action"
    if op in ("enable", "disable") and not it["canToggle"]:
        return False, it.get("note") or "This item can't be switched here."
    if op == "delete" and not it["canDelete"]:
        return False, it.get("note") or "This item can't be deleted here."
    turn_on = op == "enable"

    # ── Claude Code ──
    if agent == "claude" and kind == "plugin":
        if op == "delete":
            return run_cli(["claude", "plugin", "uninstall", it["pluginKey"]])
        return run_cli(["claude", "plugin", op, it["pluginKey"]])
    if agent == "claude" and kind in ("skill", "agent"):
        on_dir = CLAUDE / ("skills" if kind == "skill" else "agents")
        off_dir = CLAUDE / ("skills-disabled" if kind == "skill" else "agents-disabled")
        leaf = it.get("dirName") or it.get("fileName")
        src = (off_dir if turn_on else on_dir) / leaf
        if op == "delete":
            src = Path(it["folder"]) if kind == "skill" else Path(it["folder"]) / leaf
            return True, "Moved to trash: " + tilde(move_to_trash(src, f"claude-{kind}-{name}"))
        dst = (on_dir if turn_on else off_dir) / leaf
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dst))
        return True, f"{'Enabled' if turn_on else 'Disabled'} {name}"
    if agent == "claude" and kind == "mcp":
        stash = load_stash()
        cs = stash.setdefault("claude-mcp", {})
        scope = it["scope"]
        if it["enabled"]:
            cfg = read_json(CLAUDE_JSON, {})
            holder = cfg.get("mcpServers", {}) if scope == "user" else cfg.get("projects", {}).get(scope, {}).get("mcpServers", {})
            spec = holder.get(name)
            if spec is None:
                return False, "Server not found in ~/.claude.json"
            backup(CLAUDE_JSON)
            ok, msg = run_cli(["claude", "mcp", "remove", name, "-s", "user" if scope == "user" else "local"],
                              cwd=None if scope == "user" else scope)
            if not ok:
                return False, msg
            if op == "disable":
                cs.setdefault(scope, {})[name] = spec
                save_stash(stash)
                return True, f"Disabled {name} (settings kept, switch back on any time)"
            stash.setdefault("deleted", {})[f"claude:{scope}:{name}"] = spec
            save_stash(stash)
            return True, f"Removed {name} (a copy is kept in ~/.agent-console/stash.json)"
        spec = cs.get(scope, {}).get(name)
        if op == "delete":
            stash.setdefault("deleted", {})[f"claude:{scope}:{name}"] = spec
            cs.get(scope, {}).pop(name, None)
            save_stash(stash)
            return True, f"Removed {name}"
        ok, msg = run_cli(["claude", "mcp", "add-json", name, json.dumps(spec), "-s", "user" if scope == "user" else "local"],
                          cwd=None if scope == "user" else scope)
        if ok:
            cs.get(scope, {}).pop(name, None)
            save_stash(stash)
        return ok, msg or f"Enabled {name}"

    # ── Codex ──
    if agent == "codex" and kind == "plugin":
        hdr = r'^\[plugins\."' + re.escape(it["pluginKey"]) + r'"\]$'
        if op == "delete":
            edit_codex_section(hdr, drop_section)
            folder = Path(it["folder"])
            if folder.exists() and folder != CODEX:
                move_to_trash(folder, f"codex-plugin-{name}")
            return True, f"Removed {name} from Codex (files moved to trash)"
        ok = edit_codex_section(hdr, set_enabled_in_section(turn_on))
        return ok, f"{'Enabled' if turn_on else 'Disabled'} {name}" if ok else "Plugin entry not found in config.toml"
    if agent == "codex" and kind == "mcp":
        hdr = r'^\[mcp_servers\.("?)' + re.escape(name) + r'\1\]$'
        if op == "delete":
            stash = load_stash()
            text = (CODEX / "config.toml").read_text(encoding="utf-8")
            stash.setdefault("deleted", {})[f"codex:{name}"] = "\n".join(
                l for h, s, e in toml_sections(text) if re.match(hdr, h) or h.startswith(f"[mcp_servers.{name}.")
                for l in text.splitlines()[s:e])
            save_stash(stash)
            ok = edit_codex_section(hdr, drop_section)
            return ok, f"Removed {name} (a copy is kept in ~/.agent-console/stash.json)"
        ok = edit_codex_section(hdr, set_enabled_in_section(turn_on))
        return ok, f"{'Enabled' if turn_on else 'Disabled'} {name}" if ok else "Server not found in config.toml"
    if agent == "codex" and kind in ("skill", "agent"):
        on_dir = CODEX / ("skills" if kind == "skill" else "agents")
        off_dir = CODEX / ("skills-disabled" if kind == "skill" else "agents-disabled")
        leaf = it.get("dirName") or it.get("fileName")
        if op == "delete":
            src = Path(it["folder"]) if kind == "skill" else Path(it["folder"]) / leaf
            return True, "Moved to trash: " + tilde(move_to_trash(src, f"codex-{kind}-{name}"))
        src = (off_dir if turn_on else on_dir) / leaf
        dst = (on_dir if turn_on else off_dir) / leaf
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dst))
        return True, f"{'Enabled' if turn_on else 'Disabled'} {name}"

    # ── Hermes ──
    if agent == "hermes" and kind == "skill":
        if op == "delete":
            hermes_list_edit("skills", "disabled", name, add=False)
            return True, "Moved to trash: " + tilde(move_to_trash(Path(it["folder"]), f"hermes-skill-{name}"))
        hermes_list_edit("skills", "disabled", name, add=not turn_on)
        return True, f"{'Enabled' if turn_on else 'Disabled'} {name} (Hermes picks this up on its next turn)"
    if agent == "hermes" and kind == "plugin":
        if op == "delete":
            hermes_list_edit("plugins", "enabled", name, add=False)
            hermes_list_edit("plugins", "disabled", name, add=False)
            return True, "Moved to trash: " + tilde(move_to_trash(Path(it["folder"]), f"hermes-plugin-{name}"))
        hermes_list_edit("plugins", "enabled", name, add=turn_on)
        hermes_list_edit("plugins", "disabled", name, add=not turn_on)
        return True, f"{'Enabled' if turn_on else 'Disabled'} {name} (restart Hermes to apply)"
    return False, "Not supported for this item yet"


def list_trash():
    out = []
    if TRASH.exists():
        for d in sorted(TRASH.iterdir(), reverse=True):
            meta = read_json(d / "_origin.json", {}) or {}
            if meta:
                out.append({"id": d.name, "label": meta.get("label"), "from": tilde(meta.get("from", "")), "at": meta.get("at")})
    return out


def restore(trash_id: str) -> tuple[bool, str]:
    d = TRASH / trash_id
    meta = read_json(d / "_origin.json", {}) or {}
    if not meta or ".." in trash_id:
        return False, "Not found"
    dest = Path(meta["from"])
    if dest.exists():
        return False, f"Something already exists at {tilde(dest)}"
    src = next((p for p in d.iterdir() if p.name != "_origin.json"), None)
    if not src:
        return False, "Trash entry is empty"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(src), str(dest))
    shutil.rmtree(d, ignore_errors=True)
    return True, f"Restored to {tilde(dest)}"


# ───────────────────────── server ─────────────────────────

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _local_only(self) -> bool:
        # refuse requests coming from web pages on other sites
        origin = self.headers.get("Origin")
        host = (self.headers.get("Host") or "").split(":")[0]
        if host not in ("127.0.0.1", "localhost"):
            return False
        return origin in (None, f"http://127.0.0.1:{PORT}", f"http://localhost:{PORT}")

    def do_GET(self):
        if not self._local_only():
            return self._send(403, {"ok": False, "message": "Local use only"})
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            return self._send(200, (HERE / "index.html").read_bytes(), "text/html; charset=utf-8")
        if path == "/api/scan":
            return self._send(200, scan())
        if path == "/api/trash":
            return self._send(200, list_trash())
        return self._send(404, {"ok": False})

    def do_POST(self):
        if not self._local_only():
            return self._send(403, {"ok": False, "message": "Local use only"})
        n = int(self.headers.get("Content-Length") or 0)
        try:
            body = json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            return self._send(400, {"ok": False, "message": "Bad request"})
        try:
            if self.path == "/api/action":
                ok, msg = act(str(body.get("id")), str(body.get("op")))
            elif self.path == "/api/restore":
                ok, msg = restore(str(body.get("id")))
            elif self.path == "/api/open-path":
                key = body.get("which")
                target = {"backups": BACKUPS, "trash": TRASH}.get(key)
                if target:
                    target.mkdir(parents=True, exist_ok=True)
                    open_folder(target)
                ok, msg = bool(target), "Opened"
            else:
                return self._send(404, {"ok": False})
        except Exception as e:
            ok, msg = False, f"{type(e).__name__}: {e}"
        return self._send(200 if ok else 400, {"ok": ok, "message": msg})


def summary() -> str:
    """Short plain-text report: totals per tool, then the biggest entries that were never called."""
    s = scan()
    # plugin rows already total their parts, so count each part once
    loaded = [i for i in s["items"] if i["enabled"] and i["kind"] != "plugin"]
    out = [f"Agent Loadout: last {s['windowDays']} days (token figures are estimates; MCP tool lists not measured)"]
    for a in s["agents"]:
        if not a["installed"]:
            out.append(f"{a['name']}: not found on this machine")
            continue
        if a["error"]:
            out.append(f"{a['name']}: scan failed ({a['error']})")
            continue
        mine = [i for i in loaded if i["agent"] == a["id"]]
        idle = [i for i in mine if not i["uses"]]
        out.append(f"{a['name']}: {len(mine)} loaded, ~{sum(i['tokens'] for i in mine):,} tokens per session, "
                   f"{len(idle)} never called (~{sum(i['tokens'] for i in idle):,} tokens), {a['sessions']} sessions")
    idle = sorted((i for i in s["items"] if i["unused"] and i["canToggle"]), key=lambda i: -i["tokens"])
    out.append("" if idle else "\nNothing switchable is loaded and unused.")
    if idle:
        out.append("Loaded but never called, with their own switch (biggest first):")
    for i in idle[:15]:
        cost = f"~{i['tokens']:,} tokens" if i["tokensKnown"] else "cost not measured"
        out.append(f"- {AGENTS[i['agent']]['name']} {i['kind']} {i['name']}: {cost}")
    if len(idle) > 15:
        out.append(f"...and {len(idle) - 15} more")
    return "\n".join(out)


def already_running(url: str) -> bool:
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(url, timeout=2) as r:
            return b"Agent Loadout" in r.read(4096)
    except OSError:
        return False


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--snapshot", help="write a scan to this JSON file and exit")
    ap.add_argument("--summary", action="store_true", help="print a short read-only report and exit")
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args()
    if args.snapshot:
        Path(args.snapshot).write_text(json.dumps(scan(), indent=1), encoding="utf-8")
        print(f"Wrote {args.snapshot}")
        return
    if args.summary:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        print(summary())
        return
    url = f"http://127.0.0.1:{PORT}"
    if already_running(url):
        print(f"Agent Loadout Console is already running at {url}")
        if not args.no_browser:
            webbrowser.open(url)
        return
    try:
        srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    except OSError as e:
        sys.exit(f"Port {PORT} is in use by another program ({e}). Close it and try again.")
    print(f"Agent Loadout Console running at {url}  (Ctrl+C to stop)", flush=True)
    if not args.no_browser:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
