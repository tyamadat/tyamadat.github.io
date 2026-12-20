"""Load and check the files in data/. Every problem is reported in plain language."""
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
LANGS = ("en", "ja")
TALK_TYPES = ("invited", "short", "seminar", "poster")
PAPER_TYPES = ("article", "preprint", "chapter")
LAYERS = ("genome", "chromatin", "expression", "celltype", "phenotype")
DATE = re.compile(r"\d{4}(-(0[1-9]|1[0-2])(-(0[1-9]|[12]\d|3[01]))?)?")


class DataError(Exception):
    pass


class Checker:
    def __init__(self):
        self.problems = []

    def fail(self, where, message):
        self.problems.append(f"{where}: {message}")

    def need(self, where, item, *fields):
        for field in fields:
            if item.get(field) in (None, "", [], {}):
                self.fail(where, f"'{field}' is missing")

    def bilingual(self, where, item, *fields):
        for field in fields:
            value = item.get(field)
            if not isinstance(value, dict) or not value.get("en"):
                self.fail(where, f"'{field}' needs English text")
            elif not value.get("ja"):
                value["ja"] = value["en"]

    def date(self, where, value, optional=False):
        if optional and not value:
            return
        if not DATE.fullmatch(str(value or "")):
            self.fail(where, f"date '{value}' must look like 2026, 2026-12 or 2026-12-03")

    def url(self, where, value):
        if value and not re.match(r"https?://\S+$", str(value)):
            self.fail(where, f"link '{value}' must start with https://")


def load():
    data = {}
    for path in sorted(DATA.glob("*.yml")):
        try:
            data[path.stem] = yaml.safe_load(path.read_text(encoding="utf-8")) or []
        except yaml.YAMLError as error:
            raise DataError(f"{path.name} cannot be read: {error}") from None
    check(data)
    data["publications"].sort(key=lambda p: str(p["date"]), reverse=True)
    data["presentations"].sort(key=lambda p: str(p["date"]), reverse=True)
    return data


def check(data):
    c = Checker()
    for name in ("profile", "research", "publications", "presentations", "awards", "education",
                 "teaching", "mentoring", "service", "skills", "books"):
        if name not in data:
            raise DataError(f"data/{name}.yml is missing")

    c.bilingual("profile", data["profile"], "name", "role", "affiliation", "address", "headline", "statement")
    c.need("profile", data["profile"], "site_url", "email", "orcid")

    dois, ids = {}, set()
    for i, paper in enumerate(data["publications"], 1):
        where = f"publications, entry {i} ({str(paper.get('title', 'no title'))[:50]})"
        c.need(where, paper, "id", "group", "title", "authors", "journal", "date", "type", "doi")
        c.date(where, paper.get("date"))
        doi = str(paper.get("doi", "")).lower()
        if doi in dois:
            c.fail(where, f"DOI {doi} is already used by entry {dois[doi]}")
        dois[doi] = i
        if paper.get("id") in ids:
            c.fail(where, f"id '{paper['id']}' is used twice")
        ids.add(paper.get("id"))
        if not re.fullmatch(r"[a-z0-9-]+", str(paper.get("id", ""))):
            c.fail(where, "id may only contain a-z, 0-9 and hyphens")
        if not re.fullmatch(r"10\.\d{4,9}/\S+", doi):
            c.fail(where, f"'{doi}' is not a DOI")
        if paper.get("type") not in PAPER_TYPES:
            c.fail(where, f"type must be one of {', '.join(PAPER_TYPES)}")
        if paper.get("group") not in ("main", "other"):
            c.fail(where, "group must be 'main' or 'other'")
        for layer in paper.get("layers") or []:
            if layer not in LAYERS:
                c.fail(where, f"unknown layer '{layer}'")
        for author in paper.get("authors") or []:
            c.need(where, author, "name")
        for field in ("code", "app"):
            c.url(where, paper.get(field))
        c.url(where, (paper.get("press") or {}).get("url"))
        for field in ("short", "summary", "figure_note"):
            if paper.get(field):
                c.bilingual(where, paper, field)

    for i, talk in enumerate(data["presentations"], 1):
        where = f"presentations, entry {i}"
        c.date(where, talk.get("date"))
        c.bilingual(where, talk, "event", "location")
        if talk.get("type") not in TALK_TYPES:
            c.fail(where, f"type must be one of {', '.join(TALK_TYPES)}")
    for i, award in enumerate(data["awards"], 1):
        c.bilingual(f"awards, entry {i}", award, "name", "organization")
        c.need(f"awards, entry {i}", award, "years")
        c.date(f"awards, entry {i}", award.get("date"))
    for i, item in enumerate(data["education"], 1):
        c.bilingual(f"education, entry {i}", item, "degree", "institution", "location")
        c.date(f"education, entry {i}", item.get("start"))
        c.date(f"education, entry {i}", item.get("end"), optional=True)
    for i, item in enumerate(data["teaching"], 1):
        c.bilingual(f"teaching, entry {i}", item, "course", "institution", "role", "details")
        c.need(f"teaching, entry {i}", item, "years")
    for i, book in enumerate(data["books"], 1):
        c.need(f"books, entry {i}", book, "title", "author")
    for step in data["research"]["path"]:
        for paper in step.get("papers") or []:
            if paper not in ids:
                c.fail("research, path", f"unknown paper id '{paper}'")
    if c.problems:
        raise DataError("\n".join(f"- {p}" for p in c.problems))


def short_name(name):
    """'Schäfer, Philipp S. L.' -> ('Schäfer', 'P.S.L.')"""
    family, _, given = name.partition(",")
    initials = []
    for word in given.replace(".", ". ").split():
        bits = [b for b in word.split("-") if b]
        initials.append("-".join(b[0] + "." for b in bits))
    return family.strip(), "".join(initials)
