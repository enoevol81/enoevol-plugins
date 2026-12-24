#!/usr/bin/env python3
"""Build and check the instructions-only edition of Design Steward for the plugin directory."""
import json
from pathlib import Path
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'design-steward'
FILES = Path(__file__).resolve().parent / 'files'
OUT = ROOT / 'dist' / 'directory' / 'design-steward'

ALLOWED = {'.md', '.txt', '.json', '.yaml', '.yml', '.png', '.jpg', '.jpeg', '.gif', '.webp', '.ico'}
# Named by the directory's own rules, or not listed in its refusal: license and listing icon.
ALSO = {'LICENSE', '.claude-plugin/icon.svg'}

SCAN = '''2. **Count the values.** With your search tools, find how often each design value is
   used and in how many files. Search stylesheets, component files (including Vue,
   Svelte and Astro) and templates; leave out dependencies, build output and lockfiles.
   Cover each of these:
   - **Colors:** hex values, `rgb()`, `hsl()`, `oklch()`, `lab()`, `color-mix()` and
     similar. Ignore `#` links and HTML entities.
   - **Radii, spacing and type:** `border-radius`, `padding`, `margin`, `gap`,
     `font-family` and `font-size`, plus their camelCase forms in component code.
   - **CSS custom properties:** each `--name` and every value it is given. Light and dark
     values for one name are normal; two values in the same theme is a conflict.
   - **Utility classes:** such as `rounded-xl`, `bg-brand` or `p-4`, without prefixes
     like `hover:` or `md:`. A class and a raw value may be the same decision, so resolve
     it through the project's theme before calling it a conflict.

   Record the count of independent files for each value, with example locations; that
   count drives the "3+ independent files" rule. Report exact counts only for searches
   you ran in full. In Scope & limits, name the file types and folders you did not cover,
   such as Swift or Kotlin sources. Finding nothing in the files you searched is not
   evidence that a project has no design decisions.
'''

FRESHNESS = '''At audit time, save a baseline as `sources.json` in the run directory: the date, the
scope, the current commit, any uncommitted files, and for each source you relied on, its
path and content hash (`git hash-object <file>` prints one).

Before reusing a report, hash those files again, and look for relevant files added or
removed since the recorded commit. If anything differs, the report is stale for those
sources. If you cannot make the comparison, say that freshness is unknown. Additions and
deletions matter, as do uncommitted edits. Re-read'''

INVENTORY = '''Build a read-only inventory and save it as `inventory.json` in the run directory. List
tracked files with `git ls-files`, and untracked and ignored files with `git status
--porcelain --ignored`; without Git, list the folders directly. Leave out the contents of
dependency and build folders, but record that they exist.

For every Markdown document and every development-tool folder, add an entry to
`review_items` with a stable ID (`doc:<path>` or `tool:<name>`), its paths, its last commit
date, its modified date, and a status that starts as UNREVIEWED. The inventory records what
exists; it does not decide relevance or prove that a file is unused. Report folders you
left out, unknown history and errors as coverage limits.
'''

# (file, start, end, replacement): replaces from start up to, not including, end.
SPANS = [
    ('components/canon-check/skills/canon-check/SKILL.md', '2. **Run the deterministic pass.**', '3. **Read the written sources directly.**', SCAN),
    ('components/canon-check/skills/canon-check/SKILL.md', '- `scripts/scan_tokens.py` (run as shown', None, ''),
    ('components/canon-check/references/decision-contract.md', 'At audit time, save a baseline', ' changed sources and their', FRESHNESS),
    ('components/cut-weight/skills/cut-weight/SKILL.md', "Run the read-only inventory using", 'Read [intent-review.md]', INVENTORY + '\n'),
]

