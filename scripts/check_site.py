"""Check the public site and optionally stage a clean release with Python 3.10+."""

import argparse
import hashlib
import re
import shutil
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
PAGES = (
    "index.html",
    "experience.html",
    "certs.html",
    "projects.html",
    "blog.html",  # Old bookmarks now lead to the homepage.
    "contact.html",  # Old contact links go straight to the homepage panel.
    "project-ai-collaboration.html",
    "project-catalogiq.html",
    "project-cloud-workshop.html",
    "project-command.html",
    "project-directory.html",
    "project-finance.html",
    "project-habitat.html",
    "project-hoops.html",
    "project-media.html",
    "project-mix-room.html",
    "project-proxmox.html",
    "project-s3-portfolio.html",
    "project-shortlist.html",
    "project-ubuntu.html",
    "project-voyage.html",
    "resume.html",  # Compatibility link for the original site.
    "404.html",  # GitHub Pages serves this for unknown paths.
)
REDIRECTS = {"resume.html": "experience.html", "blog.html": "index.html",
             "contact.html": "index.html#contact"}
# Home and the project page share the entire GAP Lab gallery.
GAP_GALLERY = ("workshop", "gap", ("practice", "analytics", "review", "exams", "session", "knowledge", "sync"))
GALLERIES = {
    "index.html": GAP_GALLERY,
    "project-cloud-workshop.html": GAP_GALLERY,
    "project-shortlist.html": ("shortlist", "shortlist", ("inbox", "position")),
}
GALLERY_FILES = tuple(sorted({f"{prefix}-{view}.jpg"
                              for _, prefix, views in GALLERIES.values() for view in views}))
IMAGES = ("profile.jpg", "aws-cloud-practitioner.png", "comptia-itf.png") + GALLERY_FILES
LAB_REQUEST = "mailto:gval0209@gmail.com?subject=GAP%20Lab%20invitation%20request"
RESUME_REQUEST = "mailto:gval0209@gmail.com?subject=Portfolio%20r%C3%A9sum%C3%A9%20request"
CREDLY = "https://www.credly.com/users/gilbson-val"
CONTACT = "mailto:gval0209@gmail.com"
TOPICS = ("Job%20opportunity", "Product%20introduction", "Project%20collaboration")
EXTERNAL_LINKS = {
    "https://github.com/valg09", "https://github.com/valg09/valg09.github.io",
    "https://medium.com/@gval0209", "https://www.linkedin.com/in/gilbson-val1/",
    CREDLY,
}

STYLES = ("style.css", "polish.css", "pages.css", "portrait.css")
PUBLIC_FILES = PAGES + STYLES + ("site.js",) + IMAGES
VERSION = "v3.4"


def asset_versions(root):
    """Use the same URL for unchanged content and a new one after an edit."""
    return {
        name: hashlib.sha256((root / name).read_bytes()).hexdigest()[:12]
        for name in STYLES + ("site.js",) + GALLERY_FILES
    }


def refresh_assets(root):
    """Refresh local CSS, JavaScript and gallery image references together."""
    versions = asset_versions(root)
    names = "|".join(re.escape(name) for name in versions)
    pattern = re.compile(rf'((?:href|src)="/?)({names})(?:\?v=[a-f0-9]+)?"')

    def replace(match):
        prefix, name = match.groups()
        return f'{prefix}{name}?v={versions[name]}"'

    for name in PAGES:
        path = root / name
        if path.is_symlink():
            raise SiteError(f"Refusing to edit linked file: {name}")
        original = path.read_text(encoding="utf-8")
        updated = pattern.sub(replace, original)
        if updated != original:
            path.write_text(updated, encoding="utf-8")


def site_path(value):
    # The 404 page can appear at any depth and therefore uses root-relative URLs.
    return unquote(value).removeprefix("/")


class SiteError(ValueError):
    """A release check found a problem in a public file."""


