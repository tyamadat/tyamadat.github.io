"""Draw three paper animations. Two use real results from spindle.json and mobility.json.
Run this only when those files or the drawings themselves change."""
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent.parent / "templates" / "animations"


def spindle():
    d = json.loads((HERE / "spindle.json").read_text())
    w, n = 300, len(d["v"])
    y = lambda v: 190 - (v + 95) / 95 * 120
    pts = []
    for i, (a, lo, hi, b) in enumerate(d["v"]):
        x = i * w / n
        seq = [a] if hi - lo < 1.5 else [a, hi, lo, b] if i % 2 else [a, lo, hi, b]
        pts += [f"{x:.1f} {y(v):.1f}" for v in seq]
    lo, hi = min(d["ca"]), max(d["ca"])
    ca = [f"{i * w / (len(d['ca']) - 1):.1f} {340 - (c - lo) / (hi - lo) * 70:.1f}" for i, c in enumerate(d["ca"])]
    uses = lambda i: "".join(f'<use href="#{i}" x="{k * w}"/>' for k in range(4))
    return """{%% set L = {
 "en": {"v": "Voltage across the cell membrane", "ca": "Calcium inside the cell", "alt": "Simulated neural activity. Short bursts of fast oscillation alternate with quiet periods. Calcium inside the cell rises during each burst and falls between bursts."},
 "ja": {"v": "膜電位", "ca": "細胞内カルシウム", "alt": "神経活動のシミュレーション。速い振動の短い群発と静かな期間が交互に現れ、細胞内カルシウムは群発中に上昇し、その合間に低下する。"}
}[lang] %%}
<svg class="anim spindle" viewBox="0 0 640 400" role="img" aria-label="{{ L.alt }}" data-play>
  <text class="lab" x="30" y="38">{{ L.v }}</text><text class="lab red" x="30" y="246">{{ L.ca }}</text>
  <defs><path id="spv" fill="none" d="M%s"/><path id="spc" fill="none" d="M%s"/></defs>
  <svg x="30" y="0" width="580" height="400" viewBox="0 0 580 400"><g class="scroll"><g class="volt">%s</g><g class="calcium">%s</g></g></svg>
</svg>
""" % ("L".join(pts), "L".join(ca), uses("spv"), uses("spc"))


def mobility():
    d = json.loads((HERE / "mobility.json").read_text())
    s = 17.6
    px = lambda p: (320 + (p[0] - 136.2) * s * 0.9, 205 - (p[1] - 35.6) * s)
    land = "".join("M" + "L".join("%.1f %.1f" % px(p) for p in ring) + "Z" for ring in d["outline"])
    dots, names = [], {"hokkaido": ("hok", 12, 5, "start"), "okinawa": ("oki", 0, 24, "middle"), "tokyo": ("tok", 12, 18, "start")}
    for p in sorted(d["prefectures"], key=lambda p: p["region"] in names):
        (x, y), (u, v) = px(p["map"]), px(p["effective"])
        if p["region"] == "tokyo":
            u, v = x, y
        key = names.get(p["region"])
        text = f'<text x="{x + key[1]:.1f}" y="{y + key[2]:.1f}" text-anchor="{key[3]}">{{{{ L.{key[0]} }}}}</text>' if key else ""
        dots.append(f'<g class="{"star " if key else ""}{p["region"]}" style="--dx:{u - x:.1f}px;--dy:{v - y:.1f}px"><circle cx="{x:.1f}" cy="{y:.1f}" r="{6 if key else 4}"/>{text}</g>')
    return """{%% set L = {
 "en": {"geo": "Geographic map", "eff": "As the infection spread", "hok": "Hokkaido", "oki": "Okinawa", "tok": "Tokyo", "alt": "Dots mark the prefectures of Japan. They move from their places on the map to positions based on how strongly infections were linked to Tokyo. Distant Hokkaido and Okinawa move much closer to Tokyo."},
 "ja": {"geo": "地理上の地図", "eff": "感染の広がりから見た地図", "hok": "北海道", "oki": "沖縄", "tok": "東京", "alt": "点は日本の都道府県を表す。地図上の位置から、東京との感染のつながりの強さに基づく位置へと移動し、遠く離れた北海道と沖縄が東京に大きく近づく。"}
}[lang] %%}
<svg class="anim mobility" viewBox="0 0 640 400" role="img" aria-label="{{ L.alt }}" data-play>
  <text class="lab off" x="30" y="38">{{ L.geo }}</text><text class="lab red on" x="30" y="38">{{ L.eff }}</text>
  <path class="land" d="%s"/>
  <g class="dots">%s</g>
</svg>
""" % (land, "".join(dots))


