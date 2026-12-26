"""Draws the pictures in the README and the docs, each for a light and a dark page. python docs/img/draw.py

The coverage picture counts what's in the catalog, so run this after changing it. A test says when you forgot.
"""

from pathlib import Path

from rivable.catalog import COMMANDS, CONFIRMED, TOPICS

HERE = Path(__file__).parent
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,monospace"

DARK = {"bg": "#100c14", "card": "#181220", "line": "#3a2c49", "ink": "#f2ecf4", "dim": "#b3a4bd", "yes": "#8be9c9",
        "wait": "#ffd27f", "sun": "#ffd27f", "sky": ("#1a1026", "#4a2350", "#c4607a"),
        "ridges": ("#8a4568", "#5f3157", "#3c2143", "#1d1226")}
LIGHT = {"bg": "#fbf7ef", "card": "#fbf7ef", "line": "#d9ccb8", "ink": "#2a1a30", "dim": "#6b5a70", "yes": "#14735a",
         "wait": "#9a5a00", "sun": "#f0a13c", "sky": ("#fdf3e0", "#fbdcc0", "#f2ab9c"),
         "ridges": ("#e08e8a", "#c06a7c", "#8d4a6c", "#54305a")}

# The names as outlines, from Inter (SIL Open Font License): a picture on GitHub can't load a font.
RIVABLE = (
    "M5.3 0H20.3V-29C20.3 -37.1 24.8 -41.4 30.9 -41.4C33.5 -41.4 36.3 -41.2 37.4 -41.1V-53.9C36.2 -53.9 34.7 -54 33 "
    "-54C25.9 -54 21.8 -50.9 19.9 -44.5H19.7V-53.6H5.3ZM41.1 0H56.1V-53.6H41.1ZM48.5 -60.4C53.5 -60.4 57.1 -63.8 57.1"
    " -68.4C57.1 -72.9 53.5 -76.3 48.5 -76.3C43.6 -76.3 40 -72.9 40 -68.4C40 -63.8 43.6 -60.4 48.5 -60.4ZM78.8 "
    "0H95.5L115.4 -53.6H99.8L91.1 -27.1C89.8 -22.9 88.6 -18.6 87.3 -14.4C86.1 -18.6 84.8 -22.9 83.5 -27.1L74.6 "
    "-53.6H58.9ZM134.6 0.9C142.8 0.9 147.5 -2.3 150.3 -7.6H150.5V0H165.1V-36.4C165.1 -47.8 156.7 -54.7 142 "
    "-54.7C127.3 -54.7 118.6 -47.7 117.9 -36.7H132C132.3 -40.8 136 -43.6 141.6 -43.6C147.1 -43.6 150.4 -40.9 150.4 "
    "-36.9V-36.6C150.4 -33.1 146.9 -32.7 137.1 -31.7C125.9 -30.7 116.2 -27.2 116.2 -15.1C116.2 -4.4 123.9 0.9 134.6 "
    "0.9ZM138.8 -9.5C133.7 -9.5 130.5 -11.7 130.5 -15.5C130.5 -19.8 134.6 -21.8 139.7 -22.5C144.5 -23.3 148.7 -24 "
    "150.5 -25V-19.6C150.5 -13.8 146 -9.5 138.8 -9.5ZM203.4 1.1C217.4 1.1 226.6 -10.1 226.6 -26.9C226.6 -43.3 217.2 "
    "-54.7 203.5 -54.7C196.6 -54.7 191.2 -52 187.7 -46.2H187.7V-75.7H172.7V0H187.5V-8.2H187.5C190.6 -2 196.4 1.1 "
    "203.4 1.1ZM199.6 -11.1C192 -11.1 187 -17.3 187 -26.9C187 -36.4 192 -42.7 199.6 -42.7C206.8 -42.7 211.5 -36.9 "
    "211.5 -26.9C211.5 -16.8 206.8 -11.1 199.6 -11.1ZM246.8 -75.7H231.8V0H246.8ZM278.9 1.2C291.9 1.2 302.2 -6.2 304.2"
    " -16.9H290.5C289.2 -12.7 285.2 -10 279.3 -10C271.5 -10 266.9 -15.1 266.6 -23.1H304.8V-27.1C304.8 -43.4 294.2 "
    "-54.8 278.4 -54.8C263 -54.8 252.1 -43.1 252.1 -26.8C252.1 -10.5 262.6 1.2 278.9 1.2ZM266.7 -32.6C267.5 -39.3 272"
    " -43.5 278.7 -43.5C285.4 -43.5 289.9 -39.3 290.6 -32.6Z"
)
OZONA = (
    "M7.7 0.2C11.5 0.2 14.4 -2.6 14.4 -7.3C14.4 -12 11.5 -14.7 7.7 -14.7C3.9 -14.7 1 -12 1 -7.3C1 -2.6 3.9 0.2 7.7 "
    "0.2ZM7.7 -2.1C5.3 -2.1 3.6 -4 3.6 -7.3C3.6 -10.6 5.3 -12.4 7.7 -12.4C10.1 -12.4 11.7 -10.6 11.7 -7.3C11.7 -3.9 "
    "10.1 -2.1 7.7 -2.1ZM19.5 0H30.3V-2.2H25.5C24.5 -2.2 23.6 -2.2 22.6 -2.1C23.2 -2.9 23.8 -3.6 24.2 -4.3L30.2 "
    "-12.9V-14.6H19.5V-12.4H24.4C25.3 -12.4 26.3 -12.4 27.2 -12.4C26.7 -11.7 26.1 -11.1 25.6 -10.4L19.5 -1.6ZM42.1 "
    "0.2C45.9 0.2 48.8 -2.6 48.8 -7.3C48.8 -12 45.9 -14.7 42.1 -14.7C38.3 -14.7 35.4 -12 35.4 -7.3C35.4 -2.6 38.3 0.2"
    " 42.1 0.2ZM42.1 -2.1C39.7 -2.1 38 -4 38 -7.3C38 -10.6 39.7 -12.4 42.1 -12.4C44.5 -12.4 46.2 -10.6 46.2 -7.3C46.2"
    " -3.9 44.5 -2.1 42.1 -2.1ZM54.3 0H56.9V-7.2C56.9 -8 56.8 -9.6 56.7 -11.4C57.7 -9.5 58.2 -8.4 59 -7.2L63.6 "
    "0H66.5V-14.6H63.9V-6.9C63.9 -6 63.9 -4.6 64 -3.1C63.4 -4.6 62.8 -5.7 62.2 -6.5L57.2 -14.6H54.3ZM71.5 0H74.3L75.5"
    " -3.6H80.9L82.2 0H85L79.9 -14.6H76.5ZM76.2 -5.7 76.8 -7.6C77.2 -8.9 77.7 -10.5 78.2 -12.5C78.7 -10.5 79.2 -8.9 "
    "79.6 -7.6L80.2 -5.7ZM103.1 0.2C106.6 0.2 108.6 -1.5 108.6 -4.1C108.6 -6.6 106.5 -7.7 104.4 -8.3L103 -8.6C101.8 "
    "-8.9 100.5 -9.4 100.5 -10.6C100.5 -11.7 101.5 -12.5 103.2 -12.5C104.7 -12.5 105.8 -11.8 105.9 -10.6H108.4C108.4 "
    "-13 106.3 -14.7 103.2 -14.7C100.2 -14.7 97.9 -13 97.9 -10.5C97.9 -8.4 99.3 -7.2 101.8 -6.6L103.4 -6.1C105 -5.7 "
    "106 -5.2 106 -4.1C106 -2.9 104.8 -2 103.1 -2C101.5 -2 100.2 -2.7 100.1 -4.3H97.5C97.6 -1.4 99.7 0.2 103.1 "
    "0.2ZM118.4 0H121V-5.6L126.4 -14.6H123.3L120.8 -10C120.4 -9.3 120.1 -8.6 119.8 -7.8C119.4 -8.6 119.1 -9.2 118.7 "
    "-10L116.1 -14.6H113.1L118.4 -5.6ZM136.4 0.2C139.9 0.2 141.9 -1.5 141.9 -4.1C141.9 -6.6 139.8 -7.7 137.6 "
    "-8.3L136.3 -8.6C135.1 -8.9 133.8 -9.4 133.8 -10.6C133.8 -11.7 134.8 -12.5 136.4 -12.5C138 -12.5 139.1 -11.8 "
    "139.2 -10.6H141.7C141.7 -13 139.6 -14.7 136.5 -14.7C133.4 -14.7 131.2 -13 131.2 -10.5C131.2 -8.4 132.6 -7.2 135 "
    "-6.6L136.7 -6.1C138.3 -5.7 139.3 -5.2 139.3 -4.1C139.3 -2.9 138.1 -2 136.4 -2C134.8 -2 133.5 -2.7 133.3 "
    "-4.3H130.8C130.9 -1.4 133 0.2 136.4 0.2ZM146.7 -12.4H151.2V0H153.8V-12.4H158.2V-14.6H146.7ZM163.5 "
    "0H173V-2.2H166.1V-6.3H172.5V-8.4H166.1V-12.4H173V-14.6H163.5ZM178.6 0H181.2V-7.3C181.2 -8.4 181.1 -10.5 181.1 "
    "-12.1C181.6 -10.2 182.2 -8.3 182.6 -7.3L185.3 0H187.5L190.2 -7.3C190.5 -8.3 191.1 -10.3 191.6 -12.2C191.6 -10.5 "
    "191.5 -8.4 191.5 -7.3V0H194.1V-14.6H190.2L187.5 -7C187.2 -6.2 186.7 -4.4 186.4 -2.9C186.1 -4.4 185.6 -6.2 185.3 "
    "-7L182.6 -14.6H178.6ZM205.2 0.2C208.7 0.2 210.7 -1.5 210.7 -4.1C210.7 -6.6 208.6 -7.7 206.4 -8.3L205.1 "
    "-8.6C203.9 -8.9 202.6 -9.4 202.6 -10.6C202.6 -11.7 203.6 -12.5 205.2 -12.5C206.8 -12.5 207.8 -11.8 208 "
    "-10.6H210.5C210.4 -13 208.4 -14.7 205.2 -14.7C202.2 -14.7 199.9 -13 199.9 -10.5C199.9 -8.4 201.4 -7.2 203.8 "
    "-6.6L205.5 -6.1C207 -5.7 208.1 -5.2 208.1 -4.1C208.1 -2.9 206.9 -2 205.2 -2C203.5 -2 202.2 -2.7 202.1 "
    "-4.3H199.5C199.7 -1.4 201.8 0.2 205.2 0.2Z"
)

