"""Draws the profile card. Colours and typefaces follow bydeepak.com."""
import base64
import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NAME = 'Deepak Aeleni'
ROLE = 'Software Development Engineer'
SITE = 'bydeepak.com'

THEMES = {
    'dark': {'bg': '#100f0c', 'fg': '#e8e2d4', 'muted': '#9a9382', 'bar': '#6b6453', 'line': '#35322a',
             'accent': '#7a5cff', 'accent_text': '#a08aff'},
    'light': {'bg': '#e9e4d7', 'fg': '#191510', 'muted': '#625b4e', 'bar': '#a59c88', 'line': '#cbc4b3',
              'accent': '#4527d8', 'accent_text': '#4527d8'},
}

# Where the ink of the name starts and ends in the condensed face, in
# thousandths of the font size, so the name can fill the card edge to edge.
NAME_INK = (47, 5487)
CAP_HEIGHT = 0.686
# Character widths, relative to the font size.
MONO_ADVANCE = 0.618
DIGIT_ADVANCE = 0.42


def font_face(family, filename):
    data = base64.b64encode((ROOT / 'fonts' / filename).read_bytes()).decode()
    return f'@font-face{{font-family:"{family}";src:url(data:font/woff2;base64,{data}) format("woff2")}}'


def text(x, y, value, cls, size, anchor='start'):
    return f'<text x="{x:g}" y="{y:g}" class="{cls}" font-size="{size:g}" text-anchor="{anchor}">{value}</text>'


def arrow(right, baseline, size):
    """A small up-right arrow, the hint that the card is a link."""
    left, top = right - size, baseline - size
    return (f'<path d="M{left + 0.5:g} {baseline - 0.5:g}L{right - 0.5:g} {top + 0.5:g}'
            f'M{left + 1.5:g} {top + 0.5:g}H{right - 0.5:g}V{baseline - 1.5:g}" class="arrow"/>')


def name_line(x, y, width):
    """Set the name to an exact width. Returns the drawing and its baseline."""
    start, end = NAME_INK
    size = width / (end - start) * 1000
    baseline = y + size * CAP_HEIGHT
    return text(round(x - start * size / 1000, 2), round(baseline, 2), NAME.upper(), 'name', round(size, 2)), baseline


def activity(weeks, x, y, width, height, month_step):
    """One bar per week, to a true linear scale. The current week is in the accent colour."""
    totals = [sum(d['contributionCount'] for d in w['contributionDays']) for w in weeks]
    peak = max(totals) or 1
    pitch = width / len(totals)
    bar = pitch * 0.62
    pitch = (width - bar) / (len(totals) - 1)
    base = y + height
    out = [f'<path d="M{x:g} {base + 0.5:g}H{x + width:g}" class="line"/>']
    for i, total in enumerate(totals):
        if total:
            h = max(2, height * total / peak)
            cls = 'bar now' if i == len(totals) - 1 else 'bar'
            out.append(f'<rect x="{x + i * pitch:.2f}" y="{base - h:.2f}" width="{bar:.2f}" height="{h:.2f}" '
                       f'class="{cls}"/>')

    month, shown = None, 0
    for i, week in enumerate(weeks):
        day = datetime.date.fromisoformat(week['contributionDays'][0]['date'])
        if day.month != month:
            # The first column is usually a part month, so labels start with the next one.
            if month is not None:
                if shown % month_step == 0 and i * pitch < width - 24:
                    out.append(text(round(x + i * pitch, 1), base + 20, day.strftime('%b'), 'muted', 12))
                shown += 1
            month = day.month
    return ''.join(out), totals[-1]


def stat_row(stats, x, y, width, size):
    """Numbers over labels, with equal gaps, filling the width from edge to edge."""
    columns = [max(len(label) * 13 * MONO_ADVANCE, len(f'{value:,}') * size * DIGIT_ADVANCE)
               for value, label in stats]
    gap = (width - sum(columns)) / (len(stats) - 1)
    out = []
    for (value, label), column in zip(stats, columns):
        out.append(text(round(x, 2), y, f'{value:,}', 'number', size) + text(round(x, 2), y + 21, label, 'muted', 13))
        x += column + gap
    return ''.join(out)


def render(theme, narrow, data):
    colours = THEMES[theme]
    stats = [
        (data['commits'], 'commits'),
        (data['active_days'], 'active days'),
        (data['repos'], 'repositories'),
        (data['stars'], 'stars'),
    ]
    year = f"{data['contributions']:,} contributions"

    if narrow:
        width, margin = 358, 20
        inner = width - 2 * margin
        name, y = name_line(margin, 50, inner)
        body = [text(margin, 34, ROLE, 'plain', 13), arrow(width - margin, 34, 9), name]
        chart, week = activity(data['weeks'], margin, y + 42, inner, 48, 2)
        body += [text(margin, y + 30, year, 'plain', 13), chart,
                 text(width - margin, y + 30, f'{week} this week', 'accent', 13, 'end')]
        y += 42 + 48 + 62
        short = [(value, label.replace('repositories', 'repos')) for value, label in stats]
        body.append(stat_row(short, margin, y, inner, 32))
        height = y + 21 + 22
    else:
        width, margin = 846, 36
        inner = width - 2 * margin
        body = [text(margin, 46, ROLE, 'plain', 14), text(width - margin - 17, 46, SITE, 'muted', 14, 'end'), arrow(width - margin, 46, 9)]
        name, y = name_line(margin, 70, inner)
        body.append(name)
        chart, week = activity(data['weeks'], margin, y + 62, inner, 84, 1)
        body += [text(margin, y + 42, f'{year} in the last year', 'plain', 14), chart,
                 text(width - margin, y + 42, f'{week} this week', 'accent', 14, 'end')]
        y += 62 + 84 + 88
        stats.insert(3, (data['languages'], 'languages'))
        body.append(stat_row(stats, margin, y, inner, 48))
        height = y + 21 + 34

    style = (
        font_face('Archivo Condensed', 'archivo-condensed.woff2') + font_face('Fragment Mono', 'fragment-mono.woff2')
        + 'text{font-family:"Fragment Mono",ui-monospace,Consolas,monospace}'
        + '.name,.number{font-family:"Archivo Condensed","Arial Narrow",Impact,sans-serif}'
        + f".name,.number,.plain{{fill:{colours['fg']}}}.muted{{fill:{colours['muted']}}}"
        + f".accent{{fill:{colours['accent_text']}}}.line{{stroke:{colours['line']};fill:none}}"
        + f".arrow{{stroke:{colours['muted']};stroke-width:1.3;fill:none}}"
        + f".name{{word-spacing:.06em}}.bar{{fill:{colours['bar']}}}.now{{fill:{colours['accent']}}}"
    )
    label = f"{NAME}, {ROLE}. {year} in the last year."
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height:.0f}" '
        f'viewBox="0 0 {width} {height:.0f}" role="img" aria-label="{label}"><style>{style}</style>'
        f'<rect width="100%" height="100%" rx="6" fill="{colours["bg"]}"/>{"".join(body)}</svg>\n'
    )


def write_all(data):
    folder = ROOT / 'card'
    folder.mkdir(exist_ok=True)
    for theme in THEMES:
        for narrow in (False, True):
            name = f"{theme}{'-narrow' if narrow else ''}.svg"
            (folder / name).write_text(render(theme, narrow, data), encoding='utf-8', newline='\n')
