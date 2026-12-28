"""Redraws the graphs on my profile from my GitHub contributions. Runs every hour (see .github/workflows/graphs.yml). No packages needed."""
import datetime as D, json, math, os, sys, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..', 'assets')
USER = os.environ.get('PROFILE_USER', 'AlexLee09')
BG, INK, DIM, GRID, AMBER, RED = '#1b1410', '#fff4dc', '#a59384', '#3a2d25', '#f2b441', '#ff5a3c'
GLYPH = json.load(open(os.path.join(HERE, 'letters.json')))


def ask(query, **v):
    r = urllib.request.Request('https://api.github.com/graphql', json.dumps({'query': query, 'variables': v}).encode(),
                               {'Authorization': 'Bearer ' + os.environ['GITHUB_TOKEN'], 'User-Agent': USER})
    a = json.load(urllib.request.urlopen(r, timeout=30))
    if a.get('errors'): sys.exit(f"GitHub said no: {a['errors']}")
    return a['data']['user']['contributionsCollection']


def calendar():
    """The last year as [(date, count)], oldest first, and the all-time total."""
    if len(sys.argv) > 1:
        f = json.load(open(sys.argv[1])); return [(D.date.fromisoformat(d), n) for d, n in f['days']], f['all']
    a = ask('query($u:String!){user(login:$u){contributionsCollection{contributionYears contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}', u=USER)
    total = sum(ask('query($u:String!,$a:DateTime!,$b:DateTime!){user(login:$u){contributionsCollection(from:$a,to:$b){contributionCalendar{totalContributions}}}}',
                    u=USER, a=f'{y}-01-01T00:00:00Z', b=f'{y}-12-31T23:59:59Z')['contributionCalendar']['totalContributions'] for y in a['contributionYears'])
    days = [(D.date.fromisoformat(d['date']), d['contributionCount']) for k in a['contributionCalendar']['weeks'] for d in k['contributionDays']]
    return days, total


def text(s, x, y, size, color=INK, weight=.11, anchor='start'):
    """Words drawn with the same round strokes as the banner. y is the top of a capital letter."""
    gap, w, parts = .24, 0, []
    for c in s:
        if c == ' ':
            w += .42; continue
        parts.append((w, GLYPH[c][1])); w += GLYPH[c][0] + gap
    w -= gap; x -= {'start': 0, 'middle': w / 2, 'end': w}[anchor] * size; k = size / 100
    p = ''.join(f'<path transform="translate({x + a * size:.1f} {y:.1f}) scale({k:.3f})" d="{d}"/>' for a, d in parts)
    return f'<g fill="none" stroke="{color}" stroke-width="{weight * 100:.0f}" stroke-linecap="round" stroke-linejoin="round">{p}</g>'


def card(w, h, label, body, room=0, x=0):
    """room: clear space beside the card, x: how far the card is moved into it. This keeps rows of cards lined up."""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w + room} {h}" role="img" aria-label="{label}">'
            f'<g transform="translate({x} 0)"><rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="15" fill="{BG}" stroke="{GRID}" stroke-width="2"/>{body}</g></svg>\n')


def nice(top):
    """A round step for the scale, with 3 to 5 lines."""
    for m in (1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000, 2000, 5000):
        if top / m <= 4: return m
    return 10000


def bar(x, y, w, h, color, delay, r=5):
    """A bar with a round top that grows from the ground."""
    f = y + h; b = delay; k = f'{b / (b + .7):.3f}'
    return (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{min(r, h / 2, w / 2):.1f}" fill="{color}">'
            f'<animate attributeName="height" dur="{b + .7:.2f}s" values="0;0;{h:.1f}" keyTimes="0;{k};1" calcMode="spline" keySplines="0 0 1 1;.2 .8 .2 1"/>'
            f'<animate attributeName="y" dur="{b + .7:.2f}s" values="{f:.1f};{f:.1f};{y:.1f}" keyTimes="0;{k};1" calcMode="spline" keySplines="0 0 1 1;.2 .8 .2 1"/></rect>')