# (file, old, new): old must appear exactly once.
EDITS = [
    ('components/canon-check/skills/canon-check/SKILL.md', "plus a look at `scan_tokens.py`'s output for that category", 'and count the files that use it'),
    ('components/canon-check/skills/canon-check/references/sources.md', "exactly what `scripts/scan_tokens.py` is for; don't try to eyeball\n  frequency across dozens of files by hand.", 'what the counting step in the audit is for; search and count rather than\n  estimating.'),
    ('components/critic-layer/skills/brief/SKILL.md', 'using the bundled\nsource-candidate script;', 'by\nsearching as the handoff contract describes;'),
    ('components/hands-free/skills/execute/SKILL.md', 'then initialize it with the bundled `scripts/run_state.py` at the plugin root.', 'then write the ledger described there.'),
    ('components/hands-free/skills/execute/SKILL.md', 'The ledger checks file\n   existence and hashes, not whether a claim is true; you must evaluate the result.', 'A recorded\n   file and hash do not show that a claim is true; you must evaluate the result.'),
    ('components/cut-weight/skills/cut-weight/SKILL.md', "Use `--review-age-days N` to\noverride the default **60-day review trigger**.", 'The default\n**60-day review trigger** can be changed if the user asks.'),
    ('components/cut-weight/skills/cut-weight/SKILL.md', "discovered outside the script's\nregistry.", 'found later.'),
    ('components/cut-weight/skills/cut-weight/SKILL.md', '\nsecrets/data, CI,', '\nprivate configuration, data, CI,'),
    ('components/cut-weight/skills/cut-weight/references/evidence-signals.md', 'credentials/data,', 'private configuration, data,'),
    ('components/cut-weight/skills/cut-weight/references/entry-points.md', '**Config, data, and secrets are implicitly reachable**', '**Config and data are implicitly reachable**'),
    ('components/cut-weight/skills/cut-weight/references/intent-review.md', 'Do not inspect secrets', 'Do not inspect private configuration'),
    ('components/cut-weight/skills/cut-weight/references/workflow-handoff.md', 'not automatic script guarantees.', 'not guarantees.'),
    ('references/workflow.md', "Shared\nscripts live in `<plugin>/scripts/`, never inside a component. Use `python3`, then\n`python`, then `py -3`.\n", 'This\nedition contains instructions only. Use the tools this session has.\n'),
    ('references/workflow.md', '(`references/...`, `scripts/...`)', '(`references/...`)'),
    ('references/workflow.md', 'original notes/drawings/preview edits,', 'original notes,'),
    ('references/workflow.md', 'The freshness helper excludes these generated directories.', 'Leave these generated directories out of source baselines.'),
    ('references/workflow.md', 'The run ledger checks evidence presence/hashes and dependency order. It does not\nexecute tasks,', 'The run ledger records evidence, hashes and dependency order. It does not\nexecute tasks,'),
    ('skills/audit/SKILL.md', 'Run the scanner at `${CLAUDE_PLUGIN_ROOT}/components/canon-check/skills/canon-check/scripts/scan_tokens.py` and the source snapshot at `${CLAUDE_PLUGIN_ROOT}/scripts/source_snapshot.py`; use the snapshot before report reuse. Name anything the scanner could not read as a gap.', 'Count design values and check source freshness as those files describe. Name anything you did not search as a gap.'),
    ('skills/brief/SKILL.md', 'Run the `${CLAUDE_PLUGIN_ROOT}/scripts/source_candidates.py` helper, inspect candidates', "Search the project for each note's element, inspect candidates"),
    ('skills/execute/SKILL.md', 'Use `${CLAUDE_PLUGIN_ROOT}/scripts/run_state.py` and a `.design-steward/<run-id>/` run directory.', 'Keep the ledger in a `.design-steward/<run-id>/` run directory.'),
    ('skills/verify/SKILL.md', 'Measure with `${CLAUDE_PLUGIN_ROOT}/scripts/measure.js`, loaded through `${CLAUDE_PLUGIN_ROOT}/scripts/overlay_server.py`, and look at screenshots too.', 'Read real values from the page, and look at screenshots too.'),
    ('skills/cleanup/SKILL.md', 'Resolve all Cut Weight references and its inventory script inside that bundled\ncomponent: its `references/...` and `scripts/...` links are relative to\n`${CLAUDE_PLUGIN_ROOT}/components/cut-weight/skills/cut-weight/`. Run `${CLAUDE_PLUGIN_ROOT}/components/cut-weight/skills/cut-weight/scripts/inventory.py` for the inventory.', 'Its `references/...` links are relative to\n`${CLAUDE_PLUGIN_ROOT}/components/cut-weight/skills/cut-weight/`.'),
    ('.claude-plugin/plugin.json', 'Mark up a live page with notes, drawings and preview edits, then turn that feedback into', 'Walk through a live page with Claude, then turn your notes into'),
]

