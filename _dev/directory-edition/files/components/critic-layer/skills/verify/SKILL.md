---
name: verify
description: Verify implemented interface changes against the original issue IDs and acceptance criteria, with measurements, before/after evidence and an independent check.
---

# Verify the result

Read `../../references/handoff.md`. Pick a browser as described in
`../critic-layer/references/capture.md` section 1.

## 1. Set up

Read the original capture and the approved brief. List every issue ID with its
acceptance criterion and viewport. If a criterion is vague ("feels tighter"), write down
the observable check you will use and label it as your interpretation. Confirm that the
page shows the changed version, not a stale build.

## 2. Hand over to a fresh reviewer

If this session can run subagents, use the plugin's `design-steward:verifier` agent. Give
it only the page address, the issue list with acceptance criteria and viewports, the
capture and brief paths, the plugin root, and any `before` record. Do not tell it what was
changed or that you believe it works. It reports; you write the files. If you cannot use
an agent, or it cannot open the page, do the checks yourself and label the report
"self-checked".

## 3. Check each issue, at each requested viewport

1. Resize, reload, and confirm the page's real width.
2. For the element the issue refers to, read its size and the styles the criterion
   depends on, as the browser computes them. Record the numbers.
3. Look across the page for problems the change may have caused:
   - the page scrolls sideways, or something sticks out past its edge
   - text contrast below 4.5:1, or 3:1 for large text (24px, or bold from about 18.7px)
   - buttons and controls smaller than 24 by 24 pixels
   - text that is cut off
   - images that did not load or have no description
   - controls with no readable label
4. Take a screenshot and look at it. Numbers cannot judge hierarchy, balance or whether
   the change matches the note's intent, and a screenshot cannot prove a value. Use both.
5. Check the behavior the issue touches, such as hover, keyboard focus or opening a menu.

Preview edits recorded in a capture are not the implementation.

## 4. Judge

- **verified**: the criterion was observed to pass at every requested viewport.
- **not fixed**: checked and it fails. State expected and actual.
- **implemented, unverified**: the source changed but the check could not be done. Say why.
- **unresolved** or **dismissed**: as recorded in the brief.

Report page-wide findings separately. Call one a regression only if a `before` record
shows it is new; otherwise list it as "also noticed", which does not fail an issue. Text
over images, gradients or transparency needs a judgment by eye; say so. The contrast and
control-size limits are from WCAG 2.2 AA. These checks are a subset, never an
accessibility certification.

Record evidence for each issue. Update the run ledger only with actual evidence; never
infer completion from a changed file.
