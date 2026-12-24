# Design Steward

Design Steward takes a website or app from design feedback to a verified fix. Walk through a live page with Claude and turn your notes into a clear list of issues with testable acceptance criteria. Check which design rules your project has actually settled on and where its docs and code disagree, update the docs once you decide, and make the changes with a progress log you can pause and resume. Finally, confirm each fix at the screen sizes you care about. A cleanup skill also finds leftover plans, scratch notes and stale files, and archives anything you approve for removal so nothing is lost. Each of the seven skills works on its own.

A plugin by Matthew Cohen.

## Seven independent skills

| Command | Result |
| --- | --- |
| `/design-steward:audit` | Which design rules are settled, where each came from, and where docs and code disagree |
| `/design-steward:review` | Your feedback on a live page, recorded against the right elements and saved as you go |
| `/design-steward:brief` | A numbered issue list with likely source files and testable acceptance criteria |
| `/design-steward:align` | Your design docs updated to match the decisions you make |
| `/design-steward:execute` | The approved changes made step by step, with a progress log you can pause and resume |
| `/design-steward:verify` | Each issue checked at the screen sizes you choose, with measurements and screenshots, by a separate reviewer agent when available |
| `/design-steward:cleanup` | Leftover plans, notes and stale files found and reviewed with you; approved removals archived with restore steps |

Example: "Review this local page with me, resolve its button-radius conflict, implement
the direction I choose, and verify at 390px and 1280px." Each stage is usable on its own;
asking for a review does not authorize changes or publication.

## Where it works

It is made for Claude Code with a local project folder. Review and verify also need a
browser that Claude can use, such as the one built into the Claude desktop app or Claude
in Chrome. Turning existing notes into a brief needs no browser.

This plugin contains instructions only: no scripts, hooks or servers. Claude does the work
with the tools your session already has, and asks for permission as usual.

## What stays distinct

A suggestion is not a standard. A source change is not a verified interface. Evidence
records these distinctions throughout. Existing authorization carries forward; only new
decisions require clarification. The one agent, `verifier`, checks finished work and has
no file-editing tools.

## What it touches

- **Project files:** run records go in `.design-steward/<run-id>/` inside your project.
  Align and execute edit only the documents and source files you authorize.
- **Browser:** review and verify open the page you name, resize it, read its layout and
  take screenshots.
- **Cleanup archives:** approved removals are copied, with a manifest and restore steps,
  to a `<project>-graveyard/` folder next to your project before anything is removed. Only
  groups you approve are removed, and tracked files are left uncommitted for you to review.
  Archives are never deleted automatically.
