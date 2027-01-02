"""Exercise the release checks against temporary copies of the real site."""

import shutil
import tempfile
import unittest
from pathlib import Path

from scripts.check_site import (
    CREDLY, LAB_REQUEST, PUBLIC_FILES, ROOT, STYLES, VERSION, SiteError, check_site, refresh_assets, stage,
)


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

    def test_full_menu_label_on_links_and_current_page(self):
        for page in ("index.html", "certs.html", "project-ubuntu.html"):
            with self.subTest(page=page):
                self.change(page, ">Certifications<", '>Cert<span class="full-label">ification</span>s<')
                with self.assertRaisesRegex(SiteError, "full Certifications"):
                    check_site(self.root)
                shutil.copyfile(ROOT / page, self.root / page)

    def test_catalog_and_routes(self):
        _, returns = check_site(self.root)
        self.assertEqual(returns, 22)

    def test_five_expandable_skills(self):
        self.change("index.html", '<summary id="skill-aws">', '<summary>')
        with self.assertRaisesRegex(SiteError, "interactive skills"):
            check_site(self.root)

    def test_skill_should_reach_specific_evidence(self):
        self.change("index.html", 'href="experience.html#production"', 'href="experience.html"')
        with self.assertRaisesRegex(SiteError, "role or training"):
            check_site(self.root)

    def test_homepage_skills_cannot_sprawl(self):
        self.change("index.html", '</main>', '<details class="skill-row"></details></main>')
        with self.assertRaisesRegex(SiteError, "interactive skills"):
            check_site(self.root)

    def test_work_history_not_duplicated(self):
        self.change("index.html", "</main>", '<aside class="work-panel"></aside></main>')
        with self.assertRaisesRegex(SiteError, "work history belongs"):
            check_site(self.root)

    def test_every_screen_has_a_control(self):
        self.change("index.html", 'for="workshop-exams"', 'for="workshop-practice"')
        with self.assertRaisesRegex(SiteError, "screenshot controls"):
            check_site(self.root)

    def test_gap_lab_is_separate_from_projects(self):
        self.change("index.html", 'id="gap-lab"', 'id="other-section"')
        with self.assertRaisesRegex(SiteError, "separate section"):
            check_site(self.root)

    def test_all_gap_views_and_captions_match(self):
        for page in ("index.html", "project-cloud-workshop.html"):
            source = (self.root / page).read_text()
            for view in ("practice", "analytics", "review", "exams", "session", "knowledge", "sync"):
                self.assertEqual(source.count(f'for="workshop-{view}"'), 1)
        self.change("index.html", 'id="workshop-sync-note" class="slide-caption caption-seven">',
                    'id="workshop-sync-note" class="slide-caption caption-seven">Mismatch. ')
        with self.assertRaisesRegex(SiteError, "captions and starting image"):
            check_site(self.root)

    def test_no_gallery_boilerplate_in_zoom(self):
        self.change("project-cloud-workshop.html", '<small id="zoom-note">', '<small id="zoom-note">Sample data ')
        with self.assertRaisesRegex(SiteError, "sample data label"):
            check_site(self.root)

    def test_aws_training_is_not_a_disclosure(self):
        self.change("certs.html", '<section class="lab-training"', '<details class="lab-training"')
        with self.assertRaisesRegex(SiteError, "static section"):
            check_site(self.root)

    def test_aws_training_has_no_interactive_controls(self):
        self.change("certs.html", '<h2 id="training-title">', '<button>Hide</button><h2 id="training-title">')
        with self.assertRaisesRegex(SiteError, "must be plain text"):
            check_site(self.root)

    def test_selected_screen_matches_visible_image(self):
        self.change("index.html", 'value="analytics" checked', 'value="analytics"')
        with self.assertRaisesRegex(SiteError, "visible figure"):
            check_site(self.root)

    def test_no_duplicate_visible_screens(self):
        self.change("project-cloud-workshop.html", 'value="practice"', 'value="practice" checked')
        with self.assertRaisesRegex(SiteError, "visible figure"):
            check_site(self.root)

    def test_enlarge_opens_the_selected_image(self):
        self.change("index.html", 'href="gap-practice.jpg?v=', 'href="gap-exams.jpg?v=')
        with self.assertRaisesRegex(SiteError, "enlargement links"):
            check_site(self.root)

    def test_cards_share_one_group_on_each_page(self):
        for page in ("index.html", "projects.html"):
            with self.subTest(page=page):
                self.change(page, 'name="portfolio-project"', 'name="per-row"')
                with self.assertRaisesRegex(SiteError, "disclosure group"):
                    check_site(self.root)
                shutil.copyfile(ROOT / page, self.root / page)

    def test_only_gap_lab_images_on_home(self):
        self.change("index.html", "gap-analytics.jpg", "shortlist-inbox.jpg")
        refresh_assets(self.root)
        with self.assertRaisesRegex(SiteError, "unexpected project screenshot"):
            check_site(self.root)

    def test_shortlist_has_two_distinct_slides(self):
        self.change("project-shortlist.html", 'for="shortlist-position"', 'for="shortlist-inbox"')
        with self.assertRaisesRegex(SiteError, "screenshot controls"):
            check_site(self.root)

    def test_empty_screenshot_captions_fail(self):
        file = self.root / "project-shortlist.html"
        line = next(line for line in file.read_text().splitlines() if 'id="shortlist-position-note"' in line)
        self.change(file.name, line, line.split(">")[0] + "> </p>")
        with self.assertRaisesRegex(SiteError, "needs a caption"):
            check_site(self.root)

    def test_image_changes_need_fresh_urls(self):
        with (self.root / "gap-review.jpg").open("ab") as handle:
            handle.write(b"changed")
        with self.assertRaisesRegex(SiteError, "stale asset version"):
            check_site(self.root)
        refresh_assets(self.root)
        check_site(self.root)

    def test_old_contact_bookmarks_and_fallback(self):
        self.change("contact.html", 'href="index.html#contact"', 'href="index.html"')
        with self.assertRaisesRegex(SiteError, "fallback link"):
            check_site(self.root)

    def test_every_menu_links_to_contact(self):
        self.change("project-ubuntu.html", 'href="index.html#contact"', 'href="index.html"')
        with self.assertRaisesRegex(SiteError, "Contact must go"):
            check_site(self.root)

    def test_email_available_without_clipboard(self):
        self.change("index.html", 'class="email-fallback"', 'class="email-fallback" hidden')
        with self.assertRaisesRegex(SiteError, "visible address"):
            check_site(self.root)

    def test_each_topic_has_the_right_email_subject(self):
        self.change("index.html", "Job%20opportunity", "Project%20collaboration")
        with self.assertRaisesRegex(SiteError, "email subjects"):
            check_site(self.root)

    def test_bio_has_a_working_return_path(self):
        self.change("project-ai-collaboration.html", "index.html#open-ai-collaboration",
                    "index.html#open-habitat")
        with self.assertRaisesRegex(SiteError, "wrong return path"):
            check_site(self.root)

    def test_employer_list_stays_complete(self):
        self.change("experience.html", '<section class="employer"', '<section class="other"')
        with self.assertRaisesRegex(SiteError, "employer on Experience"):
            check_site(self.root)

    def test_internship_is_in_the_work_history(self):
        history = (self.root / "experience.html").read_text(encoding="utf-8")
        internship = history.split('id="magnet"', 1)[1].split("</section>", 1)[0]
        for fact in ("Student Technology Intern", "Union County Magnet High School",
                     "Scotch Plains, NJ", "Jun 2016 – Jun 2017"):
            self.assertIn(fact, internship)

    def test_home_and_certifications_return_to_different_places(self):
        self.change("project-cloud-workshop.html", "index.html#open-cloud-workshop",
                    "certs.html#open-cloud-workshop")
        with self.assertRaisesRegex(SiteError, "wrong return path"):
            check_site(self.root)

    def test_wrong_return_even_when_destination_exists(self):
        self.change("project-ubuntu.html", "projects.html#open-ubuntu", "projects.html#open-habitat")
        with self.assertRaisesRegex(SiteError, "wrong return path"):
            check_site(self.root)

    def test_missing_fragment_blocks_release(self):
        self.change("index.html", "experience.html#tcnj", "experience.html#missing")
        output = self.root / "release"
        with self.assertRaisesRegex(SiteError, "broken link"):
            stage(self.root, output)
        self.assertFalse(output.exists())

    def test_duplicate_id(self):
        self.change("experience.html", 'id="tcnj"', 'id="citigroup"')
        with self.assertRaisesRegex(SiteError, "duplicate ID"):
            check_site(self.root)

    def test_asset_edits_require_fresh_urls(self):
        for name in STYLES + ("site.js",):
            with self.subTest(asset=name):
                with (self.root / name).open("a", encoding="utf-8") as file:
                    file.write("\n/* changed */\n")
                with self.assertRaisesRegex(SiteError, "stale asset version"):
                    check_site(self.root)
                refresh_assets(self.root)
                check_site(self.root)

    def test_refresh_is_repeatable_and_preserves_root_paths(self):
        path = self.root / "404.html"
        original = path.read_bytes()
        self.assertIn(b'href="/style.css?v=', original)
        refresh_assets(self.root)
        self.assertEqual(path.read_bytes(), original)

    def test_missing_script(self):
        (self.root / "site.js").unlink()
        with self.assertRaisesRegex(SiteError, "site.js"):
            check_site(self.root)

    def test_redirect_loop(self):
        self.change("resume.html", "url=experience.html", "url=resume.html")
        with self.assertRaisesRegex(SiteError, "redirect"):
            check_site(self.root)

    def test_card_has_no_extra_controls(self):
        self.change("projects.html", "<h3>Habitat Intelligence</h3>",
                    '<h3><a href="index.html">Habitat Intelligence</a></h3>')
        with self.assertRaisesRegex(SiteError, "unexpected project card control"):
            check_site(self.root)

    def test_missing_slate_card_toggle(self):
        self.change("projects.html", 'class="tile-toggle" id="open-catalogiq"', 'id="open-catalogiq"')
        with self.assertRaisesRegex(SiteError, "disclosure"):
            check_site(self.root)

    def test_all_project_destinations_are_distinct(self):
        self.change("projects.html", "project-voyage.html#via-projects",
                    "project-finance.html#via-projects")
        with self.assertRaisesRegex(SiteError, "distinct overview"):
            check_site(self.root)

    def test_missing_overview_on_slate_card(self):
        self.change("projects.html", 'data-project-entry="" href="project-media.html',
                    'href="project-media.html')
        with self.assertRaisesRegex(SiteError, "overview"):
            check_site(self.root)

    def test_category_shortcuts(self):
        self.change("projects.html", 'href="#group-3"', 'href="#missing"')
        with self.assertRaisesRegex(SiteError, "broken link"):
            check_site(self.root)

    def test_missing_featured_back(self):
        self.change("index.html", 'class="tile-back"', 'class="absent"')
        with self.assertRaisesRegex(SiteError, "both faces"):
            check_site(self.root)

    def test_invitation_destination(self):
        self.change("project-cloud-workshop.html", LAB_REQUEST, "https://example.org/draft")
        with self.assertRaisesRegex(SiteError, "invalid destination"):
            check_site(self.root)

    def test_certifications_return(self):
        self.change("project-cloud-workshop.html", "certs.html#open-cloud-workshop",
                    "projects.html#open-cloud-workshop")
        with self.assertRaisesRegex(SiteError, "wrong return path"):
            check_site(self.root)

    def test_featured_project_return(self):
        self.change("project-s3-portfolio.html", "index.html#open-s3-portfolio",
                    "projects.html#open-s3-portfolio")
        with self.assertRaisesRegex(SiteError, "wrong return path"):
            check_site(self.root)

    def test_legacy_writing_bookmark(self):
        self.change("blog.html", "url=index.html", "url=blog.html")
        with self.assertRaisesRegex(SiteError, "redirect"):
            check_site(self.root)

    def test_preview_does_not_ship(self):
        self.change("index.html", "</main>", "<p>Private preview</p></main>")
        with self.assertRaisesRegex(SiteError, "retired content"):
            check_site(self.root)

    def test_public_pages_do_not_inherit_staging_robots(self):
        self.change("experience.html", "</head>", '<meta name="robots" content="noindex"></head>')
        with self.assertRaisesRegex(SiteError, "robots"):
            check_site(self.root)

    def test_reject_mixed_release_versions(self):
        self.change("experience.html", f" {VERSION}</span>", " v0.0</span>")
        with self.assertRaisesRegex(SiteError, "release version"):
            check_site(self.root)

    def test_credly_on_certifications_only(self):
        self.change("certs.html", CREDLY, "https://github.com/valg09")
        with self.assertRaisesRegex(SiteError, "Credly"):
            check_site(self.root)

    def test_private_files_are_not_referenced_in_scripts(self):
        self.change("site.js", "'use strict';", "'use strict'; // review-data.js")
        with self.assertRaisesRegex(SiteError, "private material"):
            check_site(self.root)

    def test_secret_in_page_blocks_staging(self):
        self.change("index.html", "</main>", "<!-- " + "AKIA" + "Z" * 16 + " --></main>")
        output = self.root / "release"
        with self.assertRaisesRegex(SiteError, "possible credential"):
            stage(self.root, output)
        self.assertFalse(output.exists())

    def test_no_third_party_styles_or_images(self):
        with (self.root / "pages.css").open("a", encoding="utf-8") as file:
            file.write('\n@import "https://example.org/theme.css";\n')
        with self.assertRaisesRegex(SiteError, "CSS resource"):
            check_site(self.root)

    def test_no_extra_email_recipients(self):
        self.change("project-cloud-workshop.html", LAB_REQUEST, LAB_REQUEST + "&amp;bcc=example@example.org")
        with self.assertRaisesRegex(SiteError, "invalid destination"):
            check_site(self.root)

    def test_s3_and_backend_are_plans(self):
        entry = (self.root / "project-s3-portfolio.html").read_text(encoding="utf-8")
        for text in ("<dt>Live now</dt>", "GitHub Pages", "<dt>Planned hosting</dt>",
                     "Amazon S3", "CloudFront", "<dt>Planned backend</dt>", "GAP Lab", "résumé"):
            self.assertIn(text, entry)

    def test_unapproved_external_destination(self):
        self.change("experience.html", "https://github.com/valg09", "https://example.org/")
        with self.assertRaisesRegex(SiteError, "invalid destination"):
            check_site(self.root)

    def test_project_card_copy_removed(self):
        self.change("projects.html", '<div class="tile-front">', '<div class="tile-front"><p>Draft</p>')
        with self.assertRaisesRegex(SiteError, "project copy"):
            check_site(self.root)

    def test_no_demo_form(self):
        self.change("experience.html", "</main>", "<form></form></main>")
        with self.assertRaisesRegex(SiteError, "form"):
            check_site(self.root)

    def test_no_deprecated_links(self):
        self.change("index.html", 'href="projects.html"', 'href="blog.html"')
        with self.assertRaisesRegex(SiteError, "retired link"):
            check_site(self.root)

    def test_primary_pages_link_to_certifications(self):
        for name in ("index.html", "projects.html", "experience.html", "project-shortlist.html"):
            with self.subTest(name=name):
                nav = (self.root / name).read_text(encoding="utf-8").split("</nav>")[0]
                self.assertIn('href="certs.html"', nav)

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
