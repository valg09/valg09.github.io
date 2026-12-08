#!/usr/bin/env python3
"""Build a portable, dependency-free static portfolio from explicitly public data."""
from __future__ import annotations

import argparse
import html
import json
import re
import shutil
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
STATUSES = {"In progress", "Planned", "Completed", "On hold"}

def esc(value: object) -> str:
    return html.escape(str(value), quote=True)

def safe_url(value: str) -> str:
    """Only allow secure, absolute web links; never interpolate a raw user URL."""
    if not isinstance(value, str) or any(ord(c) < 32 for c in value):
        raise ValueError("Link must be a printable HTTPS URL")
    parts = urlsplit(value)
    if parts.scheme != "https" or not parts.hostname or parts.username or parts.password or "\\" in value:
        raise ValueError("Only HTTPS links without credentials are supported")
    return esc(value)

def validate_projects(raw: object) -> list[dict]:
    if not isinstance(raw, dict) or set(raw) != {"projects"} or not isinstance(raw["projects"], list):
        raise ValueError("projects.json must contain an array named projects")
    seen = set()
    for item in raw["projects"]:
        if not isinstance(item, dict):
            raise ValueError("Each project must be an object")
        for key in ("title", "status", "summary"):
            if not isinstance(item.get(key), str) or not item[key].strip():
                raise ValueError(f"Every project needs a non-empty {key}")
        if item["title"].casefold() in seen:
            raise ValueError("Project titles must be unique")
        seen.add(item["title"].casefold())
        if item["status"] not in STATUSES:
            raise ValueError(f"Invalid project status: {item['status']}")
        if not isinstance(item.get("tools", []), list) or not all(isinstance(t, str) and t.strip() for t in item.get("tools", [])):
            raise ValueError("Project tools must be a list of nonempty strings")
        if "url" in item and item["url"]:
            safe_url(item["url"])
    return raw["projects"]

