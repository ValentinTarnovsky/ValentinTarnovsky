"""Draws the last year of GitHub contributions as a field of blocks (assets/contributions-{dark,light}.svg).

GitHub Actions runs it every day with GITHUB_TOKEN. It needs "Private contributions" turned on in the profile
settings: without it the API only returns the public ones, so the script leaves the images as they are.
Local use: python scripts/contributions.py days.json   ([["2026-01-01", 12], ...])
"""
import datetime, json, math, os, sys, urllib.request

LOGIN = 'ValentinTarnovsky'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets')
W, H = 1280, 356
U, V = (22.7, 2.5), (-9.4, 10.2)      # one week to the right, one day towards the viewer
OX, OY = 68, 118                       # far left corner of the field
GAP, TALLEST = .13, 104
THEMES = {
    'dark': dict(ink='#F0F6FC', mute='#9198A1', empty='#1B222C', ramp=['#0F5A2C', '#1B8A3E', '#35B457', '#7CE38B']),
    'light': dict(ink='#1F2328', mute='#59636E', empty='#E6EAEF', ramp=['#A5E3B1', '#5FCB78', '#2DA44E', '#176F33']),
}

def fetch():
    q = '{user(login:"%s"){contributionsCollection{hasAnyRestrictedContributions contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}' % LOGIN
    r = urllib.request.Request('https://api.github.com/graphql', json.dumps({'query': q}).encode(),
                               {'Authorization': 'Bearer ' + os.environ['GITHUB_TOKEN'], 'User-Agent': 'profile-readme'})
    c = json.load(urllib.request.urlopen(r, timeout=30))['data']['user']['contributionsCollection']
    if not c['hasAnyRestrictedContributions']:
        print('Private contributions are hidden in the profile settings; images left unchanged.')
        sys.exit(0)
    return [[d['date'], d['contributionCount']] for w in c['contributionCalendar']['weeks'] for d in w['contributionDays']]

def mix(a, b, t):
    p, q = (([int(c[i:i + 2], 16) for i in (1, 3, 5)]) for c in (a, b))
    return '#' + ''.join('%02X' % round(x + (y - x) * t) for x, y in zip(p, q))

def draw(days, th):
    n = lambda v: ('%.1f' % v).rstrip('0').rstrip('.')
    start = datetime.date.fromisoformat(days[0][0])
    start -= datetime.timedelta(days=start.isoweekday() % 7)
    top = max(c for _, c in days) or 1
    weeks, months = {}, []
    for date, count in days:
        day = datetime.date.fromisoformat(date)
        w, d = divmod((day - start).days, 7)
        weeks.setdefault(w, []).append((d, count))
        if day.day == 1: months.append((w, day.strftime('%b')))
    out = []
    for w in sorted(weeks):
        cols = []
        for d, count in weeks[w]:
            t = math.log1p(count) / math.log1p(top)
            h = 3 if not count else 6 + TALLEST * t ** 2.1
            i = min(int(t * 3), 2)
            c = mix(th['ramp'][i], th['ramp'][i + 1], t * 3 - i) if count else th['empty']
            s = 1 - GAP
            x, y = OX + w * U[0] + d * V[0], OY + w * U[1] + d * V[1]
            ux, uy, vx, vy = U[0] * s, U[1] * s, V[0] * s, V[1] * s
            a = f'M{n(x)} {n(y - h)}l{n(ux)} {n(uy)} {n(vx)} {n(vy)} {n(-ux)} {n(-uy)}z'
            f = f'M{n(x + vx)} {n(y + vy - h)}l{n(ux)} {n(uy)}v{n(h)}l{n(-ux)} {n(-uy)}z'
            r = f'M{n(x + ux)} {n(y + uy - h)}l{n(vx)} {n(vy)}v{n(h)}l{n(-vx)} {n(-vy)}z'
            cols.append(f'<path fill="{c}" d="{a}"/><path fill="{mix(c, "#000000", .24)}" d="{f}"/><path fill="{mix(c, "#000000", .42)}" d="{r}"/>')
        out.append(f'<g style="animation-delay:{w * .055:.2f}s">{"".join(cols)}</g>')
    font = 'font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Noto Sans,Helvetica,Arial,sans-serif"'
    labels = ''.join(f'<text x="{n(OX + w * U[0] + 7 * V[0])}" y="{n(OY + w * U[1] + 7 * V[1] + 26)}">{m}</text>' for w, m in months)
    total = f'{sum(c for _, c in days):,}'
    title = f'{total} contributions in the last year, private repositories included'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img"><title>{title}</title>'
            '<style>g.f>g{animation:w 9s ease-in-out infinite}@keyframes w{0%,11%,100%{transform:none}5%{transform:translateY(-11px)}}'
            '@media (prefers-reduced-motion:reduce){g.f>g{animation:none}}</style>'
            f'<g {font}><text x="2" y="34" font-size="30" font-weight="600" fill="{th["ink"]}">{total} contributions in the last year</text>'
            f'<text x="2" y="66" font-size="22" fill="{th["mute"]}">Private repositories included</text>'
            f'<g font-size="19" fill="{th["mute"]}">{labels}</g></g><g class="f">{"".join(out)}</g></svg>\n')

if __name__ == '__main__':
    data = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else fetch()
    for name, theme in THEMES.items():
        with open(os.path.join(OUT, f'contributions-{name}.svg'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(draw(sorted(data), theme))
