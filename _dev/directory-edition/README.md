# Directory edition of Design Steward

Anthropic's plugin directory accepts script files only from Verified organizations. This
builds an instructions-only edition for the directory. The marketplace keeps the full
plugin in `design-steward/`.

- `files/` replaces files of the same path in `design-steward/`.
- `build.py` copies the plugin without its scripts and evals, applies `files/` and a list
  of text changes, then checks the result. A text change that no longer matches stops the
  build, so edits to the main plugin can't be missed.

To release: `python3 _dev/directory-edition/build.py`, then commit the contents of
`dist/directory/design-steward/` as `design-steward/` on the `directory` branch. The
directory listing must track that branch, not `main`.

Do not move code into Markdown or text files to get it accepted. If a step needs a script,
it belongs only in the full plugin.