def year(days, total):
    """My totals, the last 26 weeks as bars, then the last 120 days one by one."""
    W, H, L, R, T, F = 1200, 1020, 48, 1096, 276, 580
    n = [c for _, c in days]; cut = len(days) % 7
    weeks = [(days[i][0], sum(n[i:i + 7])) for i in range(cut, len(n), 7)]; best = max(w for _, w in weeks)
    o = ''
    for k, (a, b) in enumerate([(f'{total:,}', 'all time'), (f'{sum(n):,}', 'last year'), (f'{max(n):,}', 'best day'), (f'{best:,}', 'best week'), (f'{sum(1 for c in n if c):,}', 'active days')]):
        o += text(a, 48 + k * 226, 46, 42, INK, .13) + text(b, 48 + k * 226, 108, 19, DIM, .105)
    # the last 26 weeks
    o += text('contributions per week', L, 180, 26, INK, .115) + text('last 6 months', R, 184, 19, DIM, .105, 'end')
    show = weeks[-26:]; top = max(max(w for _, w in show), 4); step = nice(top); cap = step * math.ceil(top / step); px = (R - L) / len(show); seen = None; last = -99
    for v in range(0, cap + 1, step):
        y = F - v / cap * (F - T)
        o += f'<path d="M{L} {y:.1f}H{R}" stroke="{GRID}" stroke-width="{2 if v == 0 else 1.5}"{"" if v == 0 else ' stroke-dasharray="3 6"'}/>' + text(f'{v:,}', R + 16, y - 9, 18, DIM, .11)
    for i, (d, w) in enumerate(show):
        x = L + i * px; h = w / cap * (F - T); peak = w == top
        if w: o += bar(x + 3, F - max(h, 4), px - 6, max(h, 4), RED if peak else AMBER, i * .03)
        if w >= top * .12: o += text(f'{w:,}', x + px / 2, F - h - 24, 15, INK if peak else DIM, .125, 'middle')
        m = f'{d:%b}'
        if m != seen and i and x - last > 70: o += text(m, x + 4, F + 18, 19, DIM, .105); last = x
        seen = m
    # every day of the last 120, big enough to read
    n4 = n[-120:]; d4 = days[-120:]; T, F = 726, 960; high = max(max(n4), 4); step = nice(high); cap = step * math.ceil(high / step); px = (R - L) / len(n4); seen = None; last = -99
    o += text('contributions per day', L, 648, 26, INK, .115) + text('last 4 months', R, 652, 19, DIM, .105, 'end')
    for v in range(0, cap + 1, step):
        y = F - v / cap * (F - T)
        o += f'<path d="M{L} {y:.1f}H{R}" stroke="{GRID}" stroke-width="{2 if v == 0 else 1.5}"{"" if v == 0 else ' stroke-dasharray="3 6"'}/>' + text(f'{v:,}', R + 16, y - 9, 18, DIM, .11)
    for i, (d, c) in enumerate(d4):
        x = L + i * px; h = c / cap * (F - T)
        if c: o += bar(x + 1.1, F - max(h, 3), px - 2.2, max(h, 3), RED if c == max(n4) else AMBER, i * .008, 3)
        if d.day == 1 and x < R - 40: o += text(f'{d:%b}', x, F + 18, 19, DIM, .105)
    tops = []
    for i in sorted(range(len(n4)), key=lambda i: -n4[i]):
        if n4[i] > high * .15 and all(abs(i - q) * px > 40 for q in tops): tops.append(i)
        if len(tops) == 6: break
    for i in tops: o += text(f'{n4[i]:,}', L + (i + .5) * px, F - n4[i] / cap * (F - T) - 24, 15, INK if n4[i] == max(n4) else DIM, .125, 'middle')
    return card(W, H, f'{sum(n):,} contributions in the last year. My best day was {max(n)} and my best week was {best}', o)


