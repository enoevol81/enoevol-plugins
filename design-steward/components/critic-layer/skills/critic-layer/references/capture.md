# Capture & overlay (live browser)

Read this ONLY for a live review session (Phases 1-3). A synthesis-only run
(you were handed an existing `annotation_manifest.json`) does not need this file.

The overlay lives in the page the user is looking at. You inject it with a browser
tool, the user marks up the page, and you read the result back. `<plugin>` below is
the Design Steward plugin root.

## 1. Pick a browser

Use what this session has. Honor the user's choice if they named one. Otherwise take
the first that fits:

| Browser | Tools | Best for |
| --- | --- | --- |
| Built-in browser (Claude desktop app) | names containing `Claude_Browser` | local dev servers and public pages |
| Claude in Chrome | `mcp__claude-in-chrome__*` | pages behind the user's own sign-in |
| Playwright MCP | names containing `playwright` | local pages; must run with a visible window so the user can mark up |

Load the tools you need in one ToolSearch call: list tabs, open a tab, navigate, run
JavaScript, screenshot, resize. Tool names differ between browsers, so use the ones
the search returns.

**No browser tool:** say so plainly, then offer:

1. **Manual paste** (still a full live review): the user opens DevTools on the page
   (F12, Console), pastes the contents of `<plugin>/scripts/critic-overlay.min.js`, and
   reviews as normal. When done they click **Export** in the HUD (copies the JSON; also
   logged to the console as `__CRITIC_EXPORT__`) and paste it back. Continue at Phase 4.
2. **Synthesis only**: work from an export or issues they describe.

Never imply a live session happened when it didn't.

## 2. Tabs and viewports

- List tabs first; never reuse a tab ID from an earlier session. Open the target in a
  new tab unless the user names an existing one.
- **Pages behind sign-in:** the user signs in themselves before you inject. Never ask
  for, type or store credentials.
- Common sizes: desktop 1440x1200, tablet 768x1024, mobile 390x844. After resizing,
  read `innerWidth` to confirm the page really changed size (some browser windows have
  a minimum width), then tag the overlay: `window.__CRITIC__.setViewport('mobile')`.

## 3. Inject the overlay

Do not read the overlay file into the conversation unless step 2 below is needed: it
is about 40,000 characters.

1. **Load it by address (default).** Start this in the background; it serves the page
   scripts from this computer only and stops by itself after two hours:

   ```
   python3 "<plugin>/scripts/overlay_server.py"
   ```

   (Use `python` or `py -3` if `python3` is missing.) It prints one JSON line. Run the
   `overlay` value as JavaScript in the page. It returns `loaded`, `blocked` or
   `timeout`. If the tool shows an empty or pending result, check
   `!!window.__CRITIC__` instead. On a public site Chrome may ask the user to let the
   page reach their local network: tell them why, and let them choose.
   With Playwright, `page.addScriptTag({ path })` with the file path also works.
2. **Pass the contents.** If loading is blocked (the site's security policy, a declined
   prompt, or a browser that runs on another machine), read
   `<plugin>/scripts/critic-overlay.min.js` and pass all of it to the JavaScript tool.
3. **Manual paste** from section 1, which is not subject to the page's policy.
4. **Screenshots and conversation** if none of that works: capture the page, describe
   regions, and record notes in the same schema. Say that live pins are unavailable.

Injection is safe to repeat: it re-shows the overlay and never duplicates it. Inject
again after any full page load.

## 4. Read notes back: early and often

```js
JSON.stringify(window.__CRITIC__.export())
```

Do this when the user finishes a breakpoint, **and before any navigation, reload or new
URL**. A full load removes the overlay; injecting again can restore notes saved in that
tab. On long reviews, collect about every 10 notes. Take one screenshot of the annotated
page for the record.

**If you lose the tab**, the notes are not gone: the user clicks **Export** in the HUD
or runs `window.__CRITIC__.dump()` in DevTools, and pastes the JSON back.

## 5. Dialogs: hard rule

Never trigger `alert`, `confirm` or `prompt`, or click page controls that open native
dialogs. A dialog can freeze the browser connection. If the page opens one, ask the user
to dismiss it.

---

## Overlay API (`window.__CRITIC__`)

The designer drives the on-page HUD and pins; you only read and configure.

| Call | Purpose |
|------|---------|
| `.export()` | Returns the manifest/capture object — read this to collect notes; it returns `{notes, drawings, edits, counts, …}` and additional metadata. |
| `.dump()` | `console.log`s and returns the export as pretty JSON — recovery path (also used by the HUD Export button). |
| `.setViewport(name)` | Tag notes/drawings/edits with a breakpoint after `resize_window`. |
| `.setMode(name)` | `'pick'` / `'draw'` / `'edit'` / `'off'`. The designer normally drives this from the HUD; only call it if they ask. |
| `.notes` / `.drawings` / `.edits` | Live arrays of raw captured objects. |
| `.show()` / `.hide()` | Toggle overlay visibility (hide for a clean "before" shot). |
| `.clear()` / `.destroy()` | Reset all captures / remove the overlay entirely. Note: `.clear()` wipes note/drawing/edit *records* but does not roll back live DOM edits already applied — reload the page for that. |

The HUD's **Export** button does the user-facing equivalent of `.dump()`: clipboard copy + console log, no agent needed.

