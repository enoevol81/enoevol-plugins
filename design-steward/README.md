# Design Steward

Design Steward takes a website or app from design feedback to a verified fix. Mark up a live page with notes, drawings and preview edits, then turn that feedback into a clear list of issues with testable acceptance criteria. Check which design rules your project has actually settled on and where its docs and code disagree, update the docs once you decide, and make the changes with a progress log you can pause and resume. Finally, confirm each fix at the screen sizes you care about. A cleanup skill also finds leftover plans, scratch notes and stale files, and archives anything you approve for removal so nothing is lost. Each of the seven skills works on its own.

A Claude Code plugin by Matthew Cohen.

## Install

```text
/plugin marketplace add enoevol81/enoevol-plugins
/plugin install design-steward@enoevol-plugins
```

For an unpublished local checkout: `claude --plugin-dir ./design-steward`.

## Requirements and where it works

- **Claude Code** is the supported host. The skills work on a local project folder.
- **Python 3** runs the bundled helper scripts (progress ledger, source freshness,
  source mapping, cleanup inventory).
- **Live review and verify** need a browser tool: the Claude desktop app's built-in
  browser, Claude in Chrome, or Playwright with a visible window. For review you can
  also paste the overlay script into DevTools yourself. Turning an existing capture into a brief
  needs no browser.
- **claude.ai chat and Cowork** can load the skills, but they are not tested there.
  Without access to your project folder, Python and a browser, most stages won't work.

Design Steward includes everything from the earlier Canon Check, Critic Layer and Cut
Weight plugins. If you still have those installed, remove them so their skills don't
compete for the same requests.

## Seven independent skills

| Command | Result |
| --- | --- |
| `/design-steward:audit` | Which design rules are settled, where each came from, and where docs and code disagree |
| `/design-steward:review` | Notes, drawings and preview edits on a live page, saved so nothing is lost |
| `/design-steward:brief` | A numbered issue list with likely source files and testable acceptance criteria |
| `/design-steward:align` | Your design docs updated to match the decisions you make |
| `/design-steward:execute` | The approved changes made step by step, with a progress log you can pause and resume |
| `/design-steward:verify` | Each issue checked at the screen sizes you choose, with measurements and screenshots, by a separate reviewer agent when available |
| `/design-steward:cleanup` | Leftover plans, notes and stale files found and reviewed with you; approved removals archived with restore steps |

Example: "Review this local page, resolve its button-radius conflict, implement
the direction I choose, and verify at 390px and 1280px." Each stage is usable on
its own; asking for review does not authorize implementation or publication.

## What stays distinct

A suggestion is not a standard. A preview is not a source change. A source change
is not a verified interface. Evidence records these distinctions throughout the
workflow. Existing authorization carries forward; only new decisions require
clarification. The plugin does not elevate permissions. Its one agent, `verifier`,
checks finished work and has no file-editing tools.

Runs live under `.design-steward/<run-id>/`. Tab recovery uses sessionStorage,
which the reviewed origin can read; export to local capture.json for durable
recovery. Imported captures never replay HTML changes. Disable tab recovery for
sensitive reviews with `window.__CRITIC__.forgetRecovery()`.

## What it runs and touches

Everything stays on your machine. The plugin has no hooks, no MCP servers, and makes
no requests to other computers.

- **Local scripts:** Python helpers bundled in the plugin read your project files and
  write JSON records. The cleanup inventory also runs read-only `git` commands
  (`ls-files`, `rev-parse`, `log`, `check-ignore`) in your project.
- **Local page loader:** during review and verify, a small server on `127.0.0.1` hands
  the browser two read-only scripts: the overlay and the page measurements. It serves
  nothing else and stops after two hours. `critic-overlay.min.js` is a compact build of
  the readable `critic-overlay.js` beside it.
- **Project files:** run records go in `.design-steward/<run-id>/` inside your project.
  Align and execute edit only the documents and source files you authorize.
- **Browser review:** the review overlay is injected into the page you are reviewing.
  It stores notes, drawings and preview edits in that tab's sessionStorage, can copy
  an export to your clipboard, and sends nothing anywhere.
- **Cleanup archives:** approved removals are copied, with a manifest and restore
  steps, to a `<project>-graveyard/` folder next to your project before anything is
  removed. Only groups you approve are removed, using `git rm` for tracked files and
  left uncommitted for you to review. Archives are never deleted automatically.

## What's new in 0.3.0

- **Audit** reads `oklch()`, `color-mix()`, CSS custom properties, Tailwind classes, and
  Vue, Svelte, Astro, HTML and template files, and names source files it can't read.
- **Review** loads its overlay by address instead of passing it through the
  conversation, and works in more browsers.
- **Verify** measures contrast, overflow, tap targets, clipped text, images and labels,
  and hands the check to a separate reviewer.
- Audit and cleanup now point at the correct bundled helper scripts.

## Tests

Behavior tests for `claude plugin eval` live in `evals/` (see `evals/README.md`).
