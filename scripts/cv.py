#!/usr/bin/env python3
"""Write the CV as LaTeX into build/cv/, from the same data as the website.

Usage: python scripts/cv.py, then compile build/cv/cv.tex with XeLaTeX.
The design lives in cv/academic-cv.cls and cv/fonts/.
"""
import re
import shutil
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import content  # noqa: E402

OUT = ROOT / "build" / "cv"
ME = "Yamada, Tetsuya"
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
TALKS = {"invited": "Invited talk", "short": "Short talk", "seminar": "Seminar", "poster": "Poster"}
ESCAPES = {"\\": r"\textbackslash{}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
           **{c: "\\" + c for c in "&%$#_{}"}}


def tex(value):
    """Make any text from data/ safe to print in LaTeX."""
    return re.sub(r"[\\~^&%$#_{}]", lambda m: ESCAPES[m[0]], str(value))


def url(value):
    return re.sub(r"[\\%#{}]", lambda m: "\\" + m[0], str(value))


def day(value):
    parts = str(value).split("-")
    if len(parts) == 3:
        return ".".join(reversed(parts))
    return f"{MONTHS[int(parts[1]) - 1]} {parts[0]}" if len(parts) == 2 else parts[0]


def month(value):
    return ".".join(reversed(str(value).split("-")[:2])) if value else "Now"


def command(name, *args):
    return f"  \\{name}" + "".join(f"\n    {{{a}}}" for a in args) + "\n"


def env(name, body):
    return f"\\begin{{{name}}}\n{body}\\end{{{name}}}\n"


def section(title, body):
    return f"\\cvsection{{{tex(title)}}}\n\n{body}\n"


def sub(title, body):
    return f"\\cvsubsection{{{tex(title)}}}\n\n{body}\n"


def education(data):
    out = ""
    for e in data["education"]:
        items = ""
        for d in e.get("details") or []:
            items += f"      \\item {{{tex(d['en'])}}}\n"
            if d.get("sub"):
                items += env("itemize", "".join(f"        \\item {{{tex(s['en'])}}}\n" for s in d["sub"]))
        out += command("cventry", tex(e["degree"]["en"]), tex(e["institution"]["en"]), tex(e["location"]["en"]),
                       f"{month(e['start'])} - {month(e.get('end'))}", "\n" + env("cvitems", items) if items else "") + "\n"
    return section("Education", env("cventries", out))


def citation(paper):
    names = []
    for a in paper["authors"]:
        marks = ("*" if a.get("cofirst") else "") + ("†" if a.get("corresponding") else "")
        name = tex(" ".join(content.short_name(a["name"])).strip()) + marks
        names.append(f"\\textbf{{\\underline{{{name}}}}}" if a["name"] == ME else name)
    end = "" if paper["title"].endswith(("?", "!")) else "."
    text = (f"{', '.join(names)} \\\\ ``{tex(paper['title'])}{end}'' \\\\"
            f"\\textbf{{\\textit{{{tex(paper['journal'])}}}}}. {str(paper['date'])[:4]}. \\doi{{{paper['doi']}}}")
    if paper.get("press"):
        label = "Press release (Japanese)" if paper["press"]["lang"] == "ja" else "Press release"
        text += f" \\ [\\href{{{url(paper['press']['url'])}}}{{{label}}}]"
    return f"  \\cvpub{{{text}}}\n\n"


def publications(data):
    def group(name):
        return "".join(citation(p) for p in data["publications"] if p["group"] == name)
    return section("Publications",
                   sub("Selected articles", env("cvpubs", "(*: co-first, †: correspondence)\n\n" + group("main")))
                   + sub("Other articles", env("cvpubs", group("other"))))


def honors(data):
    return section("Awards, Fellowships, & Grants", env("cvhonors", "".join(
        command("cvhonor", tex(a["name"]["en"]), tex(a["organization"]["en"]), tex(a.get("amount", "")), tex(a["years"]))
        for a in data["awards"])))


