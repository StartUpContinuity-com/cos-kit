"""Regression tests for built-in skill packages and brand alignment; stdlib only."""
import json, pathlib, subprocess, sys, tempfile, unittest

BASE = pathlib.Path(__file__).resolve().parents[1]
SKILLS = BASE / 'release' / 'skills'
BRAND = SKILLS / 'cos-brand'
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BRAND / 'scripts'))
import install  # noqa: E402
import brand  # noqa: E402


class BuiltInSkills(unittest.TestCase):
    def test_every_builtin_skill_frontmatter_is_valid(self):
        names = sorted(p.name for p in SKILLS.iterdir() if (p / 'SKILL.md').is_file())
        self.assertEqual(len(names), 15)
        catalogue = json.loads((BASE / 'release/core/cos_runtime/capability-catalogue.json').read_text())
        for name in names:
            parsed, desc = install.skill_info(SKILLS / name)
            self.assertEqual(parsed, name, f'frontmatter name mismatch in {name}')
            self.assertTrue(desc)
            self.assertIn(name, catalogue['skills'], f'{name} missing from capability mapping')
            self.assertIn(catalogue['skills'][name], catalogue['capabilities'], f'{name} maps to unknown domain')

    def test_no_cache_or_hidden_files_in_any_skill(self):
        for p in SKILLS.rglob('*'):
            if '.git' in p.parts:
                continue
            self.assertFalse(p.name.startswith('.') or p.name == '__pycache__', str(p))
            self.assertFalse(p.is_symlink())