def outline(cx, base, size, folds, depth):
    """A simplified midline section: folds around a centre, with branching white matter."""
    a0, a1 = 1.3, -0.3
    cy = base - 0.5 * size
    at = lambda u: math.pi * (a0 + (a1 - a0) * u)
    n = folds * 14
    pts = []
    for i in range(n + 1):
        lobe = 1 + 0.06 * math.sin(3 * math.pi * i / n)
        r = size * lobe * (1 - depth + depth * abs(math.sin(folds * math.pi * i / n)) ** 0.5)
        pts.append((cx + 1.08 * r * math.cos(at(i / n)), cy - 0.92 * r * math.sin(at(i / n))))
    x0, y0 = pts[0]
    shape = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + f"Q{cx:.1f} {cy + 0.3 * size:.1f} {x0:.1f} {y0:.1f}"
    tree, cells = "", ""
    for i in range(folds):
        t = at((i + 0.5) / folds)
        x, y = cx + 0.78 * size * math.cos(t), cy - 0.68 * size * math.sin(t)
        big = at((i // 3 * 3 + 1.5) / folds)
        mx, my = cx + 0.38 * size * math.cos(big), cy - 0.33 * size * math.sin(big)
        tree += f"M{cx:.1f} {cy + 0.3 * size:.1f}Q{cx:.1f} {cy:.1f} {mx:.1f} {my:.1f}L{x:.1f} {y:.1f}"
        for j, off in enumerate((-0.2, 0.2)):
            t2 = at((i + 0.5 + off) / folds)
            cells += f'<circle class="c{(i + j) % 3}" cx="{cx + 0.92 * size * math.cos(t2):.1f}" cy="{cy - 0.78 * size * math.sin(t2):.1f}" r="2.4"/>'
    return shape, tree, cells


def review():
    groups = ""
    for k, (cx, size, folds, depth) in enumerate(((58, 27, 6, 0.3), (158, 38, 8, 0.28), (278, 64, 12, 0.22), (488, 106, 19, 0.17))):
        shape, tree, cells = outline(cx, 306, size, folds, depth)
        groups += (f'  <g class="brain" style="--k:{k}"><path class="outline" pathLength="1" d="{shape}"/><path class="arbor" d="{tree}"/>'
                   f'<g class="cells">{cells}</g><text class="{"red" if k == 3 else "lab"}" x="{cx}" y="356" text-anchor="middle">{{{{ L.sp[{k}] }}}}</text></g>\n')
    return """{% set L = {
 "en": {"sp": ["Opossum", "Mouse", "Macaque", "Human"], "t": "The cerebellum across mammals", "alt": "Simplified sections of the cerebellum of opossum, mouse, macaque and human. Size and folding increase, and cell types appear inside each one."},
 "ja": {"sp": ["オポッサム", "マウス", "マカク", "ヒト"], "t": "哺乳類の小脳", "alt": "オポッサム、マウス、マカク、ヒトの小脳の断面を簡略化した図。大きさとひだの数が増え、それぞれの中に細胞種が現れる。"}
}[lang] %}
<svg class="anim review" viewBox="0 0 640 400" role="img" aria-label="{{ L.alt }}" data-play>
  <text class="lab" x="30" y="38">{{ L.t }}</text>
""" + groups + "</svg>\n"


(OUT / "cerebellum-review.svg").write_text(review(), encoding="utf-8")
(OUT / "sleep-spindles.svg").write_text(spindle(), encoding="utf-8")
(OUT / "infection-mobility.svg").write_text(mobility(), encoding="utf-8")
