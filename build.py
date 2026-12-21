#!/usr/bin/env python3
"""Build the website into _site/. Usage: python build.py"""
import json
import re
import shutil
import sys
from datetime import date
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, Undefined
from markupsafe import Markup, escape

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "scripts"))
import content  # noqa: E402

OUT = ROOT / "_site"
ME = "Yamada, Tetsuya"
MONTHS = "January February March April May June July August September October November December".split()
REDIRECTS = {"japanese": "/ja/", "profile": "/cv/", "contacts": "/#contact"}


def pretty_date(value, lang):
    parts = [int(p) for p in str(value).split("-")]
    if lang == "ja":
        return "".join(f"{p}{u}" for p, u in zip(parts, "年月日"))
    if len(parts) == 3:
        return f"{parts[2]} {MONTHS[parts[1] - 1]} {parts[0]}"
    return f"{MONTHS[parts[1] - 1]} {parts[0]}" if len(parts) == 2 else str(parts[0])


def authors_html(paper):
    out = []
    for a in paper["authors"]:
        family, initials = content.short_name(a["name"])
        marks = ("*" if a.get("cofirst") else "") + ("†" if a.get("corresponding") else "")
        text = escape(f"{family} {initials}".strip()) + (Markup("<sup>%s</sup>") % marks if marks else "")
        out.append(Markup("<b>%s</b>") % text if a["name"] == ME else text)
    return out


def icon(name):
    svg = (ROOT / "assets/img/key" / f"{name}.svg").read_text(encoding="utf-8")
    return Markup(svg.strip().replace("<svg ", '<svg aria-hidden="true" focusable="false" ', 1))


def shape(name):
    svg = (ROOT / "assets/img/key" / f"{name}.svg").read_text(encoding="utf-8")
    return Markup(re.sub(r"</?svg[^>]*>", "", svg).strip())


def figure(name, x, y, height, right=False):
    """A silhouette drawn inside another drawing: `height` tall with its top at `y`,
    starting at `x` (or ending there, with right=True)."""
    svg = (ROOT / "assets/img/key" / f"{name}.svg").read_text(encoding="utf-8")
    box = [float(v) for v in re.search(r'viewBox="([^"]+)"', svg)[1].split()]
    width = height * box[2] / box[3]
    x = x - width if right else x
    return Markup(svg.strip().replace(
        "<svg ", f'<svg aria-hidden="true" x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="{height:.1f}" ', 1))


def new_tab(page, site):
    """Links to other websites open in a new tab."""
    def fix(m):
        tag = m.group(0)
        href = re.search(r'href="([^"]*)"', tag)
        if not href or not re.match(r"https?://", href[1]) or href[1].startswith(site) or "target=" in tag:
            return tag
        if 'rel="' in tag:
            tag = re.sub(r'rel="([^"]*)"', lambda r: f'rel="{r[1]} noopener"', tag, count=1)
        else:
            tag = tag[:-1] + ' rel="noopener">'
        return tag[:-1] + ' target="_blank">'
    return re.sub(r"<a\s[^>]*>", fix, page)


def person(data, lang):
    p = data["profile"]
    other = "ja" if lang == "en" else "en"
    return {
        "@type": "Person", "@id": p["site_url"] + "/#person", "name": p["name"][lang],
        "alternateName": [p["name"][other], "山田哲矢"], "givenName": "Tetsuya", "familyName": "Yamada",
        "jobTitle": p["role"][lang], "url": p["site_url"] + "/", "image": p["site_url"] + "/assets/img/portrait.jpg",
        "affiliation": {"@type": "Organization", "name": p["affiliation"][lang], "url": "https://www.zmbh.uni-heidelberg.de/"},
        "alumniOf": {"@type": "CollegeOrUniversity", "name": data["education"][-1]["institution"][lang]},
        "knowsAbout": ["Human evolution", "Evolutionary genomics", "Gene regulation", "Cis-regulatory elements", "Deep learning"],
        "sameAs": [f"https://orcid.org/{p['orcid']}", f"https://scholar.google.com/citations?user={p['scholar']}",
                   f"https://researchmap.jp/{p['researchmap']}", f"https://github.com/{p['github']}",
                   f"https://bsky.app/profile/{p['bluesky']}", f"https://www.linkedin.com/in/{p['linkedin']}"],
    }


def paper_ld(paper, data, lang):
    return {
        "@type": "ScholarlyArticle", "headline": paper["title"], "name": paper["title"],
        "author": [{"@id": data["profile"]["site_url"] + "/#person", "@type": "Person", "name": "Tetsuya Yamada"}
                   if a["name"] == ME else {"@type": "Person", "name": " ".join(reversed([x.strip() for x in a["name"].split(",", 1)]))}
                   for a in paper["authors"]],
        "datePublished": str(paper["date"]), "isPartOf": {"@type": "Periodical", "name": paper["journal"]},
        "identifier": {"@type": "PropertyValue", "propertyID": "DOI", "value": paper["doi"]},
        "sameAs": "https://doi.org/" + paper["doi"], "url": "https://doi.org/" + paper["doi"],
    }


