import importlib.util
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
import re
import yaml

ROOT = Path(__file__).resolve().parents[2]
STEWARD = ROOT / 'design-steward'


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


snap = module('snapshot', 'design-steward/scripts/source_snapshot.py')
mapping = module('mapping', 'design-steward/scripts/source_candidates.py')


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.ledger = self.root / '.hands-free/run.json'
        self.plan = self.root / 'plan.json'
        self.plan.write_text(json.dumps({'schemaVersion': 1, 'outcome': 'Fixture', 'steps': [
            {'id': 'build', 'acceptance': 'Button changed', 'dependsOn': []},
            {'id': 'verify', 'acceptance': 'Button tested', 'dependsOn': ['build']}]}))

    def tearDown(self):
        self.temp.cleanup()

    def run_state(self, action, *args, code=0):
        result = subprocess.run([sys.executable, str(ROOT / 'design-steward/scripts/run_state.py'), action,
                                 str(self.ledger), *args], capture_output=True, text=True)
        self.assertEqual(result.returncode, code, result.stderr)
        return json.loads(result.stdout) if result.returncode == 0 else result.stderr

    def init(self):
        self.run_state('init', '--plan', str(self.plan), '--root', str(self.root))

    def test_dependencies_and_completion_require_evidence(self):
        self.init()
        self.run_state('start', '--step', 'verify', code=1)
        self.run_state('complete', '--step', 'build', '--result', 'done', code=1)
        self.run_state('complete', '--step', 'build', '--evidence', 'missing.txt', '--result', 'done', code=1)
        (self.root / 'button.css').write_text('border-radius: 8px')
        self.run_state('complete', '--step', 'build', '--evidence', 'button.css', '--result', '8px confirmed')
        self.run_state('start', '--step', 'verify')

    def test_resume_invalidates_changed_evidence_and_dependents(self):
        self.init()
        (self.root / 'button.css').write_text('8px')
        (self.root / 'test.txt').write_text('PASS')
        for step, file in [('build', 'button.css'), ('verify', 'test.txt')]:
            self.run_state('complete', '--step', step, '--evidence', file, '--result', 'checked')
        self.assertTrue(self.run_state('status')['complete'])
        (self.root / 'button.css').write_text('6px')
        self.assertEqual(self.run_state('status')['staleSteps'], ['build', 'verify'])
        data = self.run_state('resume')
        self.assertEqual([s['status'] for s in data['steps']], ['pending', 'pending'])

    def test_missing_evidence_and_interruption(self):
        self.init()
        self.run_state('start', '--step', 'build')
        self.assertEqual(self.run_state('resume')['steps'][0]['status'], 'pending')
        self.run_state('block', '--step', 'build', '--result', 'No preview', code=1)
        self.run_state('block', '--step', 'build', '--result', 'No preview', '--next', 'Start preview')
        self.assertEqual(self.run_state('status')['run']['nextAction'], 'Start preview')

    def test_reopening_completed_dependency_invalidates_verification(self):
        self.init()
        (self.root / 'proof.txt').write_text('PASS')
        for step in ['build', 'verify']:
            self.run_state('complete', '--step', step, '--evidence', 'proof.txt', '--result', 'checked')
        self.run_state('start', '--step', 'build')
        self.assertEqual(self.run_state('status')['staleSteps'], ['verify'])
        self.assertEqual([s['status'] for s in self.run_state('resume')['steps']], ['pending', 'pending'])

    def test_reject_existing_run_and_dependency_cycle(self):
        self.init()
        self.run_state('init', '--plan', str(self.plan), code=1)
        data = json.loads(self.plan.read_text())
        data['steps'][0]['dependsOn'] = ['verify']
        self.plan.write_text(json.dumps(data))
        self.ledger = self.root / 'other.json'
        self.run_state('init', '--plan', str(self.plan), code=1)

    def test_source_baseline_changes_and_output_exclusion(self):
        (self.root / 'design.md').write_text('8px')
        old = snap.snapshot(self.root)
        (self.root / 'design.md').write_text('6px')
        (self.root / 'new.css').write_text('color: red')
        (self.root / 'plan.json').unlink()
        (self.root / '_canon-check').mkdir()
        (self.root / '_canon-check/report.md').write_text('Generated report')
        delta = snap.changes(old, snap.snapshot(self.root))
        self.assertEqual(delta['changed'], ['design.md'])
        self.assertEqual(delta['added'], ['new.css'])
        self.assertEqual(delta['removed'], ['plan.json'])

    def test_bounded_scan_is_not_fresh_and_scope_cannot_escape(self):
        (self.root / 'large.css').write_text('x' * 2_000_001)
        self.assertFalse(snap.snapshot(self.root)['complete'])
        with self.assertRaises(ValueError):
            snap.snapshot(self.root, '..')

    def test_mapping_reports_candidates_not_certainty(self):
        (self.root / 'Button.tsx').write_text('<button id="start">Get started</button>')
        capture = {'sessionId': 'fixture', 'notes': [{'id': 'note_001', 'anchor': {'id': 'start', 'text': 'Get started'}}]}
        result = mapping.candidates(self.root, capture)['issues'][0]
        self.assertEqual(result['issueId'], 'fixture:note_001')
        self.assertFalse(result['verified'])
        self.assertEqual(result['matches'][0]['path'], 'Button.tsx')
        merged = mapping.candidates(self.root, {'captures': [capture]})
        self.assertEqual(merged['issues'][0]['issueId'], 'fixture:note_001')

    def scan(self):
        out = subprocess.run([sys.executable, str(STEWARD / 'components/canon-check/skills/canon-check/scripts/scan_tokens.py'),
                              str(self.root)], capture_output=True, text=True, check=True)
        return json.loads(out.stdout)

    def test_scanner_reads_modern_styles(self):
        self.plan.unlink()
        (self.root / 'app.css').write_text(
            '@theme { --color-brand: oklch(0.72 0.19 28); --font: "Geist", sans-serif }\n'
            '.dark { --color-brand: #fff }\n'
            '.a { color: color-mix(in oklab, var(--color-brand) 20%, white); border-radius: 0.5rem; font-family: "Geist", serif }')
        (self.root / 'Card.vue').write_text('<b class="md:rounded-xl hover:bg-brand p-4">x</b><style>.b{border-radius:12px}</style>')
        (self.root / 'b.ts').write_text('cva("rounded-md", {variants: {size: {lg: "rounded-full"}}}); color(row)')
        (self.root / 'p.html').write_text('<p style="color:#abcdef">It&#8217;s <a href="#add">x</a></p>')
        data = self.scan()
        values = lambda key: {v['value'] for v in data[key]['values']}
        self.assertEqual(values('colors'), {'oklch(0.72 0.19 28)', '#fff', '#abcdef',
                                            'color-mix(in oklab, var(--color-brand) 20%, white)'})
        self.assertEqual(values('radii'), {'0.5rem', '12px'})
        self.assertEqual(values('fonts'), {'"Geist", serif'})
        self.assertEqual(values('utility_classes'), {'rounded-xl', 'bg-brand', 'p-4', 'rounded-md', 'rounded-full'})
        first = data['custom_properties']['values'][0]
        self.assertEqual((first['name'], len(first['definitions'])), ('--color-brand', 2))

    def test_scanner_names_what_it_cannot_read(self):
        self.plan.unlink()
        (self.root / 'View.swift').write_text('Color.red')
        data = self.scan()
        self.assertEqual(data['unscanned_types'], {'.swift': 1})
        self.assertIn('cannot read', data['note'])

    def test_overlay_build_is_current(self):
        source = (STEWARD / 'scripts/critic-overlay.js').read_bytes()
        head = (STEWARD / 'scripts/critic-overlay.min.js').read_text(encoding='utf-8').splitlines()[0]
        self.assertIn(hashlib.sha256(source).hexdigest(), head, 'Run node _dev/scripts/build_overlay.mjs')

    def test_overlay_server_serves_only_its_two_files(self):
        proc = subprocess.Popen([sys.executable, str(STEWARD / 'scripts/overlay_server.py')], stdout=subprocess.PIPE, text=True)
        try:
            base = re.search(r'http://127\.0\.0\.1:\d+', proc.stdout.readline()).group()
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            self.assertIn(b'__CRITIC__', opener.open(base + '/overlay.js').read())
            self.assertIn(b'__DS_MEASURE__', opener.open(base + '/measure.js').read())
            for path in ('/', '/run_state.py', '/../run_state.py'):
                with self.assertRaises(urllib.error.HTTPError):
                    opener.open(base + path)
        finally:
            proc.kill()
            proc.wait()
            proc.stdout.close()

    def test_skills_and_local_contract_links(self):
        self.assertEqual(len(list((STEWARD / 'skills').glob('*/SKILL.md'))), 7)
        for skill in [*(STEWARD / 'skills').glob('*/SKILL.md'), *(STEWARD / 'components').glob('*/skills/*/SKILL.md')]:
            text = skill.read_text(encoding='utf-8')
            metadata = yaml.safe_load(text.split('---', 2)[1])
            self.assertEqual(metadata['name'], skill.parent.name)
            self.assertIsInstance(metadata['description'], str)
        for doc in STEWARD.rglob('*.md'):
            if 'evals' in doc.parts:
                continue
            text = doc.read_text(encoding='utf-8')
            for ref in re.findall(r'(?<![\w/])(\.\./(?:[\w.-]+/)*[\w.-]+\.md)', text):
                self.assertTrue((doc.parent / ref).is_file(), f'{doc}: {ref}')
            for ref in re.findall(r'(?:\$\{CLAUDE_PLUGIN_ROOT\}|<plugin(?: root)?>)/([\w./-]+)', text):
                # Compare exact names: Windows ignores trailing dots and case.
                path = STEWARD
                for part in ref.removesuffix('...').rstrip('/').split('/'):
                    self.assertIn(part, os.listdir(path), f'{doc}: {ref}')
                    path = path / part

    def test_directory_edition_builds_clean(self):
        run = subprocess.run([sys.executable, str(ROOT / '_dev/directory-edition/build.py')], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)

    def test_marketplace_matches_folders_and_readme(self):
        market = json.loads((ROOT / '.claude-plugin/marketplace.json').read_text(encoding='utf-8'))
        listed = {p['name'] for p in market['plugins']}
        self.assertEqual(listed, {p.parent.parent.name for p in ROOT.glob('*/.claude-plugin/plugin.json')})
        self.assertEqual(listed, set(re.findall(r'^\| \*\*([\w-]+)\*\*', (ROOT / 'README.md').read_text(encoding='utf-8'), re.M)))


if __name__ == '__main__':
    unittest.main()