**Stay out of the designer's way.** Do not synthesize clicks, invent notes, or make edits during the live session — Pick/Draw/Edit are the human's real-time review. Only read and (if asked) `setViewport` / `setMode`.

### The export envelope

`export()` is versioned and self-describing — downstream tools (e.g. the
`canon-check` plugin) consume it as a prior design-review artifact, so treat the
field names as a contract:

```json
{
  "schemaVersion": 1, "tool": "critic-layer",
  "url": "https://site.com/", "path": "/", "title": "Homepage",
  "viewport": "desktop", "viewportSize": { "width": 1440, "height": 1200 },
  "capturedAt": "2026-07-11T18:04:00.000Z",
  "notes": [ /* note objects, each with anchorLive computed at export time */ ]
}
```

### The note object

```json
{
  "id": "note_001", "url": "/", "viewport": "desktop",
  "x": 0.42, "y": 0.31, "pageX": 611, "pageY": 388,
  "anchor": { "tag": "button", "id": "", "classes": ["cta","cta--primary"],
              "text": "Get started", "selector": "section.hero > div > button.cta.cta--primary" },
  "element_label": "button.cta.cta--primary",
  "category": "hierarchy", "severity": "medium",
  "note": "CTA feels buried against the hero background.",
  "desired_change": "Make this the obvious next action.",
  "authoredBy": "user", "status": "open",
  "createdAt": 1783749551292, "anchorLive": true
}
```

- **`x`/`y`** — element-local, normalized 0-1 (which *part* of the element). Read
  them per the position rubric in `synthesis.md`, not as page pixels.
- **`pageX`/`pageY`** — absolute document px, fallback anchor.
- **`anchor`** — identity for re-finding the element on re-render: prefer
  `selector`; `id` is validated against the stored tag/text; `text`+`classes` disambiguate repeated components.
- **`anchorLive`** (on export) — `true` if the element was re-found. If `false`,
  location is approximate; lean on `element_label` + note text.

### The drawing object

```json
{
  "id": "draw_001", "tool": "ellipse", "color": "#ff5b45", "width": 3,
  "label": "make this bigger", "viewport": "desktop", "url": "/",
  "points": [[612, 470], [180, 540]],
  "bbox": { "x": 60, "y": 470, "w": 120, "h": 70 }
}
```

- **`tool`** — `pen` (freehand: `points` is the full polyline) · `line` / `arrow`
  (`points` = [start, end]) · `rect` / `ellipse` (`points` = [corner, corner]).
- **`points`** — absolute **page** coordinates `[pageX, pageY]` (scroll-independent),
  so a drawing stays glued to content. `bbox` is the page-space bounding box —
  use it to say *which region/element* the markup sits over (intersect with element
  rects, or eyeball against the screenshot).
- **`label`** — optional text the designer typed for that mark; treat like a note.
- A drawing has no DOM anchor: localize it by `bbox` + the annotated screenshot.

### The edit object (live edit + captured diff)

```json
{
  "id": "edit_001", "element_label": "div.hero-card-title",
  "selector": "div.hero-card:nth-of-type(1) > div.hero-card-title",
  "anchor": { "tag": "div", "id": "", "classes": ["hero-card-title"], "text": "…", "selector": "…" },
  "anchorLive": true, "viewport": "desktop", "url": "/", "authoredBy": "user",
  "changes": [
    { "kind": "style", "prop": "font-size", "from": "34px", "to": "40px" },
    { "kind": "style", "prop": "color", "from": "rgb(17,17,17)", "to": "rgb(0,0,255)" },
    { "kind": "text", "from": "Old copy", "to": "New copy" },
    { "kind": "attr", "prop": "href", "from": "/old", "to": "/new" }
  ],
  "before": { "html": "…", "text": "…", "style": {…}, "attrs": {…} },
  "after":  { "html": "…", "text": "…", "style": {…}, "attrs": {…} }
}
```

- **`changes`** is the payload: an exact, minimal list of what the designer set.
  `kind` ∈ `text` | `style` | `attr` | `html`. Style props report **computed**
  `from`/`to` (readable, e.g. `rgb(...)`, `px`) but are only listed when the
  designer actually authored that inline property — no cascade noise.
- **`before`/`after`** are full snapshots for context/round-tripping; `changes` is
  what you turn into a directive. Prefer `changes` verbatim — it's the highest-
  fidelity signal Critic Layer produces.
- The edit is **already applied to the live DOM** (visible in the screenshot);
  your job at synthesis is to hand the coding agent the same diff to apply to
  source. Anchor the target with `selector` + `element_label` + `anchor`.

### Re-anchoring

Pins/edits reposition on scroll/resize by resolving `anchor` each frame (id/selector/class candidates validated against the snapshot; ambiguous matches remain unresolved). Notes survive sticky headers and lazy loads; heavy route re-renders can orphan a pin (`anchorLive` → false). A dead-anchored pin from a *different* SPA route is hidden on the current one (its data stays in the export). Drawings reposition by page coordinates, independent of the DOM. If a re-render tears the overlay's own DOM out, re-injecting rebuilds the HUD and recovers notes, drawings and edit records. See `../../../references/handoff.md` for tab storage, disk exports and import. Imported edits are records only.