def main():
    try:
        data = content.load()
    except content.DataError as error:
        sys.exit(f"The site was not built. Please fix:\n{error}")
    ui = data["ui"]
    shutil.rmtree(OUT, ignore_errors=True)
    shutil.copytree(ROOT / "assets", OUT / "assets")
    shutil.copytree(ROOT / "static", OUT, dirs_exist_ok=True)
    pdf = ROOT / "build" / "cv.pdf"
    if pdf.exists():
        shutil.copy(pdf, OUT / "cv.pdf")

    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=True,
                      undefined=Undefined, trim_blocks=True, lstrip_blocks=True)
    env.globals.update(icon=icon, shape=shape, figure=figure, authors=authors_html, pretty_date=pretty_date, year=date.today().year)
    animations = {p.stem for p in (ROOT / "templates/animations").glob("*.svg")}
    thumbs = {p.stem for p in (ROOT / "templates/thumbs").glob("*.svg")}
    main_papers = [p for p in data["publications"] if p["group"] == "main"]
    others = [p for p in data["publications"] if p["group"] == "other"]
    site = data["profile"]["site_url"]
    css_version = str(int(max(p.stat().st_mtime for p in (ROOT / "assets").rglob("*.*"))))
    sitemap = []

    def write(route, template, lang, title, description, ld, **extra):
        prefix = "/ja" if lang == "ja" else ""
        path = f"{prefix}/{route}/" if route else f"{prefix}/"
        page = env.get_template(template).render(
            data=data, p=data["profile"], lang=lang, ui={k: v[lang] for k, v in ui.items()}, prefix=prefix,
            route=route, path=path, site=site, title=title, description=description, version=css_version,
            alternates={"en": f"/{route}/" if route else "/", "ja": f"/ja/{route}/" if route else "/ja/"},
            ld=Markup(json.dumps({"@context": "https://schema.org", "@graph": ld}, ensure_ascii=False).replace("</", "<\\/")),
            main_papers=main_papers, others=others, by_id={x["id"]: x for x in data["publications"]},
            animations=animations, thumbs=thumbs, has_pdf=pdf.exists(), **extra)
        target = OUT / path.strip("/") / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(new_tab(page, site), encoding="utf-8")
        if route != "privacy":
            sitemap.append(path)

    for lang in content.LANGS:
        u = {k: v[lang] for k, v in ui.items()}
        me = person(data, lang)
        write("", "home.html", lang, u["title_home"], u["desc_home"],
              [{"@type": "ProfilePage", "url": site + ("/ja/" if lang == "ja" else "/"), "inLanguage": lang, "mainEntity": {"@id": me["@id"]}}, me])
        write("research", "research.html", lang, u["title_research"], u["desc_research"], [me])
        write("publications", "publications.html", lang, u["title_publications"], u["desc_publications"],
              [me] + [paper_ld(x, data, lang) for x in data["publications"]])
        write("cv", "cv.html", lang, u["title_cv"], u["desc_cv"], [me])
        write("privacy", "privacy.html", lang, u["title_privacy"], u["desc_privacy"], [])
        for paper in main_papers:
            if paper.get("summary"):
                summary = paper["summary"][lang]
                cut = 155 if lang == "en" else 90
                desc = summary if len(summary) <= cut else summary[:cut].rsplit(" " if lang == "en" else "、", 1)[0] + "…"
                write(f"papers/{paper['id']}", "paper.html", lang, f"{paper['short'][lang]} – {data['profile']['name'][lang]}",
                      desc, [paper_ld(paper, data, lang), me], paper=paper)

    for old, new in REDIRECTS.items():
        (OUT / old).mkdir(exist_ok=True)
        (OUT / old / "index.html").write_text(
            f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Moved</title><link rel="canonical" href="{site}{new}">'
            f'<meta http-equiv="refresh" content="0; url={new}"></head><body><a href="{new}">This page has moved</a></body></html>\n', encoding="utf-8")
    (OUT / "404.html").write_text(env.get_template("404.html").render(version=css_version), encoding="utf-8")
    urls = "".join(
        f"<url><loc>{site}{x}</loc>" + "".join(
            f'<xhtml:link rel="alternate" hreflang="{l}" href="{site}{h}"/>'
            for l, h in (("en", x.replace("/ja/", "/", 1) if x.startswith("/ja/") else x), ("ja", x if x.startswith("/ja/") else "/ja" + x)))
        + "</url>\n" for x in sitemap)
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        f'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n{urls}</urlset>\n', encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {site}/sitemap.xml\n")
    (OUT / ".nojekyll").touch()
    print(f"Built {len(sitemap)} pages, {len(data['publications'])} papers, {len(data['presentations'])} presentations"
          + ("" if pdf.exists() else " (no CV PDF yet)"))


if __name__ == "__main__":
    main()