def page_shell(title: str, description: str, active: str, body: str, profile: dict) -> str:
    links = [("Home", "index.html"), ("Resume", "resume.html"), ("Projects", "projects.html"), ("Writing", "blog.html")]
    nav = "".join(f'<a href="{url}"' + (' aria-current="page"' if label == active else '') + f'>{label}</a>' for label, url in links)
    name = esc(profile["name"])
    linkedin, github, medium = (safe_url(profile[k]) for k in ("linkedin", "github", "medium"))
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} | {name}</title><meta name="description" content="{esc(description)}"><link rel="stylesheet" href="style.css"></head>
<body><a class="skip" href="#main">Skip to content</a>
<header class="site-header"><div class="wrap header-inner"><a class="logo" href="index.html" aria-label="{name} home"><span class="logo-mark" aria-hidden="true">GV</span><span class="logo-name">{name}</span></a><nav class="nav" aria-label="Main navigation">{nav}</nav></div></header>
<main id="main">{body}</main>
<footer class="footer"><div class="wrap footer-inner"><p>© 2026 {name} · Built with care.</p><div class="footer-links"><a href="{linkedin}" rel="noopener noreferrer">LinkedIn</a><a href="{github}" rel="noopener noreferrer">GitHub</a><a href="{medium}" rel="noopener noreferrer">Medium</a><a href="mailto:{esc(profile['email'])}">Email</a></div></div></footer></body></html>'''

def home(profile: dict, projects: list[dict]) -> str:
    skills = ''.join(f'<article class="skill-card"><h3>{esc(s["name"])}</h3><p>{esc(s["items"])}</p></article>' for s in profile["skills"])
    certs = ''.join(f'<span class="cert">{esc(c["name"])}</span>' for c in profile["certifications"])
    project_copy = "Explore the work, the lessons, and the progress behind my projects." if projects else "A closer look at the work and lessons behind my projects."
    return f'''<section class="hero"><div class="wrap hero-grid"><div>
      <p class="eyebrow">IT support · cloud · infrastructure</p><h1>{esc(profile['name'])}</h1><p class="hero-title">{esc(profile['title'])}</p>
      <p class="hero-description">{esc(profile['intro'])}</p><div class="actions"><a class="button primary" href="resume.html">View my experience</a><a class="button secondary" href="projects.html">Explore projects</a></div></div>
      <div class="hero-art"><div class="photo-frame"><img class="hero-photo" src="profile.jpg" alt="Portrait of Gilbson Val" width="2048" height="2048"></div><div class="photo-note">Based in New Jersey<span>Open to opportunities</span></div></div></div></section>
      <div class="strip"><div class="wrap strip-inner"><span class="strip-label">Areas of focus</span><div class="strip-items"><span>Cloud operations</span><span>Technical support</span><span>Systems &amp; networking</span></div></div></div>
      <section class="section"><div class="wrap about-grid"><div class="about-copy"><p class="eyebrow">The background</p><h2>People, systems, and practical solutions.</h2><p>{esc(profile['summary'])}</p><p>{esc(profile['about'])}</p><a class="text-link" href="resume.html">Read the full experience</a></div>
      <div class="evidence-grid"><div class="evidence"><strong>1,120</strong><span>approximately Tier 1/2 tickets resolved at TCNJ</span></div><div class="evidence"><strong>90+</strong><span>countries included in system data-flow mapping</span></div><div class="evidence"><strong>30%</strong><span>reduction in executive reporting turnaround time</span></div><div class="evidence"><strong>118</strong><span>team-delivered tasks during AI research work</span></div></div></div></section>
      <section class="section section-alt"><div class="wrap"><div class="section-head"><div><p class="eyebrow">Capabilities</p><h2>What I work with.</h2></div><p>Support, infrastructure, and cloud skills grounded in hands-on work and ongoing learning.</p></div><div class="skill-grid">{skills}</div><div class="cert-row">{certs}</div></div></section>
      <section class="section"><div class="wrap"><div class="cta-panel"><div><p class="eyebrow">Projects &amp; progress</p><h2>See what I'm working on.</h2><p>{project_copy}</p></div><a class="button primary" href="projects.html">View projects</a></div></div></section>'''

def resume(profile: dict) -> str:
    skills = ''.join(f'<div class="resume-skill"><strong>{esc(s["name"])}</strong><span>{esc(s["items"])}</span></div>' for s in profile["skills"])
    certs = ''.join(f'<li><strong>{esc(c["name"])}</strong> — {esc(c["status"])}</li>' for c in profile["certifications"])
    jobs=[]
    for job in profile["experience"]:
        bullets=''.join(f'<li>{esc(item)}</li>' for item in job["bullets"])
        jobs.append(f'<article class="job"><div class="job-line"><h3>{esc(job["company"])}</h3><span class="meta">{esc(job["dates"])}</span></div><p class="role">{esc(job["role"])} · {esc(job["location"])}</p><ul>{bullets}</ul></article>')
    education=[]
    for edu in profile["education"]:
        education.append(f'<article class="job"><div class="job-line"><h3>{esc(edu["institution"])}</h3><span class="meta">{esc(edu["dates"])}</span></div><p class="role">{esc(edu["program"])}</p><p>{esc(edu["detail"])}</p></article>')
    return f'''<div class="page-head"><div class="wrap"><p class="eyebrow">Experience &amp; skills</p><h1>Resume</h1><p>A closer look at my experience in enterprise technology, user support, and cloud.</p></div></div>
    <div class="page-content"><div class="wrap resume-layout"><aside class="resume-aside" aria-label="Resume navigation"><nav><a href="#summary">Summary</a><a href="#skills">Skills</a><a href="#certifications">Certifications</a><a href="#experience">Experience</a><a href="#education">Education</a></nav><div class="contact-links"><a href="mailto:{esc(profile['email'])}">{esc(profile['email'])}</a><a href="tel:{esc(re.sub(r'[^+0-9]', '', profile['phone']))}">{esc(profile['phone'])}</a><a href="{safe_url(profile['linkedin'])}">LinkedIn</a><a href="{safe_url(profile['github'])}">GitHub</a></div></aside>
    <div class="resume-body"><div class="print-header"><h1>{esc(profile['name'])}</h1><p>{esc(profile['location'])} | {esc(profile['email'])} | {esc(profile['phone'])}<br>{safe_url(profile['linkedin'])} | {safe_url(profile['github'])}</p></div>
    <section class="resume-section" id="summary"><h2>Professional summary</h2><p>{esc(profile['summary'])}</p></section>
    <section class="resume-section" id="skills"><h2>Technical skills</h2><div class="resume-skills">{skills}</div></section>
    <section class="resume-section" id="certifications"><h2>Certifications</h2><ul>{certs}</ul></section>
    <section class="resume-section" id="experience"><h2>Professional experience</h2>{''.join(jobs)}</section>
    <section class="resume-section" id="education"><h2>Education</h2>{''.join(education)}</section></div></div></div>'''

