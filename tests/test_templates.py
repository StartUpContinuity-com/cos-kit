"""Regression tests for the cos-templates template library; no network, stdlib only."""
import json, pathlib, subprocess, sys, tempfile, unittest

BASE = pathlib.Path(__file__).resolve().parents[1]
SKILL = BASE / 'release/skills/cos-templates'
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(SKILL / 'scripts'))
import install  # noqa: E402
import template as tv  # noqa: E402


def write(path, text):
    path.write_bytes(text.encode('utf-8'))
    return path


class Templates(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = pathlib.Path(self.tmp.name)

    def minimal(self):
        return '%PMD-0.1\n%PMD:meta\ntitle: Hello\n%PMD:body\n# Hello\n\nA paragraph.\n%PMD:end\n'

    def test_skill_frontmatter_matches_installer_rules(self):
        name, desc = install.skill_info(SKILL)
        self.assertEqual(name, 'cos-templates')
        self.assertTrue(desc)
        self.assertLessEqual((SKILL / 'SKILL.md').stat().st_size, 256 * 1024)

    def test_no_cache_or_hidden_files_in_package(self):
        for p in SKILL.rglob('*'):
            self.assertFalse(p.name.startswith('.') or p.name == '__pycache__', str(p))
            self.assertFalse(p.is_symlink())

    def test_index_consistent_and_all_templates_valid(self):
        entries = tv.load_index(SKILL / 'assets' / 'templates')
        self.assertGreaterEqual(len(entries), 19)
        for e in entries:
            errors, warnings, placeholders = tv.validate_pmd(SKILL / 'assets' / 'templates' / e['file'])
            self.assertEqual(errors, [], e['id'])
            self.assertGreater(len(placeholders), 0, e['id'] + ' has no placeholders')
        self.assertEqual(subprocess.run([sys.executable, str(SKILL / 'scripts/template.py'), 'check-index'],
                                        capture_output=True, text=True).returncode, 0)

    def test_vendored_spec_carries_licence(self):
        lic = (SKILL / 'references/pmd-spec/LICENSE').read_text()
        self.assertIn('MIT License', lic)
        spec = (SKILL / 'references/pmd-spec/SPEC.md').read_text()
        self.assertIn('%PMD:end', spec)

    def test_reference_minimal_sample_passes(self):
        errors, _w, _p = tv.validate_pmd(write(self.dir / 'ok.pmd', self.minimal()))
        self.assertEqual(errors, [])

    def test_negative_cases_are_rejected(self):
        cases = {
            'missing-end': self.minimal().replace('%PMD:end\n', ''),
            'unsupported-version': self.minimal().replace('%PMD-0.1', '%PMD-9.0'),
            'section-order': '%PMD-0.1\n%PMD:body\n# x\n%PMD:meta\ntitle: x\n%PMD:end\n',
            'bad-meta-date': self.minimal().replace('title: Hello', 'title: x\ndate: 5 October 2026'),
            'stray-marker': self.minimal().replace('A paragraph.', '%PMD:meta oops'),
            'crlf': self.minimal().replace('\n', '\r\n'),
            'bom': '﻿' + self.minimal(),
            'unknown-section': self.minimal().replace('%PMD:body', '%PMD:styles\nfoo\n%PMD:body'),
            'external-image': self.minimal().replace('A paragraph.', '![x](https://example.com/a.png)'),
            'relative-link': self.minimal().replace('A paragraph.', '[x](other.pmd)'),
            'bad-form': '%PMD-0.1\n%PMD:meta\ntitle: x\n%PMD:body\nA paragraph.\n%PMD:form\nwrong: yes\n%PMD:end\n',
            'bad-table': self.minimal().replace('A paragraph.', '| a | b |\n|---|---|\n| only one |\n'),
            'unclosed-fence': self.minimal().replace('A paragraph.', '```sql\nSELECT 1;\n'),
            'duplicate-id': self.minimal().replace('A paragraph.', '# x {#same}\n\n# y {#same}\n'),
            'no-trailing-newline': self.minimal().rstrip('\n'),
        }
        for name, text in cases.items():
            errors, _w, _p = tv.validate_pmd(write(self.dir / f'{name}.pmd', text))
            self.assertTrue(errors, f'{name} was not rejected')

    def test_placeholder_in_heading_end_warns_not_errors(self):
        text = self.minimal().replace('# Hello', '# {{PROJECT_NAME}}')
        errors, warnings, _p = tv.validate_pmd(write(self.dir / 'warn.pmd', text))
        self.assertEqual(errors, [])
        self.assertTrue(any('heading' in w for w in warnings))

    def test_instantiate_replaces_and_enforces(self):
        entries = tv.load_index(SKILL / 'assets' / 'templates')
        entry = next(e for e in entries if e['id'] == 'project-charter')
        out = self.dir / 'made.pmd'
        result = subprocess.run([sys.executable, str(SKILL / 'scripts/template.py'), 'instantiate',
                                 entry['id'], '--out', str(out), '--set', 'PROJECT_NAME=Zeta roll-out',
                                 '--set', 'DOC_DATE=2027-01-31'], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        text = out.read_text()
        self.assertIn('Zeta roll-out', text)
        self.assertIn('date: 2027-01-31', text)
        self.assertIn('{{', text)  # unfilled placeholders remain visible by design
        errors, _w, _p = tv.validate_pmd(out)
        self.assertEqual(errors, [], 'produced document must stay valid')
        strict = subprocess.run([sys.executable, str(SKILL / 'scripts/template.py'), 'instantiate',
                                 entry['id'], '--out', str(self.dir / 'strict.pmd'), '--strict'],
                                capture_output=True, text=True)
        self.assertNotEqual(strict.returncode, 0)
        again = subprocess.run([sys.executable, str(SKILL / 'scripts/template.py'), 'instantiate',
                                entry['id'], '--out', str(out)], capture_output=True, text=True)
        self.assertNotEqual(again.returncode, 0, 'must refuse to overwrite')
        unknown = subprocess.run([sys.executable, str(SKILL / 'scripts/template.py'), 'instantiate',
                                  'no-such-template', '--out', str(self.dir / 'x.pmd')],
                                 capture_output=True, text=True)
        self.assertNotEqual(unknown.returncode, 0)

    def test_upstream_spec_samples_ground_truth(self):
        """Full-body grammar checks stay with the reference implementation; when the
        vendored research tree is present, structural checks must agree with it."""
        base = BASE.parent / 'pmd-research'
        if not base.is_dir():
            self.skipTest('pmd-research sample tree not present')
        for name in ('minimal', 'report', 'invoice', 'article', 'form'):
            errors, _w, _p = tv.validate_pmd(base / 'samples' / f'{name}.pmd')
            self.assertEqual(errors, [], f'official valid sample {name} rejected: {errors}')
        must_catch = {'bad-attribute', 'bad-base64', 'bad-directive', 'bad-field', 'bad-form',
                      'bad-meta', 'bad-table', 'duplicate-id', 'external-image', 'missing-end',
                      'relative-link', 'section-order', 'unclosed-fence', 'unknown-asset',
                      'unsupported-version'}
        for p in (base / 'invalid').glob('*.pmd'):
            errors, _w, _p = tv.validate_pmd(p)
            if p.stem in must_catch:
                self.assertTrue(errors, f'invalid sample {p.stem} not caught')
            elif errors:
                self.fail(f'validator flags out-of-scope sample {p.stem}: {errors}')


if __name__ == '__main__':
    unittest.main(verbosity=2)
