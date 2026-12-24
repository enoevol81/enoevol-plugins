# Agent Loadout

A local control panel for everything Claude Code, Codex and Hermes load into each session: skills, plugins, MCP servers, agents and commands. See what each one costs in tokens and whether you used it in the last 30 days, then switch it off, delete it to a recoverable trash, or restore it.

A Claude Code plugin by Matthew Cohen.

## Install

```text
/plugin marketplace add enoevol81/enoevol-plugins
/plugin install agent-loadout@enoevol-plugins
```

Requires Python 3.9 or later. No packages to install.

## Use

Run `/agent-loadout:console`, or ask "what do I have loaded that I never use?" for a
short report in chat. The panel opens at http://127.0.0.1:4317.

Every entry has one state:

- **Loaded, called:** loaded every new session and used in the last 30 days.
- **Loaded, never called:** loaded every new session, not used in that time.
- **Off:** not loaded, costs nothing.

## What each switch does

| Tool | Entry | Off / on | Delete |
| --- | --- | --- | --- |
| Claude Code | plugin | `claude plugin disable` / `enable` | `claude plugin uninstall` |
| Claude Code | standalone skill or agent | moved to `~/.claude/skills-disabled` or `agents-disabled` | moved to the panel's trash |
| Claude Code | MCP server | `claude mcp remove`, settings kept so it can be added back | removed, copy kept |
| Codex | plugin or MCP server | `enabled` in `~/.codex/config.toml` | section removed |
| Codex | skill or agent | moved to `skills-disabled` or `agents-disabled` | moved to the panel's trash |
| Hermes | skill or plugin | lists in Hermes `config.yaml` | moved to the panel's trash |

Skills inside a plugin switch with their plugin. Changes take effect in each tool's
next new session.

## What it reads, writes and sends

- **Reads:** the config, skill and plugin folders of the three tools, and their session
  logs from the last 30 days, to count calls.
- **Writes:** only when you use a switch, delete or restore. Config files it edits
  itself are backed up first to `~/.agent-console/backups`. Trash and saved MCP
  settings also live in `~/.agent-console`. Saved MCP settings can include keys, as
  they do in the original config.
- **Sends:** nothing from the scan. The page loads its two fonts from Google Fonts and
  falls back to system fonts offline.
- **Access:** the server listens only on `127.0.0.1` and refuses requests from other
  websites.

## Limits

- Token counts are estimates at about 4 characters per token. MCP tool lists and
  Claude's built-in skills are not measured.
- A Codex skill counts as used only when a tool call opens its `SKILL.md`.
- Plugin on/off state is read from your user settings, not from project settings.