def presentations(data):
    def rows(poster):
        out = ""
        for t in data["presentations"]:
            if (t["type"] == "poster") == poster:
                host = f" ({t['host']})" if t.get("host") else ""
                place = t["location"]["en"]
                out += command("cvskill", day(t["date"]), TALKS[t["type"]],
                               tex(f"{t['event']['en']}{host}, {place}" + ("" if place.endswith(".") else ".")))
        return env("cvskills", out)
    return section("Presentations", sub("Talks", rows(False)) + sub("Posters", rows(True)))


def teaching(data):
    return section("Teaching Experience", env("cvskills", "".join(
        command("cvskill", tex(f"{t['years'].replace('-', '–')} ({t['term']})"),
                tex(f"{t['course']['en']} ({t['level']}, {t['institution']['en']})"),
                tex(f"{t['role']['en']} — {t['details']['en']}"))
        for t in data["teaching"])))


def mentoring(data):
    return section("Mentoring", env("cvhonors", "".join(
        command("cvhonor", tex(m["role"]), tex(m["institution"]), "", tex(m["dates"])) for m in data["mentoring"])))


def service(data):
    s = data["service"]
    groups = (
        ("Thesis advisory committees", [(x["role"], x["institution"], x["years"]) for x in s.get("committees") or []]),
        ("Peer Review", [(x["journal"], f"with {x['together_with']}" if x.get("together_with") else "", x["years"])
                         for x in s.get("peer_review") or []]),
        ("Community Service", [(x["role"]["en"], x["organization"]["en"], x["years"]) for x in s.get("community") or []]),
    )
    return section("Academic service", "".join(
        sub(title, env("cvhonors", "".join(command("cvhonor", tex(a), tex(b), "", tex(c)) for a, b, c in rows)))
        for title, rows in groups if rows))


def skills(data):
    return section("Skills", "".join(
        sub(g["section"], env("cvpubs", "".join(f"  \\cvpub{{\\textbf{{{tex(i['name'])}}}: {tex(i['text'])}}}\n\n" for i in g["items"])))
        for g in data["skills"]))


def document(data, today):
    p = data["profile"]
    name = tex(p["name"]["en"])
    parts = [education(data), publications(data), honors(data), presentations(data), teaching(data)]
    if data["mentoring"]:
        parts.append(mentoring(data))
    parts += [service(data), skills(data)]
    dot = r"{\enskip·\enskip}"
    return rf"""% Written by scripts/cv.py from data/. Do not edit: changes here are lost.
\documentclass[11pt, letterpaper]{{academic-cv}}
\geometry{{left=0.75in, top=0.75in, right=0.75in, bottom=0.75in, footskip=.5cm}}
\fontdir[fonts/]
\renewcommand{{\acvHeaderSocialSep}}{{\quad\textbar\quad}}
\hypersetup{{pdftitle={{{name} - Curriculum Vitae}}, pdfauthor={{{name}}}, pdflang={{en}}}}
\name{{{name}}}{{}}
\position{{{tex(p['cv_role'])}}}
\address{{ZMBH{dot}Heidelberg University, {tex(p['address']['en'])}}}
\email{{{p['email']}}}
\github{{{p['github']}}}
\twitter{{@{p['twitter']}}}
\extrainfo{{\textcolor{{orcidlogocol}}{{\aiOrcid}} \href{{https://orcid.org/{p['orcid']}}}{{{p['orcid']}}}}}
\begin{{document}}
\makecvheader
\makecvfooter{{{MONTHS[today.month - 1]} {today.year}}}{{{name} ~~~·~~~ Curriculum Vitae}}{{\thepage}}

{chr(10).join(parts)}
\end{{document}}
"""


def main():
    try:
        data = content.load()
    except content.DataError as error:
        sys.exit(f"The CV was not written. Please fix:\n{error}")
    shutil.copytree(ROOT / "cv", OUT, dirs_exist_ok=True)
    (OUT / "cv.tex").write_text(document(data, date.today()), encoding="utf-8")
    print("Wrote build/cv/cv.tex")


if __name__ == "__main__":
    main()