def projects_page(projects: list[dict]) -> str:
    if not projects:
        content='<div class="empty"><h2>Project write-ups are on the way.</h2><p>Check back for updates on my projects and labs.</p></div>'
    else:
        cards=[]
        for p in projects:
            tools=''.join(f'<span class="chip">{esc(t)}</span>' for t in p.get('tools',[]))
            link=f'<a class="text-link" href="{safe_url(p["url"])}" rel="noopener noreferrer">Explore project</a>' if p.get('url') else ''
            cards.append(f'<article class="project-item"><div class="project-meta"><span class="badge">{esc(p["status"])}</span>{tools}</div><h2>{esc(p["title"])}</h2><p>{esc(p["summary"])}</p>{link}</article>')
        content='<div class="projects-list">'+''.join(cards)+'</div>'
    return f'<div class="page-head"><div class="wrap"><p class="eyebrow">Projects &amp; labs</p><h1>Learning by building.</h1><p>A collection of projects and the progress behind them.</p></div></div><section class="page-content"><div class="wrap">{content}</div></section>'

def blog(profile: dict) -> str:
    return f'''<div class="page-head"><div class="wrap"><p class="eyebrow">Notes &amp; writing</p><h1>Writing</h1><p>Thoughts and learning notes on cloud, technology, and career development.</p></div></div><section class="page-content"><div class="wrap"><article class="writing-card"><p class="eyebrow">Find me on Medium</p><h2>Learning in public.</h2><p>Visit my Medium profile for writing and updates.</p><a class="button primary" href="{safe_url(profile['medium'])}" rel="noopener noreferrer">Visit Medium</a></article></div></section>'''

def build(output: Path) -> None:
    profile = json.loads((ROOT / 'data/profile.json').read_text(encoding='utf-8'))
    projects = validate_projects(json.loads((ROOT / 'data/projects.json').read_text(encoding='utf-8')))
    output.mkdir(parents=True, exist_ok=True)
    pages = {
      'index.html': page_shell('Home', profile['summary'], 'Home', home(profile, projects), profile),
      'resume.html': page_shell('Resume', 'Professional experience, certifications, education, and technical skills.', 'Resume', resume(profile), profile),
      'projects.html': page_shell('Projects', 'Projects and learning in technology.', 'Projects', projects_page(projects), profile),
      'blog.html': page_shell('Writing', 'Writing and learning notes.', 'Writing', blog(profile), profile),
    }
    for filename, content in pages.items():
        (output / filename).write_text(content+'\n', encoding='utf-8')
    for source, name in [(ROOT/'src/style.css','style.css'),(ROOT/'profile.jpg','profile.jpg')]:
        dest=output/name
        if source.resolve()!=dest.resolve(): shutil.copy2(source,dest)
    print(f'Built {len(pages)} pages in {output.resolve()}')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT/'dist', help='output directory (default: dist)')
    args=parser.parse_args()
    build(args.output)