class BrandTool(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = pathlib.Path(self.tmp.name)

    def css(self):
        p = self.dir / 'site.css'
        p.write_text(':root { --brand: #1a4f8b; }\n'
                     'body { font-family: "Inter", sans-serif; color: #222222; }\n'
                     'a { color: var(--brand); }\n'
                     'a:hover { color: #cf4817; }\n'
                     '.pill { background: #1a4f8b; }\n', encoding='utf-8')
        return p

    def test_css_extraction_finds_colours_fonts_and_custom_properties(self):
        draft = brand.css_draft(self.css())
        self.assertEqual(draft['schema'], 1)
        self.assertEqual(draft['palette']['accent'], '#1a4f8b')
        self.assertIn('#cf4817', json.dumps(draft))
        self.assertIn('--brand', draft['notes'][1])
        self.assertEqual(draft['fonts']['body'], 'Inter')
        self.assertTrue(draft['notes'][-1].startswith('colour frequency'))

    def test_theme_extraction_from_office_document(self):
        import zipfile
        theme_xml = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                     '<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="Test">'
                     '<a:clrScheme name="Test"><a:dk1><a:sysClr val="windowText" lastClr="000000"/></a:dk1>'
                     '<a:lt1><a:sysClr val="window" lastClr="FFFFFF"/></a:lt1>'
                     '<a:dk2><a:srgbClr val="1F2D3D"/></a:dk2><a:lt2><a:srgbClr val="E8F0FA"/></a:lt2>'
                     '<a:accent1><a:srgbClr val="1A4F8B"/></a:accent1><a:accent2><a:srgbClr val="C0392B"/></a:accent2>'
                     '<a:accent3><a:srgbClr val="27AE60"/></a:accent3><a:accent4><a:srgbClr val="F1C40F"/></a:accent4>'
                     '<a:accent5><a:srgbClr val="8E44AD"/></a:accent5><a:accent6><a:srgbClr val="16A085"/></a:accent6>'
                     '<a:hlink><a:srgbClr val="1A4F8B"/></a:hlink><a:folHlink><a:srgbClr val="8E44AD"/></a:folHlink></a:clrScheme>'
                     '<a:fontScheme name="Test"><a:majorFont><a:latin typeface="Georgia"/></a:majorFont>'
                     '<a:minorFont><a:latin typeface="Inter"/></a:minorFont></a:fontScheme></a:theme>')
        doc = self.dir / 'example.pptx'
        with zipfile.ZipFile(doc, 'w') as z:
            z.writestr('ppt/theme/theme1.xml', theme_xml)
        draft = brand.theme_draft(doc)
        self.assertEqual(draft['palette']['accent'], '#1a4f8b')
        self.assertEqual(draft['palette']['marker-ink'], '#000000')
        self.assertEqual(draft['fonts']['heading'], 'Georgia')
        self.assertEqual(draft['fonts']['body'], 'Inter')
        self.assertTrue(draft['notes'][1].startswith('theme slots'))

    def test_contrast_matches_known_wcag_values(self):
        self.assertAlmostEqual(brand.contrast('#ffffff', '#000000'), 21.0, places=1)
        self.assertGreater(brand.contrast('#6a5200', '#fff8ea'), 4.5)
        self.assertLess(brand.contrast('#ff8800', '#ffffff'), 3.0)

    def test_check_validates_schema_and_warns_on_low_contrast(self):
        good = self.dir / 'good.json'
        good.write_text(json.dumps({'schema': 1,
                                    'source': {'type': 'css', 'origin': 'x', 'captured': '2026-12-16', 'consent': 'explicit-operator'},
                                    'palette': {k: '#333333' for k in brand.PALETTE_KEYS},
                                    'fonts': {'body': '', 'heading': ''}, 'notes': []}), encoding='utf-8')
        self.assertEqual(subprocess.run([sys.executable, str(BRAND / 'scripts/brand.py'), 'check', str(good)],
                                        capture_output=True, text=True).returncode, 0)
        bad = self.dir / 'bad.json'
        bad.write_text(json.dumps({'schema': 2, 'palette': {'accent': 'red'}, 'source': {}}), encoding='utf-8')
        r = subprocess.run([sys.executable, str(BRAND / 'scripts/brand.py'), 'check', str(bad)],
                           capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('schema must be 1', r.stdout)

    def test_low_contrast_palette_warns(self):
        d = {'schema': 1,
             'source': {'type': 'css', 'origin': 'x', 'captured': '2026-12-16', 'consent': 'explicit-operator'},
             'palette': {'accent': '#ff8800', 'accent-soft': '#ffff88', 'marker': '#ff8800', 'marker-soft': '#ffffcc',
                         'marker-ink': '#ffaa55', 'rule': '#888888', 'muted': '#999999', 'chrome': '#aaaaaa'},
             'fonts': {'body': '', 'heading': ''}, 'notes': []}
        cfg = self.dir / 'loud.json'
        cfg.write_text(json.dumps(d), encoding='utf-8')
        r = subprocess.run([sys.executable, str(BRAND / 'scripts/brand.py'), 'check', str(cfg)],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, 'warnings must not fail the check')
        self.assertIn('below 4.5:1', r.stdout)

    def test_apply_rebrands_tokens_and_refuses_overwrite(self):
        template = SKILLS / 'cos-templates/assets/templates/business-case-sme.pmd'
        cfg = self.dir / 'branding.json'
        palette = dict(brand.TOKEN_MAP)
        palette.update({'accent': '#1a4f8b', 'accent-soft': '#e8f0fa', 'marker': '#b3541e',
                        'marker-soft': '#fdf0e7', 'marker-ink': '#7a3b12', 'rule': '#1f2d3d',
                        'muted': '#5a6a7a', 'chrome': '#6a7a8a'})
        cfg.write_text(json.dumps({'schema': 1,
                                   'source': {'type': 'css', 'origin': 'site.css', 'captured': '2026-12-16', 'consent': 'explicit-operator'},
                                   'palette': palette, 'fonts': {'body': 'Inter', 'heading': 'Georgia'}, 'notes': []}), encoding='utf-8')
        out = self.dir / 'branded.pmd'
        r = subprocess.run([sys.executable, str(BRAND / 'scripts/brand.py'), 'apply', str(template), str(out),
                            '--config', str(cfg)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        text = out.read_text(encoding='utf-8')
        for token in brand.TOKEN_MAP.values():
            self.assertNotIn(token, text, f'default token {token} survived')
        self.assertIn('#1a4f8b', text)
        self.assertIn('{{PROJECT_NAME}}', text)
        r2 = subprocess.run([sys.executable, str(BRAND / 'scripts/brand.py'), 'apply', str(template), str(out),
                             '--config', str(cfg)], capture_output=True, text=True)
        self.assertNotEqual(r2.returncode, 0, 'must refuse to overwrite')


if __name__ == '__main__':
    unittest.main(verbosity=2)
