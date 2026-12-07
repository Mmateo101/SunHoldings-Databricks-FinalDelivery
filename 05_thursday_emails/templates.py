"""HTML templates of the three Thursday emails (email-safe: tables + inline styles, 600 px wide).

Each email tells one story from top to bottom:
  1. one headline sentence with the main change of the week,
  2. three big numbers (with the change vs last week),
  3. one short list of where to look,
  4. one button.
Used by build_weekly_emails.py (Databricks job) and render_samples.py (demo samples).
"""
from html import escape

INK, MUTED, LINE, RED, AMBER, GREEN, CREAM, BAND = '#2E2724', '#7A6D64', '#E6DDD3', '#B23A2E', '#D48A3A', '#4F7A4A', '#FAF6F1', '#3A2F29'
FONT = "font-family:'Segoe UI',Helvetica,Arial,sans-serif"
PRIO_NAME = {1: 'High', 2: 'Medium', 3: 'Low'}
# the priority rule, same words as the dashboards (shared/kit.js) and the deck
PRIO_LINE = ('P1 High = top 5% of the week and rising or spiking against their own history · P2 Medium = top 5% but stable, or rising · '
             'P3 Low = top 5–10%, or a one-week spike. Risk starts at 3% for everyone before the week’s data.')


def money(v):
    a = abs(v)
    return f'${v / 1e6:.2f}M' if a >= 1e6 else f'${v / 1e3:.1f}K' if a >= 1e4 else f'${v:,.0f}'


def pct(v, d=1):
    return '–' if v is None else f'{v * 100:.{d}f}%'


def change(a, b, pts=False, count=False):
    """(text, sign) of the change vs last week. count=True gives the difference in units (for small counts)."""
    if a is None or b is None or (not b and not count):
        return '', 0
    if count:
        r = a - b
        return (f"{'▲' if r > 0 else '▼' if r < 0 else '='} {abs(r):,.0f} vs last week ({b:,.0f})", (r > 0) - (r < 0))
    r = (a - b) * 100 if pts else (a / b - 1) * 100
    return f"{'▲' if r >= 0 else '▼'} {abs(r):.1f}{' pts' if pts else '%'} vs last week", (1 if r >= 0 else -1)


def _shell(preheader, kicker, headline, body, button, link, footer):
    return f"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>{escape(kicker)}</title></head>
<body style="margin:0;padding:0;background:#F3EEE8">
<span style="display:none;max-height:0;overflow:hidden;opacity:0">{escape(preheader)}</span>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#F3EEE8"><tr><td align="center" style="padding:24px 12px">
<table role="presentation" width="600" cellpadding="0" cellspacing="0" style="width:600px;max-width:100%;background:#FFFFFF;{FONT};color:{INK}">
  <tr><td style="height:5px;background:{RED};font-size:0;line-height:0">&nbsp;</td></tr>
  <tr><td style="padding:22px 32px 0 32px">
    <table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>
      <td style="{FONT};font-size:12px;font-weight:700;letter-spacing:.08em;color:{MUTED};text-transform:uppercase">{escape(kicker)}</td>
      <td align="right" style="{FONT};font-size:12px;color:{MUTED}">Discount Monitor</td></tr></table>
  </td></tr>
  <tr><td style="padding:10px 32px 4px 32px;{FONT};font-size:24px;line-height:1.3;font-weight:700;color:{INK}">{headline}</td></tr>
  {body}
  <tr><td style="padding:22px 32px 26px 32px"><a href="{link}" style="display:inline-block;background:{BAND};color:#FFFFFF;{FONT};font-size:14px;font-weight:600;text-decoration:none;padding:11px 20px;border-radius:3px">{escape(button)} →</a></td></tr>
  <tr><td style="padding:14px 32px 20px 32px;border-top:1px solid {LINE};{FONT};font-size:11.5px;line-height:1.5;color:{MUTED}">{footer}<br>Sun Holdings · Applebee's · sent every Thursday at 9:00 with the week that closed on Wednesday.</td></tr>