LEFTOVERS = re.compile(r'\b[\w-]+\.(?:py|js|cjs|mjs|sh)\b|`scripts/|/scripts/|__CRITIC__|__DS_MEASURE__|python3? |'
                       r'\b(?:npx|uvx|pipx|bunx|curl|wget)\b|credential|password|api.?key|\bsecrets?\b|sign.?in\b|DevTools', re.I)
# Examples of a user's own files, which the cleanup and audit guides discuss.
FINE = ('entry-points.md', 'sources.md', 'evidence-signals.md', 'agent-artifacts.md')


def build():
    shutil.rmtree(OUT, ignore_errors=True)
    for path in sorted(SOURCE.rglob('*')):
        rel = path.relative_to(SOURCE)
        if path.is_file() and rel.parts[0] != 'evals' and (path.suffix in ALLOWED or rel.as_posix() in ALSO):
            target = OUT / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(path.read_bytes())
    for path in sorted(FILES.rglob('*')):
        if path.is_file():
            target = OUT / path.relative_to(FILES)
            if not target.is_file():
                sys.exit(f'{target}: replaces a file that no longer exists in the main plugin')
            target.write_bytes(path.read_bytes())

    def change(name, edit):
        path = OUT / name
        path.write_text(edit(path.read_text(encoding='utf-8')), encoding='utf-8', newline='\n')

    for name, start, end, new in SPANS:
        def edit(text):
            if text.count(start) != 1 or (end and end not in text[text.index(start):]):
                sys.exit(f'{name}: section not found: {start!r}')
            i = text.index(start)
            return text[:i] + new + (text[text.index(end, i):] if end else '')
        change(name, edit)
    for name, old, new in EDITS:
        def edit(text):
            if text.count(old) != 1:
                sys.exit(f'{name}: expected once, found {text.count(old)}: {old[:70]!r}')
            return text.replace(old, new)
        change(name, edit)


def check():
    problems = []
    for path in sorted(OUT.rglob('*')):
        if not path.is_file():
            continue
        rel = path.relative_to(OUT).as_posix()
        if path.suffix not in ALLOWED and rel not in ALSO:
            problems.append(f'{rel}: file type not accepted')
        if path.suffix == '.md':
            text = path.read_text(encoding='utf-8')
            if path.name not in FINE:
                problems += [f'{rel}:{n}: {line.strip()[:110]}' for n, line in enumerate(text.splitlines(), 1) if LEFTOVERS.search(line.replace('tailwind.config.js', ''))]
            for ref in re.findall(r'(?:\$\{CLAUDE_PLUGIN_ROOT\}|<plugin(?: root)?>)/([\w./-]+)', text):
                if not (OUT / ref.removesuffix('...').rstrip('/')).exists():
                    problems.append(f'{rel}: missing {ref}')
            for ref in re.findall(r'(?<![\w/])(\.\./(?:[\w.-]+/)*[\w.-]+\.md)', text):
                if not (path.parent / ref).is_file():
                    problems.append(f'{rel}: missing {ref}')
    if json.loads((OUT / '.claude-plugin/plugin.json').read_text())['version'] != json.loads((SOURCE / '.claude-plugin/plugin.json').read_text())['version']:
        problems.append('version differs from the main plugin')
    return problems


if __name__ == '__main__':
    build()
    found = check()
    print('\n'.join(found) if found else f'OK: {OUT} ({sum(p.is_file() for p in OUT.rglob("*"))} files)')
    sys.exit(bool(found))