class Page(HTMLParser):
    def __init__(self, file, versions):
        super().__init__()
        self.versions = versions
        self.name = file.name
        self.ids = set()
        self.references = set()
        self.links = []
        self.entries = []
        self.returns = {}
        self.redirects = []
        self.policy = {}
        self.referrer = None
        self.stylesheets = set()
        self.scripts = []
        self.headings = 0
        self.cards = 0
        self.slate_cards = 0
        self.skills = 0
        self.skill_controls = 0
        self.skill_links = {}
        self.screen_controls = []
        self.screen_labels = []
        self.selected = []
        self.enlarge = []
        self.images = []
        self.captions = {}
        self.caption = None
        self.topics = []
        self.topic_emails = []
        self.contact_address = 0
        self.galleries = 0
        self.sections = []
        self.training = False
        self.project_grid_seen = False
        self.credly_links = 0
        self.bio_links = 0
        self.employers = set()
        self.card = None
        self.lab_links = 0
        self.requests = 0
        self.footers = 0
        self.summary_id = None
        self.feed(file.read_text(encoding="utf-8"))
        self.close()

    def check_policy(self):
        expected = {name: {"'none'"} for name in
                    ("default-src", "object-src", "frame-src", "connect-src", "base-uri", "form-action")}
        if self.name not in REDIRECTS:
            expected["style-src"] = {"'self'"}
        if self.name not in REDIRECTS and self.name != "404.html":
            expected["script-src"] = {"'self'"}
            expected["img-src"] = {"'self'", "data:"}
        if self.policy != expected:
            raise SiteError(f"{self.name}: check the Content Security Policy")
        if self.referrer != "same-origin":
            raise SiteError(f"{self.name}: check the referrer policy")
        specific = "portrait.css" if self.name == "index.html" else "pages.css"
        if "style-src" in expected and self.stylesheets != {"style.css", "polish.css", specific}:
            raise SiteError(f"{self.name}: missing stylesheet")
        if "script-src" in expected and self.scripts != ["site.js"]:
            raise SiteError(f"{self.name}: missing or duplicate site script")

    def fail(self, message):
        raise SiteError(f"{self.name}:{self.getpos()[0]}: {message}")

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if len(attrs) != len(fields):
            self.fail("duplicate attribute")
        if set(fields) & {"srcdoc", "srcset", "ping", "formaction"}:
            self.fail("unexpected resource or submission attribute")
        identifier = fields.get("id")
        if identifier:
            if identifier in self.ids:
                self.fail(f"duplicate ID {identifier}")
            self.ids.add(identifier)
        for key in ("aria-labelledby", "aria-describedby", "aria-controls", "for", "popovertarget"):
            self.references.update(fields.get(key, "").split())
        if tag in {"iframe", "object", "embed", "form", "style"} or "style" in fields:
            self.fail("unexpected embedded content, form or inline style")
        if tag == "footer" and fields.get("data-footer") == "signature":
            self.footers += 1
        if tag == "script" and not fields.get("src"):
            self.fail("inline script")
        if tag == "meta":
            directive = fields.get("http-equiv", "").lower()
            if fields.get("name") == "robots" and self.name not in REDIRECTS and self.name != "404.html":
                self.fail("review robots directive on public page")
            if fields.get("name") == "referrer":
                self.referrer = fields.get("content")
            if directive == "refresh":
                self.redirects.append(fields.get("content"))
            if directive == "content-security-policy":
                for item in fields.get("content", "").split(";"):
                    if not item.strip():
                        continue
                    key, *values = item.split()
                    if key in self.policy:
                        self.fail(f"duplicate CSP directive: {key}")
                    self.policy[key] = set(values)
        if tag == "h1":
            self.headings += 1
        classes = fields.get("class", "").split()
        if tag == "section":
            self.sections.append(identifier or fields.get("aria-labelledby"))
        if self.name == "certs.html" and identifier == "aws-labs":
            if tag != "section" or "lab-training" not in classes:
                self.fail("AWS training must be a static section")
            self.training = True
        if self.training and (tag in {"details", "summary", "a", "button", "input"} or
                              fields.get("role") in {"button", "link"} or "tabindex" in fields):
            self.fail("AWS training must be plain text")
        if self.name == "index.html":
            if "featured-grid" in classes:
                self.project_grid_seen = True
            if "lab-shots" in classes and (self.sections != ["gap-lab"] or
                                           not self.project_grid_seen or self.cards != 4):
                self.fail("GAP Lab needs a separate section after the featured projects")
        if tag == "details" and "skill-row" in classes:
            self.skills += 1
        if tag == "summary" and (identifier or "").startswith("skill-"):
            self.skill_controls += 1
        if tag == "a" and (self.summary_id or "").startswith("skill-"):
            self.skill_links[self.summary_id] = fields.get("href")
        if tag == "section" and "employer" in classes:
            self.employers.add(identifier)
        if self.name == "index.html":
            if {"work-panel", "work-jump", "employer", "career-role"} & set(classes):
                self.fail("work history belongs on the experience page")
        if "lab-shots" in classes:
            self.galleries += 1
        if tag == "p" and "slide-caption" in classes:
            if not identifier:
                self.fail("screenshot caption needs an ID")
            self.caption = identifier
            self.captions[identifier] = ""
        if tag == "a" and "topic-email" in classes:
            self.topic_emails.append(fields.get("href"))
        if tag == "a" and "email-fallback" in classes and fields.get("href") == CONTACT and "hidden" not in fields:
            self.contact_address += 1
        if tag == "input":
            if fields.get("type") != "radio" or fields.get("name") not in {"topic", "workshop-screen", "shortlist-screen"}:
                self.fail("unexpected input on a static site")
            value = fields.get("value")
            if fields["name"] == "topic":
                self.topics.append((value, "checked" in fields))
            else:
                group = fields["name"].removesuffix("-screen")
                if (self.name not in GALLERIES or group != GALLERIES[self.name][0] or "view-switch" not in classes or
                        identifier != f"{group}-{value}" or fields.get("aria-describedby") != f"{identifier}-note"):
                    self.fail("invalid screenshot controls")
                self.screen_controls.append(value)
                if "checked" in fields:
                    self.selected.append(value)
        if tag == "label" and fields.get("for", "").startswith(("workshop-", "shortlist-")):
            self.screen_labels.append(fields["for"])
        if tag == "article" and "project-card" in classes:
            self.cards += 1
            self.slate_cards += "project-card--slate" in classes
            self.card = Counter()
            if "project-card--overview" not in classes:
                self.fail("project card without overview")
        if self.card is not None:
            if tag == "p":
                self.fail("unexpected project copy")
            if tag in {"button", "input"} or (tag == "a" and "tile-overview" not in classes):
                self.fail("unexpected project card control")
            if tag == "div" and "tile-front" in classes:
                self.card["front"] += 1
            if tag == "details" and "tile-disclosure" in classes:
                if fields.get("name") != "portfolio-project" or "open" in fields:
                    self.fail("project cards must share one closed disclosure group")
                self.card["details"] += 1
            if tag == "summary" and "tile-toggle" in classes and identifier:
                self.card["toggle"] += 1
            if tag == "div" and "tile-back" in classes and self.summary_id:
                self.card["back"] += 1
            if tag == "a" and "tile-overview" in classes and "data-project-entry" in fields and self.summary_id:
                self.card["overview"] += 1
        if tag == "summary":
            self.summary_id = identifier
        if tag == "a":
            self.check_link(fields, identifier)
        if any(name.startswith("on") for name in fields):
            self.fail("inline event handler")
        if tag in {"link", "img", "script"}:
            src = fields.get("href" if tag == "link" else "src", "")
            if fields.get("rel") == "icon" and src.startswith("data:image/svg+xml;base64,"):
                return
            if not self.policy:
                self.fail("place the CSP before page assets")
            if self.name == "404.html" and not src.startswith("/"):
                self.fail("error page assets must be root-relative")
            allowed = {"link": STYLES, "script": ("site.js",), "img": IMAGES}
            local = src.removeprefix("/")
            asset = local.partition("?")[0]
            if asset not in allowed[tag]:
                self.fail(f"asset missing from release: {src!r}")
            if asset in self.versions:
                if local != f"{asset}?v={self.versions[asset]}":
                    self.fail(f"stale asset version for {asset}, run scripts/check_site.py --refresh-assets")
            elif local != asset:
                self.fail("unexpected asset query")
            if tag == "link" and fields.get("rel") == "stylesheet":
                self.stylesheets.add(asset)
            if tag == "script":
                self.scripts.append(asset)
            if tag == "img" and not fields.get("alt"):
                self.fail("missing portrait description or image alternative")
            if tag == "img" and asset in GALLERY_FILES:
                if self.name not in GALLERIES or not asset.startswith(GALLERIES[self.name][1] + "-"):
                    self.fail("unexpected project screenshot")
                self.images.append(asset)

    def handle_data(self, data):
        if self.caption:
            self.captions[self.caption] += data

    def handle_endtag(self, tag):
        if tag == "section":
            if not self.sections:
                self.fail("unexpected section closing tag")
            if self.sections.pop() == "aws-labs":
                self.training = False
        if tag == "p":
            self.caption = None
        if tag == "details":
            self.summary_id = None
        if tag == "article" and self.card is not None:
            expected = Counter(front=1, details=1, toggle=1, back=1, overview=1)
            if self.card != expected:
                self.fail("check both faces, disclosure and overview for this project card")
            self.card = None

    def check_link(self, fields, identifier):
        href = fields.get("href", "")
        url = urlsplit(href)
        if fields.get("target") == "_blank":
            if not {"noopener", "noreferrer"} <= set(fields.get("rel", "").split()):
                self.fail(f"missing protection for a new tab: {href}")
        if href in EXTERNAL_LINKS:
            self.credly_links += href == CREDLY
            return
        if href.startswith(LAB_REQUEST + "&body=") and href.count("&") == 1:
            self.lab_links += 1
            return
        if href.startswith(RESUME_REQUEST + "&body=") and href.count("&") == 1:
            self.requests += 1
            return
        if href == CONTACT or href in {CONTACT + "?subject=" + topic for topic in TOPICS}:
            return
        if self.name in GALLERIES and url.path in GALLERY_FILES and "enlarge" in fields.get("class", "").split():
            if href != f"{url.path}?v={self.versions[url.path]}":
                self.fail("check screenshot enlargement links")
            self.enlarge.append(url.path)
            return
        if url.scheme or url.netloc or url.query or href.strip() in {"", "#"} or href.startswith("//"):
            self.fail(f"invalid destination: {href!r}")
        if self.name == "404.html" and not href.startswith("/"):
            self.fail("error page links must be root-relative")
        dest = (site_path(url.path) or self.name, unquote(url.fragment))
        self.links.append(dest)
        if dest[0] in REDIRECTS:
            self.fail("use a current page instead of a retired link")
        if "data-project-entry" in fields or "data-bio-project" in fields:
            self.bio_links += "data-bio-project" in fields
            self.entries.append((dest, self.summary_id or identifier))
        if "data-project-return" in fields:
            marker = "via-" + fields["data-project-return"]
            if marker in self.returns:
                self.fail(f"duplicate return link for {marker}")
            self.returns[marker] = dest