# Skylines, far to near: x, y pairs across an 800 wide picture
RIDGES = (
    (0, 204, 70, 204, 84, 188, 170, 188, 182, 204, 300, 210, 392, 210, 406, 176, 470, 176, 478, 190, 520, 190, 534, 210,
     660, 206, 672, 184, 760, 184, 772, 200, 800, 200),
    (0, 232, 120, 228, 210, 236, 300, 232, 316, 212, 372, 212, 386, 234, 560, 238, 576, 206, 588, 206, 596, 196, 676, 196,
     688, 222, 740, 228, 800, 224),
    (0, 246, 90, 252, 230, 258, 420, 250, 436, 238, 500, 238, 514, 254, 700, 260, 800, 244),
    (0, 276, 160, 270, 340, 282, 560, 272, 800, 284),
)


def text(x, y, s, fill, size=24, weight=400, font=SANS, anchor="start"):
    return (f'<text x="{x}" y="{y}" fill="{fill}" font-family="{font}" font-size="{size}" font-weight="{weight}" '
            f'text-anchor="{anchor}">{s}</text>')


def svg(w, h, title, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{title}">\n'
            f"<title>{title}</title>\n" + "\n".join(body) + "\n</svg>\n")


def card(c, h):
    return f'<rect x="1" y="1" width="798" height="{h - 2}" rx="16" fill="{c["card"]}" stroke="{c["line"]}" stroke-width="2"/>'


