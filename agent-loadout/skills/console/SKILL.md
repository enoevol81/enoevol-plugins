---
name: console
description: >-
  Open the Agent Loadout control panel, or give a short report from it: what Claude
  Code, Codex and Hermes load into every session, the token cost of each entry, and
  what was actually called in the last 30 days. Use when the user asks to open the
  loadout console, see which skills, plugins or MCP servers they never use, compare
  what is installed across Claude Code, Codex and Hermes, or restore something they
  switched off or deleted there.
argument-hint: "[open | report]"
---

# Agent Loadout console

This reads the user's own setup, so it needs a session running on their computer. In a
cloud or remote session it would scan the wrong machine: say so and stop.

The script is `${CLAUDE_PLUGIN_ROOT}/scripts/console.py`. It needs Python 3.9 or later
and no packages. Use `python3`; if that is missing, try `python`, then `py -3`.

## Open the panel (default)

Run this in the background, because it keeps serving until it is stopped:

```
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/console.py"
```

It opens http://127.0.0.1:4317 in the browser. If the panel is already running, the
script opens the existing one and exits. Tell the user the address, that changes take
effect in each tool's next new session, and that the panel closes when this session
ends or they ask you to stop it.

## Report in chat

For a question such as "what am I not using?", run this instead. It changes nothing:

```
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/console.py" --summary
```

Lead with the total loaded per tool and how much of it was never called, then the
biggest entries worth switching off. Keep these limits in view:

- Token figures are estimates (about 4 characters per token). MCP tool lists are not
  measured, so an MCP server showing no cost is not free.
- Codex usage only counts skills whose `SKILL.md` was opened in a tool call. Treat
  "never called" there as a strong hint, not proof.
- An entry can be rarely used and still worth keeping. Suggest; let the user decide.

## Making changes

The user makes changes in the panel, where each one is backed up and can be undone.
Do not call the panel's `/api/` addresses or edit the config files yourself. If the
user asks you to switch off a Claude Code plugin from chat, name the plugin and use
`claude plugin disable <plugin>@<marketplace>`.
