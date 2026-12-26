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

# The blank space before the first letter of the name, relative to the font
# size, so the letter itself lines up with the text above and below it.
NAME_INSET = 0.047
CAP_HEIGHT = 0.686
MONO_CAP_HEIGHT = 0.7
# Character widths, relative to the font size.
MONO_ADVANCE = 0.618
DIGIT_ADVANCE = 0.42


# `margin` surrounds the card, `under_name` and `section` are the space above the
# chart and above the numbers, and `gap` separates lines inside them. All are
# measured between the visible edges of the letters and bars, not their line boxes.
WIDE = {'width': 846, 'margin': 56, 'under_name': 28, 'section': 38, 'gap': 20, 'label_gap': 12,
        'text': 14, 'name': 76, 'chart': 84, 'number': 40, 'month_step': 1}
NARROW = {'width': 358, 'margin': 28, 'under_name': 20, 'section': 26, 'gap': 14, 'label_gap': 10,
          'text': 13, 'name': 43, 'chart': 48, 'number': 28, 'month_step': 2}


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


def name_line(x, y, size):
    """The name, with its capitals starting at y. Returns the drawing and its baseline."""
    baseline = y + size * CAP_HEIGHT
    return text(round(x - size * NAME_INSET, 2), round(baseline, 2), NAME.upper(), 'name', size), baseline


def activity(weeks, x, y, width, height, label_y, month_step):
    """One bar per week, to a true linear scale, from the first active week.

    The current week is in the accent colour. Returns the drawing and that
    week's total.
    """
    totals = [sum(d['contributionCount'] for d in w['contributionDays']) for w in weeks]
    first = next((i for i, total in enumerate(totals) if total), 0)
    # Keep at least half a year, so a quiet spell doesn't stretch a few bars across the card.
    first = min(first, max(0, len(totals) - 26))
    weeks, totals = weeks[first:], totals[first:]
    peak = max(totals) or 1
    bar = width / len(totals) * 0.62
    pitch = (width - bar) / (len(totals) - 1)
    base = y + height
    heights = [max(2, height * total / peak) if total else 0 for total in totals]
    out = [f'<path d="M{x:g} {base + 0.5:g}H{x + width:g}" class="line"/>']
    for i, h in enumerate(heights):
        if h:
            cls = 'bar now' if i == len(heights) - 1 else 'bar'
            out.append(f'<rect x="{x + i * pitch:.2f}" y="{base - h:.2f}" width="{bar:.2f}" height="{h:.2f}" '
                       f'class="{cls}"/>')

    months = [datetime.date.fromisoformat(w['contributionDays'][0]['date']) for w in weeks]
    starts = [i for i, day in enumerate(months) if i == 0 or day.month != months[i - 1].month]
    # A part month at the start only gets a label when there is room before the next one.
    if len(starts) > 1 and starts[1] < 3:
        starts = starts[1:]
    for i in starts[::month_step]:
        if i * pitch < width - 24:
            out.append(text(round(x + i * pitch, 1), label_y, months[i].strftime('%b'), 'muted', 12))

    return ''.join(out), totals[-1]


def stat_row(stats, x, y, label_y, width, size):
    """Numbers over labels, with equal gaps. The last one is set to the right edge."""
    columns = [max(len(label) * 13 * MONO_ADVANCE, len(f'{value:,}') * size * DIGIT_ADVANCE)
               for value, label in stats]
    gap = (width - sum(columns)) / (len(stats) - 1)
    out = []
    for i, ((value, label), column) in enumerate(zip(stats, columns)):
        at, anchor = (x + width, 'end') if i == len(stats) - 1 else (round(x + sum(columns[:i]) + i * gap, 2), 'start')
        out.append(text(at, round(y, 2), f'{value:,}', 'number', size, anchor)
                   + text(at, label_y, label, 'muted', 13, anchor))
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
        stats = [(value, label.replace('repositories', 'repos')) for value, label in stats]
    else:
        stats.insert(3, (data['languages'], 'languages'))

    size = NARROW if narrow else WIDE
    width, margin, gap = size['width'], size['margin'], size['gap']
    inner, right, small = width - 2 * margin, width - margin, size['text']
    cap = small * MONO_CAP_HEIGHT

    y = round(margin + cap, 1)
    body = [text(margin, y, ROLE, 'plain', small), arrow(right, y, 9)]
    if not narrow:
        body.append(text(right - 17, y, SITE, 'muted', small, 'end'))
    name, y = name_line(margin, y + gap, size['name'])
    body.append(name)

    y = round(y + size['under_name'] + cap, 1)
    top = y + gap
    months = round(top + size['chart'] + size['label_gap'] + 12 * MONO_CAP_HEIGHT, 1)
    chart, week = activity(data['weeks'], margin, top, inner, size['chart'], months, size['month_step'])
    body += [text(margin, y, year if narrow else f'{year} in the last year', 'plain', small),
             text(right, y, f'{week} this week', 'accent', small, 'end'), chart]

    y = months + size['section'] + size['number'] * CAP_HEIGHT
    labels = round(y + size['label_gap'] + 13 * MONO_CAP_HEIGHT, 1)
    body.append(stat_row(stats, margin, y, labels, inner, size['number']))
    height = labels + margin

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
        f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1:.0f}" rx="6" '
        f'fill="{colours["bg"]}" stroke="{colours["line"]}"/>{"".join(body)}</svg>\n'
    )


def write_all(data):
    folder = ROOT / 'card'
    folder.mkdir(exist_ok=True)
    for theme in THEMES:
        for narrow in (False, True):
            name = f"{theme}{'-narrow' if narrow else ''}.svg"
            (folder / name).write_text(render(theme, narrow, data), encoding='utf-8', newline='\n')
