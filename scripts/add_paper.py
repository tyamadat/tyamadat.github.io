"""Add a paper to data/publications.yml from its DOI, or replace a preprint with its published version.

Used by the "Add paper" form on GitHub (.github/workflows/add-paper.yml). It can also be run locally:
    python scripts/add_paper.py 10.1126/science.adw9154 --group main --cofirst "Yamada, Sepp"

The form's answers arrive as environment variables (DOI, GROUP, COFIRST, CORRESPONDING,
REPLACES, CODE, PRESS). Command-line options take precedence.
"""
import argparse
import os
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import content  # noqa: E402
import doi as doi_lookup  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
FILE = ROOT / "data" / "publications.yml"
ME = "Yamada, Tetsuya"


class Dumper(yaml.SafeDumper):
    """Writes lists indented under their key, as the file is written by hand."""

    def increase_indent(self, flow=False, indentless=False):
        return super().increase_indent(flow, False)


def family_names(text):
    """'Yamada, Sepp M., van der Walt' -> ['yamada', 'sepp', 'van der walt'] (initials are dropped)"""
    names = []
    for item in re.split(r"[,;\n]", text or ""):
        words = [w for w in item.split() if not re.fullmatch(r"[A-Z]\.?(-[A-Z]\.?)?", w)]
        if words:
            names.append(" ".join(words).lower())
    return names


def family(author):
    return author["name"].split(",")[0].strip().lower()


def mark(authors, names, key, label):
    for name in family_names(names):
        hits = [a for a in authors if family(a) == name]
        if not hits:
            listed = ", ".join(a["name"].split(",")[0] for a in authors)
            raise ValueError(f"{label}: no author with the family name '{name}'. Authors are: {listed}")
        for a in hits:
            a[key] = True


def make_id(title, taken):
    words = [w for w in re.findall(r"[a-z0-9]+", title.lower())
             if w not in {"a", "an", "the", "of", "in", "and", "for", "to", "on", "by", "with", "from", "using"}]
    base = "-".join(words[:4]) or "paper"
    new, n = base, 2
    while new in taken:
        new, n = f"{base}-{n}", n + 1
    return new


def setting(args, name):
    value = getattr(args, name)
    if value is None:
        value = os.environ.get(name.upper(), "")
    return value.strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("doi", nargs="?")
    for name in ("group", "cofirst", "corresponding", "replaces", "code", "press"):
        parser.add_argument("--" + name)
    args = parser.parse_args()
    if args.doi is None:
        args.doi = os.environ.get("DOI", "")

    group = setting(args, "group") or "other"
    if group not in ("main", "other"):
        raise ValueError("Group must be 'main' or 'other'")
    for name in ("code", "press"):
        url = setting(args, name)
        if url and not re.fullmatch(r"https?://\S+", url):
            raise ValueError(f"The {name} link must start with https://")

    papers = yaml.safe_load(FILE.read_text(encoding="utf-8")) or []
    doi = doi_lookup.normalise(args.doi)
    for p in papers:
        if str(p["doi"]).lower() == doi:
            raise ValueError(f"This DOI is already listed: {p['title']}")

    entry = doi_lookup.fetch(doi)
    for a in entry["authors"]:
        surname, _, given = a["name"].partition(",")
        if surname.strip() == "Yamada" and given.strip().startswith("T"):
            a["name"] = ME
    if ME not in [a["name"] for a in entry["authors"]]:
        print(f"Note: '{ME}' was not found among the authors, so no name is highlighted.")

    replaces = setting(args, "replaces")
    if replaces:
        old_doi = doi_lookup.normalise(replaces)
        old = next((p for p in papers if str(p["doi"]).lower() == old_doi), None)
        if old is None:
            raise ValueError(f"'Replaces preprint': DOI {old_doi} is not in the list")
        # Keep the marks of authors who are in both versions, unless new marks are given.
        before = {family(a): a for a in old["authors"]}
        for a in entry["authors"]:
            for key in ("cofirst", "corresponding"):
                if not setting(args, key) and before.get(family(a), {}).get(key):
                    a[key] = True
        old.update(entry)  # keeps id, group, links, summary and animation
        if setting(args, "group"):
            old["group"] = group
        target, action = old, "Replaced"
    else:
        target = {"id": make_id(entry["title"], {p["id"] for p in papers}), "group": group}
        target.update({k: entry[k] for k in ("title", "authors", "journal", "date", "type", "doi")})
        papers.insert(0, target)
        action = "Added"

    mark(target["authors"], setting(args, "cofirst"), "cofirst", "Co-first authors")
    mark(target["authors"], setting(args, "corresponding"), "corresponding", "Corresponding authors")
    # Rebuild each author with the name first.
    target["authors"] = [{"name": a["name"], **{k: True for k in ("cofirst", "corresponding") if a.get(k)}}
                         for a in target["authors"]]
    if setting(args, "code"):
        target["code"] = setting(args, "code")
    if setting(args, "press"):
        target["press"] = {**(target.get("press") or {}), "url": setting(args, "press")}

    original = FILE.read_text(encoding="utf-8")
    FILE.write_text(yaml.dump(papers, Dumper=Dumper, allow_unicode=True, sort_keys=False, width=10**9),
                    encoding="utf-8")
    try:
        content.check(content.load())
    except content.DataError:
        FILE.write_text(original, encoding="utf-8")  # leave the file as it was
        raise

    names = ", ".join(a["name"] + ("*" if a.get("cofirst") else "") + ("†" if a.get("corresponding") else "")
                      for a in target["authors"])
    summary = (f"### {action}: {target['title']}\n\n"
               f"- **Journal:** {target['journal']} ({target['type']}), {target['date']}\n"
               f"- **DOI:** https://doi.org/{target['doi']}\n- **Authors:** {names}\n"
               f"- **Group:** {target['group']} · **id:** `{target['id']}`\n")
    print(summary)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(summary)
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(f"message={action} paper: {target['title'][:120]}\n")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, content.DataError) as error:
        print(f"::error::{error}")
        if os.environ.get("GITHUB_STEP_SUMMARY"):
            with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
                f.write(f"### Nothing was changed\n\n{error}\n")
        sys.exit(1)
