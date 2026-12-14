"""Exercise the release checks against temporary copies of the real site."""

import shutil
import tempfile
import unittest
from pathlib import Path

from scripts.check_site import PUBLIC_FILES, ROOT, SiteError, check_site, stage


class PortfolioChecks(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        for name in PUBLIC_FILES:
            shutil.copyfile(ROOT / name, self.root / name)

    def change(self, name, before, after):
        path = self.root / name
        source = path.read_text(encoding="utf-8")
        self.assertIn(before, source)
        path.write_text(source.replace(before, after, 1), encoding="utf-8")

    def test_catalog_and_routes(self):
        _, returns = check_site(self.root)
        self.assertEqual(returns, 12)

    def test_wrong_return_even_when_destination_exists(self):
        self.change("project-ubuntu.html", "blog.html#open-ubuntu", "projects.html#open-ubuntu")
        with self.assertRaisesRegex(SiteError, "wrong return path"):
            check_site(self.root)

    def test_missing_fragment_blocks_release(self):
        self.change("index.html", "experience.html#citigroup", "experience.html#missing")
        output = self.root / "release"
        with self.assertRaisesRegex(SiteError, "broken link"):
            stage(self.root, output)
        self.assertFalse(output.exists())

    def test_duplicate_id(self):
        self.change("experience.html", 'id="tcnj"', 'id="citigroup"')
        with self.assertRaisesRegex(SiteError, "duplicate ID"):
            check_site(self.root)

    def test_missing_script(self):
        (self.root / "site.js").unlink()
        with self.assertRaisesRegex(SiteError, "site.js"):
            check_site(self.root)

    def test_redirect_loop(self):
        self.change("resume.html", "url=experience.html", "url=resume.html")
        with self.assertRaisesRegex(SiteError, "redirect"):
            check_site(self.root)

    def test_gray_card_stays_inactive(self):
        self.change("projects.html", "Habitat Intelligence", '<a href="index.html">Habitat Intelligence</a>')
        with self.assertRaisesRegex(SiteError, "inactive project"):
            check_site(self.root)

    def test_external_tab_protection(self):
        self.change("project-s3-portfolio.html", 'rel="noopener noreferrer"', 'rel="external"')
        with self.assertRaisesRegex(SiteError, "new tab"):
            check_site(self.root)

    def test_third_party_script_policy(self):
        self.change("index.html", "script-src 'self'", "script-src 'self' https:")
        with self.assertRaisesRegex(SiteError, "Content Security Policy"):
            check_site(self.root)

    def test_referrer_policy(self):
        self.change("projects.html", 'content="same-origin"', 'content="unsafe-url"')
        with self.assertRaisesRegex(SiteError, "referrer policy"):
            check_site(self.root)

    def test_unexpected_inline_handler(self):
        self.change("experience.html", "<main ", '<main onload="unexpected()" ')
        with self.assertRaisesRegex(SiteError, "inline event handler"):
            check_site(self.root)

    def test_insecure_external_link(self):
        self.change("index.html", "https://github.com/valg09", "http://github.com/valg09")
        with self.assertRaisesRegex(SiteError, "invalid destination"):
            check_site(self.root)

    def test_error_page_recovery_from_nested_url(self):
        self.change("404.html", 'href="/projects.html"', 'href="projects.html"')
        with self.assertRaisesRegex(SiteError, "root-relative"):
            check_site(self.root)

    def test_missing_portrait_description(self):
        self.change("index.html", 'alt="Gilbson Val"', 'alt=""')
        with self.assertRaisesRegex(SiteError, "portrait description"):
            check_site(self.root)

    def test_release_excludes_private_and_stale_files(self):
        for name in (".env", "notes.txt", "draft.html"):
            (self.root / name).write_text("example", encoding="utf-8")
        output = self.root / "release"
        stage(self.root, output)
        self.assertEqual({file.name for file in output.iterdir()}, set(PUBLIC_FILES))
        with self.assertRaisesRegex(SiteError, "fresh output directory"):
            stage(self.root, output)


if __name__ == "__main__":
    unittest.main()
