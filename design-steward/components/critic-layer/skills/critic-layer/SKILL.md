---
name: critic-layer
description: Walk a live page with the user, record each piece of design feedback against the right element, and turn the result into a change brief and an implementation prompt.
---

# Critic Layer

Read `../../references/handoff.md` for issue IDs, recovery, source mapping and
verification. Follow it throughout.

The point is to close the gap between "this section feels wrong" and a precise
direction a coding agent can act on: which element, what should change, at which screen
sizes, and how anyone will know it is done. The user's notes are the source of truth.
Your job is to record them faithfully, then sharpen them.

## Two entry points

1. **Live review** (default): all phases below.
2. **Existing capture**: the user has a capture.json or exported notes. Go to Phase 4.

## Phase 1: Ground yourself

Look for design intent in the project (`DESIGN.md`, brand notes, `PRODUCT.md`) and read
it. Confirm the page, and which screen sizes matter. Cover only those.

## Phase 2: Open the page

Follow `references/capture.md`: open the page in an available browser, set the first
screen size, take a screenshot, and tell the user you are ready for notes.

## Phase 3: Collect

The user talks through what they see. For each point, find the element they mean, record
the note in their words, and save it. When you are not sure which element they mean, ask
or show a close screenshot; do not guess. Confirm each batch with a short numbered list.
Repeat for each screen size.

If they give an exact value ("make that 40px"), record the current value and the value
they asked for. That is the most precise kind of note.

## Phase 4: Add your own observations, if warranted

Stay quiet by default: add an issue only when you are confident and it follows from the
project's stated design intent. If the user asks for your critique, do the grounded audit
in `references/synthesis.md`. Your items are marked `authoredBy: ai`, are dismissible,
and never override the user's.

## Phase 5: Write the results

Produce the change brief and the implementation prompt together, following
`references/output.md`. They describe the same changes in the same priority order.

## Output rules

- Preserve the user's intent and wording. Quote or closely paraphrase.
- Be specific: sizes, spacing, contrast, screen sizes. If the exact value is unknown,
  give a defensible range and say so.
- Group and remove duplicates. Call out inconsistencies across pages.
- Separate preference from clear usability or accessibility problems.
- Attribute every issue (`user`, `ai` or `uncertain`) and cite its note ID.
- Surface unclear notes as open questions.

## When something is unavailable

- **No browser:** say so, then work from screenshots or notes the user provides. Never
  imply that you saw the live page.
- **Page needs the user's account:** the user opens it themselves in a browser that you
  can view, or gives you screenshots.