</table></td></tr></table></body></html>"""


def _numbers(items):
    """items: [(label, value, change_text, colour)] → one row of big numbers."""
    cells = ''.join(f"""<td width="{100 // len(items)}%" valign="top" style="padding:14px 10px 14px 0">
      <div style="{FONT};font-size:12px;color:{MUTED}">{escape(lab)}</div>
      <div style="{FONT};font-size:26px;font-weight:700;color:{INK};line-height:1.25">{val}</div>
      <div style="{FONT};font-size:12px;font-weight:600;color:{col}">{ch}</div></td>""" for lab, val, ch, col in items)
    return f'<tr><td style="padding:6px 32px 0 32px"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-top:1px solid {LINE};border-bottom:1px solid {LINE}"><tr>{cells}</tr></table></td></tr>'


def _section(title):
    return f'<tr><td style="padding:20px 32px 6px 32px;{FONT};font-size:13px;font-weight:700;letter-spacing:.06em;color:{RED};text-transform:uppercase">{escape(title)}</td></tr>'


def _text(html, size=15, colour=INK):
    return f'<tr><td style="padding:4px 32px 0 32px;{FONT};font-size:{size}px;line-height:1.5;color:{colour}">{html}</td></tr>'


def _bar(label, value, scale, colour, note=''):
    w = max(2, round(380 * min(value / scale, 1)))
    return f"""<tr><td style="padding:3px 32px"><table role="presentation" cellpadding="0" cellspacing="0" width="100%"><tr>
      <td width="120" style="{FONT};font-size:13px;color:{INK}">{escape(label)}</td>
      <td><table role="presentation" cellpadding="0" cellspacing="0"><tr><td style="width:{w}px;height:16px;background:{colour};font-size:0">&nbsp;</td>
      <td style="padding-left:8px;{FONT};font-size:13px;font-weight:700;color:{INK};white-space:nowrap">{note}</td></tr></table></td></tr></table></td></tr>"""


def _good_bad(sign, good_up=True):
    return MUTED if sign == 0 else (GREEN if (sign > 0) == good_up else RED)


# --------------------------------------------------------------------------- store manager
def store_manager(d, link='#'):
    """d: store, week, sales, sales_prev, checks, checks_prev, avg, avg_prev, disc, disc_prev, rate, rate_prev, chain_rate, codes [(name, amount, uses)]"""
    s_txt, s_sign = change(d['sales'], d['sales_prev'])
    d_txt, d_sign = change(d['disc'], d['disc_prev'])
    above = d['rate'] > d['chain_rate']
    verb = 'more' if s_sign > 0 else 'less'
    headline = (f"{escape(d['store'])} sold {money(d['sales'])} last week, {abs(d['sales'] / d['sales_prev'] - 1) * 100:.0f}% {verb} than the week before."
                if d['sales_prev'] else f"{escape(d['store'])} sold {money(d['sales'])} last week.")
    story = (f"Discounts went {'up' if d_sign > 0 else 'down'} to <b>{money(d['disc'])}</b>: <b>{pct(d['rate'], 1)}</b> of sales, "
             f"{'above' if above else 'below'} the chain's {pct(d['chain_rate'], 1)}.")
    body = _text(story) + _numbers([
        ('Gross sales', money(d['sales']), s_txt, _good_bad(s_sign)),
        ('Checks', f"{d['checks']:,.0f}", *(lambda t: (t[0], _good_bad(t[1])))(change(d['checks'], d['checks_prev']))),
        ('Given in discounts', money(d['disc']), d_txt, _good_bad(d_sign, good_up=False))])
    sc = max(d['rate'], d['chain_rate']) * 1.15
    body += _section('Your discounts vs the chain')
    body += _bar(d['store'], d['rate'], sc, RED if above else BAND, pct(d['rate'], 2))
    body += _bar('Chain average', d['chain_rate'], sc, '#CDBBA7', pct(d['chain_rate'], 2))
    if d.get('codes'):
        body += _section('Codes that cost the most')
        body += _text('<br>'.join(f"<b>{i + 1}. {escape(n)}</b> &nbsp;{money(a)} <span style='color:{MUTED}'>· {u:,.0f} uses</span>" for i, (n, a, u) in enumerate(d['codes'])), 14)
    subject = f"{d['store']} · your week ({d['week']})"
    pre = f"Sales {s_txt.split(' vs')[0]} · discounts {pct(d['rate'], 1)} of sales"
    return subject, _shell(pre, f"Your week · {d['week']}", headline, body, 'Open the General dashboard', link,
                           'You see your own restaurant only. Questions about employees go to your regional manager.')


# --------------------------------------------------------------------------- regional manager
def regional_manager(d, link='#'):
    """d: region, week, people [(id, store, priority, risk, trend, why)], p1, p1_prev, managers [(id, store, risk, approvals, to_one)]"""
    n = len([p for p in d['people'] if p[2] == 1])
    n2 = len(d['people']) - n
    headline = (f"Review {n} employee{'s' if n != 1 else ''} first this week{f', then {n2} more' if n2 else ''}." if n
                else 'Nobody in your restaurants reached P1 High this week.')
    body = _text(f"P1 High in your restaurants: <b>{d['p1']}</b> this week, {d['p1_prev']} last week. Ordered by priority and risk; each ID opens the employee's expedient.", 14, MUTED)
    body += _section('Review first')
    rows = ''
    for eid, st, pr, risk, trend, why in d['people']:
        col = RED if pr == 1 else AMBER
        rows += f"""<tr><td style="padding:10px 0;border-bottom:1px solid {LINE}">
          <table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>
            <td style="{FONT};font-size:15px"><a href="{link}" style="color:{INK};font-weight:700;text-decoration:underline">{escape(eid)}</a>
              <span style="margin-left:6px;color:{col};font-size:12px;font-weight:700">P{pr} {PRIO_NAME[pr].upper()}</span>
              <span style="color:{MUTED};font-size:13px"> · {escape(st)}{' · ▲ rising' if trend == 'rising' else ''}</span></td>
            <td align="right" style="{FONT};font-size:22px;font-weight:700;color:{col}">{pct(risk, 0)}</td></tr>
            <tr><td colspan="2" style="{FONT};font-size:13px;line-height:1.45;color:{INK};padding-top:2px">{escape(why)}</td></tr></table></td></tr>"""
    body += f'<tr><td style="padding:0 32px"><table role="presentation" width="100%" cellpadding="0" cellspacing="0">{rows}</table></td></tr>'
    if d.get('managers'):
        body += _section('Managers to watch')
        body += _text('<br>'.join(f"<b>{escape(m)}</b> · {escape(st)} &nbsp;<span style='color:{RED};font-weight:700'>{pct(r, 0)}</span> "
                                  f"<span style='color:{MUTED}'>· {a:,.0f} approvals, {pct(c, 0)} to one employee</span>" for m, st, r, a, c in d['managers']), 14)
    subject = f"Employees to review first · week of {d['week']}"
    pre = f"{n} at P1 High · {d['region']}"
    return subject, _shell(pre, f"Review list · {d['week']}", headline, body, 'Open the Risk dashboard', link,
                           PRIO_LINE + '<br>The risk ranks who to look at first; it is not proof of fraud. Read the expedient and talk with the employee before acting.')


# --------------------------------------------------------------------------- upper management
def upper_management(d, link='#'):
    """d: week, sales, sales_prev, disc, disc_prev, rate, rate_prev, p1, p1_prev, rising, managers_unusual, places [(store, p1)]"""
    s_txt, s_sign = change(d['sales'], d['sales_prev'])
    r_txt, r_sign = change(d['rate'], d['rate_prev'], pts=True)
    headline = (f"Sales {'rose' if s_sign > 0 else 'fell'} {abs(d['sales'] / d['sales_prev'] - 1) * 100:.1f}%; "
                f"employees to review went from {d['p1_prev']} to {d['p1']}.")
    body = _text(f"The chain sold <b>{money(d['sales'])}</b> and gave <b>{money(d['disc'])}</b> in discounts "
                 f"({pct(d['rate'], 2)} of sales). {d['rising']} employees are rising against their own history and "
                 f"{d['managers_unusual']} managers approve unusually.")
    p_txt, p_sign = change(d['p1'], d['p1_prev'], count=True)
    body += _numbers([('Gross sales', money(d['sales']), s_txt, _good_bad(s_sign)),
                      ('Discount rate', pct(d['rate'], 2), r_txt, _good_bad(r_sign, good_up=False)),
                      ('Employees to review', f"{d['p1']}", p_txt, _good_bad(p_sign, good_up=False))])
    if d.get('places'):
        body += _section('Where to look')
        top = max(p for _, p in d['places'])
        for st, p in d['places']:
            body += _bar(st, p, top * 1.25, RED, f"{p} at P1 High")
    subject = f"Week summary · {d['week']}"
    pre = f"Sales {s_txt.split(' vs')[0]} · {d['p1']} employees to review"
    return subject, _shell(pre, f"Week summary · {d['week']}", headline, body, 'Open the dashboards', link,
                           PRIO_LINE + '<br>No individual names: regional managers run the reviews.')
