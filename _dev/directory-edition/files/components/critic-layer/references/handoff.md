# Capture to verified change

Preserve each `issueId` (`sessionId:localId`) through the brief, plan, code change and
verification. For a capture without a sessionId, assign one once and save it; do not make
a new one on every read.

For each issue record: the original note, authoredBy, URL, viewport, anchorStatus,
intended scope, proposed change, acceptance criteria, decision status, source candidates,
implementation status, and verification evidence.
Lifecycle: captured -> proposed -> authorized -> implemented -> verified.
Unresolved and dismissed items remain explicit. A captured suggestion does not become an
approved standard or an authorized change just because it was recorded.

## Recovery

`capture.json` in the run directory is the record. Save it after every few notes and
before leaving the page. Do not merge unrelated sessions, and never replace one with
another. Reject a capture for a different page than the one being discussed.

## Map and brief

Search the project for each note's visible text, id and distinctive classes. Results are
candidates, not proof of ownership: open the component and its consumers before marking a
mapping verified. Record what you searched for, the files that matched, and `unmapped`
when nothing did. Ambiguous anchors remain open.

Keep exact requested values as evidence, but interpret them against design tokens, layout,
themes and breakpoints before changing source. The acceptance criterion describes the
intended behavior at each relevant viewport; do not hardcode a desktop pixel value
globally. AI suggestions stay attributed and separate.

## Verification

Reopen the page at the same viewports. Record before and after evidence for the same issue
IDs. A source change is not browser verification. Mark blocked checks open. Report
verified, implemented-but-unverified, dismissed and unresolved items separately.
