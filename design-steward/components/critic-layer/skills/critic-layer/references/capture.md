# Opening the page and recording notes

## 1. Pick a browser

Use what this session has, and honor the user's choice if they named one: the built-in
browser in the Claude desktop app, Claude in Chrome, or another connected browser tool.
If there is none, ask for screenshots.

## 2. Screen sizes

Common sizes: desktop 1440x1200, tablet 768x1024, mobile 390x844. After resizing, confirm
the page's real width, because some browser windows have a minimum. Take a full
screenshot at each size and keep it with the run.

## 3. Record each note

Save to capture.json after every few notes and before leaving the page.

```json
{
  "schemaVersion": 1,
  "tool": "critic-layer",
  "sessionId": "home-2026-01-15-a",
  "url": "https://example.com/",
  "title": "Homepage",
  "viewport": "desktop",
  "viewportSize": { "width": 1440, "height": 1200 },
  "capturedAt": "2026-01-15T10:30:00Z",
  "notes": [
    {
      "id": "note_001",
      "issueId": "home-2026-01-15-a:note_001",
      "authoredBy": "user",
      "note": "This button gets lost",
      "category": "hierarchy",
      "severity": "medium",
      "status": "open",
      "anchor": {
        "tag": "a", "id": "", "classes": ["btn", "btn-primary"],
        "text": "Start free trial", "selector": "main section a.btn-primary"
      },
      "anchorStatus": "matched",
      "current": { "background": "#e6e6e6" },
      "requested": null
    }
  ],
  "drawings": [],
  "edits": []
}
```

- `note` is the user's wording, unchanged.
- `anchor` identifies the element: its tag, id, classes, visible text and a selector that
  matches only it. Set `anchorStatus` to `matched`, `ambiguous` or `missing`, honestly.
- `current` holds values you read from the page. `requested` holds an exact value the user
  gave. Leave either out when there is none.
- Number notes in order and never reuse a number.
- One capture covers one page at one screen size.
- `drawings` and `edits` are normally empty here. Captures imported from other Critic
  Layer versions may have them; read them as described in `output.md`.

## 4. What to leave out

Record only what the feedback needs. Leave out personal details, form contents and
anything unrelated that happens to be on the page.
