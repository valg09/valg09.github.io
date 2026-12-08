import importlib.util
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('build_site', ROOT / 'scripts/build_site.py')
site = importlib.util.module_from_spec(spec)
spec.loader.exec_module(site)

class LinkCollector(HTMLParser):
    def __init__(self):
        super().__init__(); self.links=[]
    def handle_starttag(self, tag, attrs):
        if tag in {'a','link','img'}:
            attr=dict(attrs); self.links.extend(v for k,v in attr.items() if k in {'href','src'} and v)

class PortfolioTests(unittest.TestCase):
    def test_rejects_javascript_and_credentialed_links(self):
        for value in ('javascript:alert(1)', 'http://example.com', 'https://user:pw@example.com', 'https://example.com\\@attacker.test'):
            with self.subTest(value=value), self.assertRaises(ValueError): site.safe_url(value)
    def test_project_text_is_escaped(self):
        rows=site.validate_projects({'projects':[{'title':'<img src=x onerror=alert(1)>','status':'Planned','summary':'<script>alert(1)</script>','tools':['A&B']}]})
        result=site.projects_page(rows)
        self.assertNotIn('<script>',result)
        self.assertNotIn('<img src=x',result)
        self.assertIn('&lt;script&gt;',result)
        self.assertIn('A&amp;B',result)
    def test_invalid_project_status_fails_build(self):
        with self.assertRaises(ValueError): site.validate_projects({'projects':[{'title':'Test','status':'Done-ish','summary':'Example'}]})
    def test_build_outputs_complete_usable_static_pages(self):
        with tempfile.TemporaryDirectory() as tmp:
            output=Path(tmp); site.build(output)
            for name in ('index.html','resume.html','projects.html','blog.html'):
                content=(output/name).read_text(encoding='utf-8')
                self.assertIn('<main id="main">',content)
                self.assertIn('Skip to content',content)
                self.assertNotIn('<script',content)
                parser=LinkCollector(); parser.feed(content)
                for href in parser.links:
                    if not href.startswith(('https:','mailto:','tel:','#')):
                        self.assertTrue((output/href.split('#')[0]).is_file(),f'{name}: {href}')
            self.assertEqual((output/'profile.jpg').stat().st_size,(ROOT/'profile.jpg').stat().st_size)

if __name__=='__main__': unittest.main()
