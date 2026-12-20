"""Read a paper's details from its DOI record."""
import html
import json
import re
import urllib.error
import urllib.parse
import urllib.request

PREPRINT_PREFIXES = {"10.1101": "bioRxiv", "10.64898": "bioRxiv"}


def normalise(doi):
    doi = re.sub(r"^\s*(https?://(dx\.)?doi\.org/|doi:)\s*", "", doi.strip(), flags=re.I).strip()
    if not re.fullmatch(r"10\.\d{4,9}/\S+", doi):
        raise ValueError(f"'{doi}' is not a DOI. It should look like 10.1126/science.adw9154")
    return doi.lower()


def clean(text):
    text = html.unescape(re.sub(r"<[^>]+>", "", text or ""))
    return re.sub(r"\s+", " ", text).strip()


def fetch(doi):
    doi = normalise(doi)
    request = urllib.request.Request(
        "https://doi.org/" + urllib.parse.quote(doi, safe="/().;:-_"),
        headers={"Accept": "application/vnd.citationstyles.csl+json", "User-Agent": "cv-builder/1.0"},
    )
    try:
        with urllib.request.urlopen(request, timeout=40) as response:
            record = json.load(response)
    except urllib.error.HTTPError as error:
        if error.code == 404:
            raise ValueError(f"No record was found for DOI {doi}") from None
        raise
    return to_entry(doi, record)


def to_entry(doi, record):
    first = lambda v: (v[0] if v else "") if isinstance(v, list) else (v or "")
    journal = clean(first(record.get("container-title")))
    kind = {"journal-article": "article", "article-journal": "article",
            "chapter": "chapter", "book-chapter": "chapter"}.get(record.get("type"), "article")
    if record.get("type") == "posted-content" or (not journal and doi.split("/")[0] in PREPRINT_PREFIXES):
        kind = "preprint"
        institution = record.get("institution")
        name = first([i.get("name") for i in institution] if isinstance(institution, list) else
                     (institution or {}).get("name"))
        journal = PREPRINT_PREFIXES.get(doi.split("/")[0]) or clean(name) or "Preprint"
    parts = []
    for key in ("published", "issued", "published-online", "posted", "created"):
        parts = (record.get(key) or {}).get("date-parts") or []
        if parts and parts[0] and parts[0][0]:
            break
    date = "-".join(f"{int(p):02d}" for p in (parts[0] if parts else []))
    authors = []
    for a in record.get("author", []):
        family, given = clean(a.get("family") or a.get("literal") or a.get("name")), clean(a.get("given"))
        if family:
            authors.append({"name": f"{family}, {given}" if given else family})
    entry = {"doi": doi, "title": clean(first(record.get("title"))).rstrip("."), "authors": authors,
             "journal": journal, "date": date, "type": kind}
    missing = [k for k in ("title", "authors", "date", "journal") if not entry[k]]
    if missing:
        raise ValueError(f"The DOI record for {doi} has no {', '.join(missing)}")
    return entry