def year_phone(days, total):
    """The same two graphs for a narrow screen: fewer, wider bars and much bigger words."""
    W, H, L, R = 640, 1130, 34, 556; n = [c for _, c in days]
    weeks = [(days[i][0], sum(n[i:i + 7])) for i in range(len(days) % 7, len(n), 7)]; best = max(w for _, w in weeks); o = ''
    for k, (a, b) in enumerate([(f'{total:,}', 'all time'), (f'{sum(n):,}', 'last year'), (f'{max(n):,}', 'best day'), (f'{best:,}', 'best week')]):
        x, y = L + k % 2 * 300, 40 + k // 2 * 120
        o += text(a, x, y, 48, INK, .13) + text(b, x, y + 66, 24, DIM, .11)
    for title, y0, T, F, data, gap in (('per week', 306, 392, 640, weeks[-13:], 5), ('per day', 740, 826, 1060, days[-60:], 1.5)):
        top = max(max(c for _, c in data), 4); step = nice(top); step *= 2 if top / step > 3 else 1; cap = step * math.ceil(top / step); px = (R - L) / len(data); seen = data[0][0].month; last = -99
        o += text('contributions ' + title, L, y0, 32, INK, .115)
        for v in range(0, cap + 1, step):
            y = F - v / cap * (F - T)
            o += f'<path d="M{L} {y:.1f}H{R}" stroke="{GRID}" stroke-width="2"{"" if v == 0 else ' stroke-dasharray="3 7"'}/>' + text(f'{v:,}', R + 12, y - 12, 24 if v < 1000 else 19, DIM, .11)
        for i, (d, c) in enumerate(data):
            x = L + i * px; h = c / cap * (F - T)
            if c: o += bar(x + gap / 2, F - max(h, 4), px - gap, max(h, 4), RED if c == top else AMBER, i * .02 if gap > 2 else i * .01, 5 if gap > 2 else 3)
            if c == top and c: o += text(f'{c:,}', min(x + px / 2, R - 30), F - h - 36, 26, INK, .125, 'middle')
            if d.month != seen and x - last > 80 and x < R - 50: o += text(f'{d:%b}', x, F + 20, 25, DIM, .11); last = x
            seen = d.month
    return card(W, H, f'{sum(n):,} contributions in the last year. My best day was {max(n)} and my best week was {best}', o)


def streak(days):
    a = [n for _, n in days]
    if a and a[-1] == 0: a = a[:-1]          # today isn't over yet
    cur = 0
    for n in reversed(a):
        if not n: break
        cur += 1
    best = run = 0
    for _, n in days:
        run = run + 1 if n else 0; best = max(best, run)
    W, H, r, cx, cy = 592, 300, 88, 160, 150; k = cur / max(best, 1); c = 2 * math.pi * r
    o = (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{GRID}" stroke-width="22"/>' +
         (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{AMBER}" stroke-width="22" stroke-linecap="round" stroke-dasharray="{c * k:.1f} {c * 2:.1f}" transform="rotate(-90 {cx} {cy})">'
          f'<animate attributeName="stroke-dasharray" from="0 {c * 2:.1f}" to="{c * k:.1f} {c * 2:.1f}" dur="1.4s" calcMode="spline" keyTimes="0;1" keySplines=".2 .8 .2 1"/></circle>' if cur else ''))
    o += text(str(cur), cx, cy - 27, 54, INK, .14, 'middle') + text('days in a row', 290, 108, 32, INK, .11) + text(f'best {best}', 290, 168, 29, DIM, .10)
    return card(W, H, f'{cur} days in a row, best {best}', o, 8, 0)


def weekdays(days):
    """How many contributions I make on an average Monday, Tuesday and so on."""
    s = [0] * 7; k = [0] * 7
    for d, c in days: s[d.weekday()] += c; k[d.weekday()] += 1
    a = [x / max(y, 1) for x, y in zip(s, k)]
    W, H = 592, 300; m = max(max(a), .1); hi = a.index(max(a)); o = f'<path d="M36 238H556" stroke="{GRID}" stroke-width="2"/>'
    for i, v in enumerate(a):
        x = 66 + i * 76.6; h = max(3, v / m * 106); b = .1 * i
        o += (f'<rect x="{x - 21:.1f}" y="{238 - h:.1f}" width="42" height="{h:.1f}" rx="3" fill="{RED if i == hi else AMBER}">'
              f'<animate attributeName="height" dur="{b + .6:.2f}s" values="0;0;{h:.1f}" keyTimes="0;{b / (b + .6):.3f};1"/><animate attributeName="y" dur="{b + .6:.2f}s" values="238;238;{238 - h:.1f}" keyTimes="0;{b / (b + .6):.3f};1"/></rect>'
              + text(f'{v:.1f}', x, 238 - h - 32, 22, INK, .12, 'middle') + text('MTWTFSS'[i], x, 252, 25, DIM, .115, 'middle'))
    return card(W, H, 'My average contributions for each day of the week', text('average by weekday', 36, 32, 28, INK, .11) + o, 8, 8)


if __name__ == '__main__':
    days, total = calendar(); assert len(days) > 300, 'GitHub sent too little data, keeping the old graphs'
    for name, draw in (('year', lambda d: year(d, total)), ('year-phone', lambda d: year_phone(d, total)), ('streak', streak), ('weekdays', weekdays)):
        open(os.path.join(OUT, name + '.svg'), 'w', encoding='utf-8').write(draw(days))
    print('drawn', days[0][0], days[-1][0], sum(n for _, n in days))