def hero(c):
    a, b, d = c["sky"]
    out = [f'<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{a}"/>'
           f'<stop offset=".5" stop-color="{b}"/><stop offset=".8" stop-color="{d}"/></linearGradient>'
           '<pattern id="dots" width="16" height="16" patternUnits="userSpaceOnUse">'
           f'<circle cx="8" cy="8" r="1" fill="{c["ink"]}" opacity=".22"/></pattern>'
           '<clipPath id="card"><rect width="800" height="320" rx="16"/></clipPath></defs>',
           '<g clip-path="url(#card)"><rect width="800" height="320" fill="url(#sky)"/>'
           '<rect width="800" height="320" fill="url(#dots)"/>']
    out += [f'<circle cx="628" cy="150" r="{r}" fill="none" stroke="{c["sun"]}" stroke-width="2" stroke-dasharray="2 8" '
            f'stroke-linecap="round" opacity="{o}"/>' for r, o in ((78, .9), (110, .6), (142, .35))]
    out.append(f'<circle cx="628" cy="150" r="48" fill="{c["sun"]}"/>')
    for points, fill in zip(RIDGES, c["ridges"], strict=True):
        out.append(f'<path d="M{" ".join(map(str, points))} 800 320 0 320z" fill="{fill}"/>')
    out.append(f'<path transform="translate(44 116)" fill="{c["ink"]}" d="{RIVABLE}"/>')
    out.append(text(50, 156, "Python library and CLI for your Rivian", c["ink"], 23, 500) + "</g>")
    return svg(800, 320, "rivable, a Python library and CLI for your Rivian", out)


