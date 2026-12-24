# enoevol-plugins

A persistent Claude plugin marketplace for Matthew Cohen / Enoevol. Each plugin packages a focused workflow so you can install exactly what you need.

## Plugins

| Plugin                  | What it does                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| ----------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **loadout**             | Audit and optimize your active Claude Code loadout — inventory of installed vs enabled plugins, MCP servers, skills, agents, commands, and hooks, with context-cost estimates and tuning recommendations for any goal.                                                                                                                                                                                                                                                                                                   |
| **agent-loadout**       | A local control panel for everything Claude Code, Codex and Hermes load into each session: skills, plugins, MCP servers, agents and commands. See what each one costs in tokens and whether you used it in the last 30 days, then switch it off, delete it to a recoverable trash, or restore it. |
| **icon-forge**          | Point it at any project and it researches the platform, runs a parallel multi-agent pipeline to design a cohesive icon set, then installs the icons into your live environment (Blender, web, VS Code, Electron) via a bundled MCP server.                                                                                                                                                                                                                                                                               |
| **swiss-design**        | Apply Swiss / International Typographic Style design discipline to any visual work — grid construction with real numbers, typographic hierarchy, asymmetrical balance, layout critique, and ruthless reduction. Two modes (make layout specs/CSS, or review a layout against a nine-point approval gate) plus an annotated canon of Swiss reference works.                                                                                                                                                               |
| **design-signal-scout** | A design, technology, and cultural intelligence system for creative studios and independent designers — monitors footwear, industrial/product design, 3D/Blender, architecture, and AI-creative-tool signals, scores and clusters them, mines community pain points, and converts findings into content and product opportunities.                                                                                                                                                                                       |
| **design-steward**      | Design Steward takes a website or app from design feedback to a verified fix. Mark up a live page with notes, drawings and preview edits, then turn that feedback into a clear list of issues with testable acceptance criteria. Check which design rules your project has actually settled on and where its docs and code disagree, update the docs once you decide, and make the changes with a progress log you can pause and resume. Finally, confirm each fix at the screen sizes you care about. A cleanup skill also finds leftover plans, scratch notes and stale files, and archives anything you approve for removal so nothing is lost. Each of the seven skills works on its own. |

## Using the marketplace

Add the marketplace, then install any plugin from it:

```
/plugin marketplace add enoevol81/enoevol-plugins
/plugin install <plugin>@enoevol-plugins
```

Swap in any plugin name from the table above.

### Plugins that moved

Canon Check, Critic Layer and Cut Weight are part of Design Steward: use its `audit` and
`align`, `review`, and `cleanup` skills. Hands Free was retired; Design Steward's
`execute` skill keeps its resumable progress log. Existing installs from this
marketplace move over, or are told about the removal, when they next update.

## Structure

```
enoevol-plugins/
├── .claude-plugin/
│   └── marketplace.json        # lists all plugins
├── _dev/                         # repo tooling (package, tests); not a plugin
├── loadout/
│   ├── .claude-plugin/plugin.json
│   ├── scripts/collect-inventory.py
│   ├── references/inventory-sources.md
│   └── skills/{audit,optimize}/SKILL.md
├── agent-loadout/
│   ├── .claude-plugin/plugin.json
│   ├── scripts/{console.py, index.html}   # local control panel (Python stdlib)
│   └── skills/console/SKILL.md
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
└── design-steward/
    ├── .claude-plugin/plugin.json
    ├── skills/{audit,review,brief,align,execute,verify,cleanup}/
    ├── agents/verifier.md            # independent check of finished changes
    ├── components/                   # detailed instructions the skills read
    ├── scripts/                      # ledger, source checks, review overlay, page measurements
    └── evals/                        # behavior tests for `claude plugin eval`
```

Each plugin is self-contained. To add a new skill, create a new top-level plugin directory with its own `.claude-plugin/plugin.json` and `skills/<name>/SKILL.md`, then add an entry to `.claude-plugin/marketplace.json`.
