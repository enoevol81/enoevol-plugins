# Release evidence

Local implementation is distinct from public submission and reviewer approval.

- Validate the marketplace and Design Steward with `claude plugin validate`.
- Run `python -m unittest discover -s _dev/tests` and both `_dev/tests/*-browser.cjs`.
- After editing `critic-overlay.js`, run `node _dev/scripts/build_overlay.mjs`.
- Run the evals. Build the upload ZIP with `_dev/scripts/package_design_steward.py`.
- Run the evals. The Claude directory refuses script files, so its listing
  tracks the `directory` branch. See `_dev/directory-edition/README.md` to update it.
- Run ledger dependency, stale-evidence and recovery regressions.
- Test source baselines against added/deleted/changed and excluded files.
- Test overlay note/drawing/edit export, reload/reinject, import rejection,
  ambiguous anchors, storage failure, and no automatic edit replay.
- Exercise the example at desktop and mobile sizes and preserve evidence.
- Record any missing live Claude-in-Chrome or model-driven acceptance evaluation.
- Include MIT license and installation requirements.
- Submit only after reviewing the tested release; do not equate local validation
  with Anthropic approval. No public submission is performed by the build script.
