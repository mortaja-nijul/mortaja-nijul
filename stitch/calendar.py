"""Draws the last year on GitHub as cross-stitch. One stitch is one day.

Runs every day in GitHub Actions and needs only Python. Usage: calendar.py OWNER OUTPUT_FOLDER
"""
import datetime as dt
import json
import os
import pathlib
import sys
import urllib.request

BONE, MUTE, CLOTH, RED = '#f4efe3', '#b9bfdc', '#1b2452', '#e2483d'
THREAD = {'FIRST_QUARTILE': '#8a7440', 'SECOND_QUARTILE': '#c4933a', 'THIRD_QUARTILE': '#f3b63f', 'FOURTH_QUARTILE': '#ffe3a3'}
LETTERS = json.loads(pathlib.Path(__file__).with_name('letters.json').read_text())


def load(owner):
    question = 'query($o:String!){user(login:$o){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date weekday contributionCount contributionLevel}}}}}}'
    request = urllib.request.Request('https://api.github.com/graphql', json.dumps({'query': question, 'variables': {'o': owner}}).encode(),
                                     {'Authorization': f"Bearer {os.environ['GITHUB_TOKEN']}", 'Content-Type': 'application/json'})
    with urllib.request.urlopen(request, timeout=30) as answer:
        data = json.load(answer)
    if data.get('errors'):
        raise SystemExit(data['errors'])
    return data['data']['user']['contributionsCollection']['contributionCalendar']


def write(words, x, y, size, colour):
    out = ''
    for letter in words:
        wide, shape = LETTERS[letter]
        if shape:
            out += f'<path transform="translate({x:.1f} {y}) scale({size / 100})" d="{shape}"/>'
        x += wide * size / 100
    return f'<g fill="{colour}">{out}</g>'


def darker(colour):
    return '#' + ''.join(f'{round(int(colour[i:i + 2], 16) * .72):02x}' for i in (1, 3, 5))


def stitch(x, y, size, colour):
    a, b = size * .17, size * .66
    return (f'<path d="M{x + a:.1f} {y + a:.1f}l{b:.1f} {b:.1f}" stroke="{darker(colour)}"/>'
            f'<path d="M{x + size - a:.1f} {y + a:.1f}l{-b:.1f} {b:.1f}" stroke="{colour}"/>')


def frame(x, y, w, h, colour, width, dash):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="none" stroke="{colour}" stroke-width="{width}" stroke-linecap="round" stroke-dasharray="{dash}"/>'


def draw(calendar, weeks_shown, width, cell, text):
    weeks = calendar['weeks'][-weeks_shown:]
    left = (width - len(weeks) * cell) / 2
    top = 136 + text * 1.5
    height = round(top + 7 * cell + 52)
    total = calendar['totalContributions']
    title = 'My year on GitHub' if weeks_shown > 40 else 'My last six months'
    count = sum(d['contributionCount'] for w in weeks for d in w['contributionDays'])
    line = f"{total if weeks_shown > 40 else count:,} contributions. One stitch is one day, and brighter thread means more work."
    if weeks_shown <= 40:
        line = f'{count:,} contributions. One stitch is one day.'
    body = write(title, left, 78, text * 1.45, BONE) + write(line, left, 78 + text * 1.45, text, MUTE)
    threads, holes, last_month, last_label = '', '', None, -9
    for n, week in enumerate(weeks):
        days = week['contributionDays']
        month = dt.date.fromisoformat(days[0]['date'])
        if month.month != last_month and n - last_label > 2 and n < len(weeks) - 1:
            body += write(month.strftime('%b'), left + n * cell, top - 12, text * .86, MUTE)
            last_label = n
        last_month = month.month
        for day in days:
            x, y = left + n * cell, top + day['weekday'] * cell
            if day['contributionLevel'] in THREAD:
                threads += stitch(x, y, cell, THREAD[day['contributionLevel']])
            else:
                holes += f'M{x + cell / 2:.1f} {y + cell / 2:.1f}h.01'
    today = weeks[-1]['contributionDays'][-1]
    nx, ny = left + (len(weeks) - .2) * cell, top + (today['weekday'] + .8) * cell
    needle = (f'<path d="M{nx - 3:.1f} {ny - 3:.1f}q12 2 8 14" fill="none" stroke="{THREAD["THIRD_QUARTILE"]}" stroke-width="2.500"/>'
              f'<path d="M{nx:.1f} {ny + 9:.1f}l7 -5 14 38z" fill="#dfe4f4"/>')
    label = f'{title}. {line}'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="{label}"><title>{label}</title>'
            '<defs><pattern id="w" width="6" height="6" patternUnits="userSpaceOnUse"><path d="M0 1.5H3M3 4.5H6" stroke="#fff" stroke-opacity=".055"/><path d="M1.5 3V6M4.5 0V3" stroke="#000" stroke-opacity=".16"/></pattern></defs>'
            f'<rect width="{width}" height="{height}" rx="7" fill="{CLOTH}"/><rect width="{width}" height="{height}" rx="7" fill="url(#w)"/>'
            f'<path d="{holes}" stroke="#5a659f" stroke-width="{cell * .2:.1f}" stroke-linecap="round"/><g fill="none" stroke-width="{cell * .25:.1f}" stroke-linecap="round">{threads}</g>'
            + needle + body + frame(12, 12, width - 24, height - 24, RED, 3, '11 8') + frame(21, 21, width - 42, height - 42, BONE, 2.4, '5 9') + '</svg>\n')


if __name__ == '__main__':
    owner, folder = sys.argv[1], pathlib.Path(sys.argv[2])
    year = load(owner)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / 'year.svg').write_text(draw(year, 53, 1200, 20.4, 23))
    (folder / 'year-small.svg').write_text(draw(year, 26, 620, 20.4, 27))
