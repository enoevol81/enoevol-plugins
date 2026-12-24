# enoevol-plugins

A persistent Claude plugin marketplace for Matthew Cohen / Enoevol. Each plugin packages a focused workflow so you can install exactly what you need.

## Plugins

| Plugin                  | What it does                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| ----------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **loadout**             | Audit and optimize your active Claude Code loadout — inventory of installed vs enabled plugins, MCP servers, skills, agents, commands, and hooks, with context-cost estimates and tuning recommendations for any goal.                                                                                                                                                                                                                                                                                                   |
| **agent-loadout**       | A local control panel for everything Claude Code, Codex and Hermes load into each session: skills, plugins, MCP servers, agents and commands. See what each one costs in tokens and whether you used it in the last 30 days, then switch it off, delete it to a recoverable trash, or restore it. |
| **hands-free**          | Plan multi-step work, carry it out step by step with a saved progress log, and pick up where you left off if it gets interrupted. A step is only marked done once there is evidence it worked. |
| **icon-forge**          | Point it at any project and it researches the platform, runs a parallel multi-agent pipeline to design a cohesive icon set, then installs the icons into your live environment (Blender, web, VS Code, Electron) via a bundled MCP server.                                                                                                                                                                                                                                                                               |
| **swiss-design**        | Apply Swiss / International Typographic Style design discipline to any visual work — grid construction with real numbers, typographic hierarchy, asymmetrical balance, layout critique, and ruthless reduction. Two modes (make layout specs/CSS, or review a layout against a nine-point approval gate) plus an annotated canon of Swiss reference works.                                                                                                                                                               |
| **design-signal-scout** | A design, technology, and cultural intelligence system for creative studios and independent designers — monitors footwear, industrial/product design, 3D/Blender, architecture, and AI-creative-tool signals, scores and clusters them, mines community pain points, and converts findings into content and product opportunities.                                                                                                                                                                                       |
| **cut-weight**          | Safely clean up a cluttered repo. Finds leftover plans, scratch notes, stale docs and generated output, asks a few grouped questions, then archives what you approve outside the project so anything can be restored. |
| **critic-layer**        | Review a live web page the way you would mark up a printout: pin notes on elements, draw over the page, or edit text and styles in place. Critic Layer turns the review into a clear change brief and a ready-to-paste prompt for a coding agent. |
| **canon-check**         | Two-part design-canon workflow. Audit: scans a repo's durable artifacts — design tokens, CLAUDE.md and style docs, hardcoded component defaults, session/git history, and prior design-review outputs — to surface design decisions that quietly became permanent canon, flag ones only ever said once, and catch where sources contradict each other. Update: an interactive follow-up that realigns the cornerstone documents (CLAUDE.md, design.md, AGENTS.md, style guides) to where the product is actually headed. |
| **design-steward**      | Design Steward takes a website or app from design feedback to a verified fix. Mark up a live page with notes, drawings and preview edits, then turn that feedback into a clear list of issues with testable acceptance criteria. Check which design rules your project has actually settled on and where its docs and code disagree, update the docs once you decide, and make the changes with a progress log you can pause and resume. Finally, confirm each fix at the screen sizes you care about. A cleanup skill also finds leftover plans, scratch notes and stale files, and archives anything you approve for removal so nothing is lost. Each of the seven skills works on its own. |
## Using the marketplace

Add the marketplace, then install any plugin from it:

```
/plugin marketplace add enoevol81/enoevol-plugins
/plugin install <plugin>@enoevol-plugins
```

Swap in any plugin name from the table above.

## Structure

```
enoevol-plugins/
├── .claude-plugin/
│   └── marketplace.json        # lists all plugins
├── _dev/                         # repo tooling (build, package, tests); not a plugin
├── loadout/
│   ├── .claude-plugin/plugin.json
│   ├── scripts/collect-inventory.py
│   ├── references/inventory-sources.md
│   └── skills/{audit,optimize}/SKILL.md
├── agent-loadout/
│   ├── .claude-plugin/plugin.json
│   ├── scripts/{console.py, index.html}   # local control panel (Python stdlib)
│   └── skills/console/SKILL.md
├── hands-free/
│   ├── .claude-plugin/plugin.json
│   ├── commands/hands-free.md
│   ├── scripts/run_state.py          # resumable execution ledger
│   └── skills/{hands-free,execute,resume}/
├── icon-forge/
│   ├── .claude-plugin/plugin.json
│   ├── .mcp.json
│   ├── mcp/                          # bundled MCP server (Node, stdio)
│   └── skills/icon-forge/{SKILL.md, agents/, references/, scripts/}
├── swiss-design/
│   ├── .claude-plugin/plugin.json
│   └── skills/swiss-design/{SKILL.md, references/, assets/references/}
├── design-signal-scout/
│   ├── .claude-plugin/plugin.json
│   ├── references/operating-model.md          # shared by all 10 skills below
│   └── skills/{source-manager,signal-scout,visual-trend-analyzer,
│       technology-radar,pain-point-miner,trend-clusterer,
│       inspiration-curator,content-opportunity-generator,
│       weekly-creative-brief,signal-feedback-loop}/SKILL.md
├── cut-weight/
│   ├── .claude-plugin/plugin.json
│   └── skills/cut-weight/{SKILL.md, references/, scripts/}
├── critic-layer/
│   ├── .claude-plugin/plugin.json
│   ├── scripts/source_candidates.py
│   └── skills/{critic-layer,brief,verify}/
├── design-steward/                  # curated seven-skill public package; generated components
│   ├── .claude-plugin/plugin.json
│   ├── skills/{audit,review,brief,align,execute,verify,cleanup}/
│   ├── components/                   # self-contained release copies
│   └── scripts/                      # ledger, freshness, source mapping
└── canon-check/
    ├── .claude-plugin/plugin.json
    └── skills/{canon-check/{SKILL.md, references/, scripts/},
        canon-update/{SKILL.md, references/}}
```

Each plugin is self-contained. To add a new skill, create a new top-level plugin directory with its own `.claude-plugin/plugin.json` and `skills/<name>/SKILL.md`, then add an entry to `.claude-plugin/marketplace.json`.