def answer(c):
    def node(x, y, label, fill, below=True):
        return (f'<circle cx="{x}" cy="{y}" r="10" fill="{fill}"/>'
                + text(x, y + 40 if below else y - 24, label, c["ink"], 22, 500, anchor="middle"))

    lanes = [(110, "You"), (220, "Rivian's cloud"), (330, "Your vehicle")]
    path = "M190 110C190 170 250 160 250 220C250 280 290 270 290 330H710V110"
    out = [card(c, 400)]
    for y, name in lanes:
        out.append(f'<path d="M24 {y}H776" stroke="{c["line"]}" stroke-width="2" stroke-dasharray="2 8" '
                   'stroke-linecap="round"/>')
        out.append(text(24, y - 16, name, c["dim"], 22))
    out.append(f'<path d="{path}" fill="none" stroke="{c["yes"]}" stroke-width="3" stroke-linejoin="round"/>')
    out.append(node(190, 110, "send", c["yes"], below=False))
    out.append(f'<circle cx="250" cy="220" r="9" fill="{c["card"]}" stroke="{c["wait"]}" stroke-width="4"/>')
    out.append(text(276, 212, "“success”", c["wait"], 24, 600)
               + text(276, 244, "Rivian has the message", c["dim"], 22))
    for x, label in ((290, "waking up"), (430, "checking"), (570, "doing it"), (710, "complete")):
        out.append(node(x, 330, label, c["yes"]))
    out.append(node(710, 110, "done", c["yes"], below=False))
    out.append(text(480, 86, "rivable waits for this", c["dim"], 22, anchor="middle")
               + f'<path d="M596 79H660" stroke="{c["dim"]}" stroke-width="2"/>'
               f'<path d="M652 72l9 7-9 7" fill="none" stroke="{c["dim"]}" stroke-width="2"/>')
    out.append(f'<circle r="6" fill="{c["ink"]}" opacity="0"><animateMotion dur="5s" repeatCount="indefinite" path="{path}"/>'
               '<animate attributeName="opacity" dur="5s" repeatCount="indefinite" values="0;1;1;0" '
               'keyTimes="0;.05;.92;1"/></circle>')
    return svg(800, 400, "A command goes from you to Rivian's cloud, which says success, and on to the vehicle, which "
                         "wakes up, checks, does it, and reports that it's complete. rivable waits for that report.", out)


GROUPS = {"Doors and locks": ("PVS_BD_CMD",), "Charging": ("PVS_ENRG_CMD",), "Gear Guard": ("PVS_SEC_CMD",)}


def coverage(c):
    other = {f for features in GROUPS.values() for f in features}
    rows = [("Climate and seats", [x for x in COMMANDS.values() if x.feature not in other])]
    rows += [(name, [x for x in COMMANDS.values() if x.feature in features]) for name, features in GROUPS.items()]
    rows += [("Readings", list(TOPICS.values()))]
    step = min(26, 416 / max(len(items) for _, items in rows))

    def dot(x, y, yes):
        if yes:
            return f'<circle cx="{x:g}" cy="{y}" r="9" fill="{c["yes"]}"/>'
        return f'<circle cx="{x:g}" cy="{y}" r="7.5" fill="none" stroke="{c["dim"]}" stroke-width="2"/>'

    out, y = [card(c, 356)], 48
    for name, items in rows:
        if name == "Readings":
            out.append(f'<path d="M28 {y - 2}H772" stroke="{c["line"]}" stroke-width="2"/>')
            y += 42
        ok = sorted((x.status == CONFIRMED for x in items), reverse=True)
        out.append(text(28, y + 8, name, c["ink"], 24, 500))
        out += [dot(262 + i * step, y, yes) for i, yes in enumerate(ok)]
        out.append(text(772, y + 8, f"{sum(ok)} of {len(ok)}", c["dim"], 22, anchor="end"))
        y += 44
    y += 16
    out.append(dot(38, y, True) + text(58, y + 8, "confirmed on a vehicle", c["dim"], 22)
               + dot(376, y, False) + text(396, y + 8, "untested", c["dim"], 22))
    return svg(800, 356, "How many commands and readings are confirmed on a vehicle, by group", out)


def ozona(c):
    return svg(272, 40, "Ozona Systems", [
        f'<g transform="translate(4 4)" fill="none" stroke="{c["ink"]}" stroke-width="2" stroke-linejoin="round" '
        'stroke-linecap="round"><rect x="1" y="1" width="30" height="30" rx="8"/>'
        f'<circle cx="21" cy="11" r="4" fill="{c["sun"]}" stroke="none"/><path d="M4 23h5l2-4h7l2 4h8"/></g>',
        f'<path transform="translate(50 27.3)" fill="{c["ink"]}" d="{OZONA}"/>'])


def pictures():
    return {f"{draw.__name__}-{mode}.svg": draw(c)
            for draw in (hero, answer, coverage, ozona) for mode, c in (("dark", DARK), ("light", LIGHT))}


if __name__ == "__main__":
    for name, picture in pictures().items():
        (HERE / name).write_text(picture, encoding="utf-8")
