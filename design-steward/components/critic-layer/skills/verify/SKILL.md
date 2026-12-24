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
page being served is the changed version, not a stale build.

## 2. Hand over to a fresh reviewer

If this session can run subagents, use the plugin's `design-steward:verifier` agent. Give
it only: the page address, the issue list with acceptance criteria and viewports, the
capture and brief paths, the plugin root, and any `before` measurements or screenshots.
Do not tell it what was changed or that you believe it works. It reports; you write the
files. If you cannot use an agent, or it cannot reach the browser, do the checks below
yourself and label the report "self-checked".

## 3. Check each issue, at each requested viewport

1. Resize, reload, and confirm `innerWidth` matches the requested width.
2. Load `measure.js`: run the `measure` value printed by
   `<plugin>/scripts/overlay_server.py`. If the page blocks it, pass the contents of
   `<plugin>/scripts/measure.js` instead.
3. Measure, naming the elements the issues refer to:

   ```js
   JSON.stringify(window.__DS_MEASURE__({ targets: ['#start', '.hero h1'] }))
   ```

   It returns box size, computed styles and contrast for each target. For the whole page
   it lists sideways overflow, low text contrast, tap targets under 24px, clipped text,
   broken or undescribed images, and controls with no label.
4. Take a screenshot and look at it. Measurements cannot judge hierarchy, balance or
   whether the change matches the note's intent, and a screenshot cannot prove a value.
   Use both.
5. Exercise the behavior the issue touches: hover, focus by keyboard, click, open, submit
   with test data. Do not submit anything real.

Never replay the overlay's preview edits; they are not the implementation.

## 4. Judge

- **verified**: the criterion was observed to pass at every requested viewport.
- **not fixed**: checked and it fails. State expected and actual.
- **implemented, unverified**: the source changed but the check could not be done. Say why.
- **unresolved** or **dismissed**: as recorded in the brief.

Report page-wide findings separately. Compare them with a `before` measurement when one
exists: call a finding a regression only if it is new. Otherwise list it as "also
noticed", which does not fail an issue. `contrastNotMeasurable` counts text over images,
gradients or transparency; look at those rather than assuming they pass. Contrast limits
are WCAG AA (4.5:1, or 3:1 for large text), and 24px is the WCAG 2.2 AA target minimum.
These checks are a subset, never an accessibility certification.

Record evidence paths for each issue. Update the run ledger only with actual evidence;
never infer completion from a changed file.