def check_gallery(page):
    group, prefix, views = GALLERIES[page.name]
    files = [f"{prefix}-{view}.jpg" for view in views]
    labels = [f"{group}-{view}" for view in views]
    if (page.screen_controls != list(views) or page.screen_labels != labels or "lab-zoom" not in page.ids):
        raise SiteError(f"{page.name}: check screenshot controls and labels")
    if len(page.selected) != 1 or page.images != files + [f"{prefix}-{page.selected[0]}.jpg"]:
        raise SiteError(f"{page.name}: selected screenshot must match the visible figure and zoom image")
    if page.enlarge != files:
        raise SiteError(f"{page.name}: check screenshot enlargement links")
    if list(page.captions) != [f"{label}-note" for label in labels] or not all(
            caption.strip() for caption in page.captions.values()):
        raise SiteError(f"{page.name}: each screenshot needs a caption")


def check_site(root):
    for name in PUBLIC_FILES:
        file = root / name
        if file.is_symlink() or not file.is_file() or not file.stat().st_size:
            raise SiteError(f"Missing, empty or linked file: {name}")
        if name not in IMAGES:
            source = file.read_text(encoding="utf-8")
            if re.search(r"homepage-review|review-data\.js|review-preview|private feedback|"
                         r"chatgpt\.site|BEGIN [A-Z ]*PRIVATE KEY|(?:AKIA|ASIA)[A-Z0-9]{16}|"
                         r"gh[pousr]_[a-zA-Z0-9]{36}|github_pat_[a-zA-Z0-9_]{22,}", source, re.I):
                raise SiteError(f"{name}: private material or possible credential")
            if name in STYLES and re.search(r"@import\b|url\s*\(", source, re.I):
                raise SiteError(f"{name}: unexpected CSS resource")
    versions = asset_versions(root)
    pages = {name: Page(root / name, versions) for name in PAGES}
    for name in PAGES:
        if name in REDIRECTS or name == "404.html":
            continue
        source = (root / name).read_text(encoding="utf-8")
        if re.search(r"private preview|preview request|compare designs|fill sample|currently building|"
                     r"via-writing|via-story|review-only|overview-lead|overview-note|site-story-section|"
                     r"request-dialog|chatgpt\.site|blog\.html|reading-pair|coming up|>Writing<", source, re.I):
            raise SiteError(f"{name}: review or retired content")
        if name in GALLERIES and re.search(r"sample\s+data", source, re.I):
            raise SiteError(f"{name}: remove the sample data label")
        if source.count(f"</span> {VERSION}</span>") != 1:
            raise SiteError(f"{name}: expected release version {VERSION}")
        if pages[name].footers != 1 or pages[name].requests != (2 if name == "index.html" else 1):
            raise SiteError(f"{name}: check shared footer and email request links")
        if pages[name].credly_links != int(name == "certs.html"):
            raise SiteError(f"{name}: keep one Credly profile link on Certifications")
        menu = re.search(r"<nav\b[^>]*>(.*?)</nav>", source, re.S)
        link = (r'<span\b[^>]*aria-current="page"[^>]*>Certifications</span>'
                if name == "certs.html" else r'<a\b[^>]*href="certs.html"[^>]*>Certifications</a>')
        if not menu or not re.search(link, menu[1]):
            raise SiteError(f"{name}: use the full Certifications label in the main menu")
        target = "#contact" if name == "index.html" else "index.html#contact"
        if f'<a href="{target}">Contact</a>' not in menu[1]:
            raise SiteError(f"{name}: Contact must go directly to the homepage panel")
    catalog = pages["projects.html"]
    if (catalog.cards, catalog.slate_cards, len(catalog.entries)) != (15, 9, 15):
        raise SiteError("Expected 15 projects with overviews, including 9 slate cards")
    destinations = {target for (target, _), _ in catalog.entries}
    if destinations != {name for name in PAGES if name.startswith("project-")}:
        raise SiteError("Expected a distinct overview for each project")
    home = pages["index.html"]
    if (home.topics != [("hiring", True), ("products", False), ("collaboration", False)] or
            home.topic_emails != [CONTACT + "?subject=" + topic for topic in TOPICS] or home.contact_address != 1):
        raise SiteError("Check contact choices, email subjects and visible address")
    if (home.cards, home.slate_cards, len(home.entries), home.bio_links) != (4, 1, 6, 1):
        raise SiteError("Expected four project cards, one featured gallery and one About link")
    if (home.skills, home.skill_controls, len(home.skill_links)) != (5, 5, 5):
        raise SiteError("Expected five interactive skills with examples")
    for target in home.skill_links.values():
        if not target or not target.startswith(("experience.html#", "certs.html#")):
            raise SiteError("Each skill must link to a role or training example")
    if (("project-cloud-workshop.html", "via-certs"), "open-cloud-workshop") not in pages["certs.html"].entries:
        raise SiteError("Certifications must link to the GAP Lab overview")
    for name, page in pages.items():
        if page.galleries != int(name in GALLERIES):
            raise SiteError(f"{name}: unexpected gallery count")
        if page.lab_links != int(name == "project-cloud-workshop.html"):
            raise SiteError(f"{name}: check GAP Lab invitation link")
    entries = [dest for page in pages.values() for dest, _ in page.entries]
    return_points = {(name, marker) for name, page in pages.items() for marker in page.returns}
    if set(entries) != return_points or len(entries) != len(return_points):
        raise SiteError("Project entries must have one matching return path each")
    for name, page in pages.items():
        expected = [f"0; url={REDIRECTS[name]}"] if name in REDIRECTS else []
        if page.redirects != expected:
            raise SiteError(f"{name}: unexpected or missing redirect")
        if name in REDIRECTS:
            dest = urlsplit(REDIRECTS[name])
            if page.links != [(dest.path, dest.fragment)]:
                raise SiteError(f"{name}: fallback link must match redirect")
        if name not in REDIRECTS and page.headings != 1:
            raise SiteError(f"{name}: expected exactly one main heading")
        page.check_policy()
        missing = page.references - page.ids
        if missing:
            raise SiteError(f"{name}: missing label or description: {sorted(missing)}")
        for target, fragment in page.links:
            if target not in pages or (fragment and fragment not in pages[target].ids):
                raise SiteError(f"{name}: broken link to {target}#{fragment}")
        for (target, marker), origin in page.entries:
            if not origin or pages[target].returns.get(marker) != (name, origin):
                raise SiteError(f"{name}: wrong return path from {target}#{marker}")
    if pages["experience.html"].employers != {"upwork", "tcnj", "citigroup", "magnet", "sepal-ai"}:
        raise SiteError("Missing or unexpected employer on Experience")
    if ("experience.html", "") not in home.links:
        raise SiteError("Experience must remain accessible from Home")
    for name in GALLERIES:
        check_gallery(pages[name])
    workshop = pages["project-cloud-workshop.html"]
    if home.captions != workshop.captions or home.selected != workshop.selected:
        raise SiteError("GAP Lab captions and starting image must match on both pages")
    if home.skill_links.get("skill-aws") != "certs.html#aws-labs" or "training-title" not in pages["certs.html"].ids:
        raise SiteError("AWS training must link to the text on Certifications")
    reached = {"index.html"}
    pending = ["index.html"]
    while pending:
        for target, _ in pages[pending.pop()].links:
            if target not in reached:
                pending.append(target)
                reached.add(target)
    unreachable = set(PAGES) - reached - set(REDIRECTS) - {"404.html"}
    if unreachable:
        raise SiteError(f"Pages unreachable from home: {sorted(unreachable)}")
    return sum(len(p.links) for p in pages.values()), len(entries)


def stage(root, output):
    """Publish exactly the verified files. Never mix a build with an existing directory."""
    if output.exists() or output.is_symlink():
        raise SiteError(f"Choose a fresh output directory: {output}")
    check_site(root)
    with TemporaryDirectory(dir=output.parent) as directory:
        staged = Path(directory)
        for name in PUBLIC_FILES:
            shutil.copyfile(root / name, staged / name, follow_symlinks=False)
        counts = check_site(staged)
        staged.rename(output)
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="New directory for the verified site")
    parser.add_argument("--refresh-assets", action="store_true",
                        help="Update stylesheet, script and gallery image versions before validation")
    args = parser.parse_args()
    try:
        if args.refresh_assets:
            refresh_assets(ROOT)
        links, entries = stage(ROOT, args.output) if args.output else check_site(ROOT)
    except (OSError, ValueError) as error:
        sys.exit(f"Site check failed: {error}")
    print(f"Checked {links} internal links, {entries} project return paths and {len(PUBLIC_FILES)} public files.")
