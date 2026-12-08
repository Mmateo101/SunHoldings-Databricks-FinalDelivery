"""Builds the three Databricks AI/BI dashboards (.lvdash.json) with the same pages and KPIs as the HTML dashboards (02-04)
and the Power BI project (07):

  Sun Holdings - General.lvdash.json            Sales · Discounts · Tips & voids · Restaurants
  Sun Holdings - Risk.lvdash.json               This week · Employees · Managers · Restaurants
  Sun Holdings - Employee expedient.lvdash.json one page per employee

The SQL lives in datasets.py (same sources and anonymization as the Power BI model). The files hold no workspace host,
warehouse or catalog: the catalog is given when the dashboard is imported (see README.md).
Usage: python build_dashboards.py
"""
import json, os
from datasets import DATASETS

AQUI = os.path.dirname(os.path.abspath(__file__))
DEFAULT_WEEK = '2026-08-13'        # latest full week of the data (Aug 13-19), the one used in the emails and the presentation
DEFAULT_EMPLOYEE = 'E-0295'        # top P1 employee of that week
# Sun Holdings brand (logo: blue -> teal); red / amber only for what needs attention (P1, P2, out of line, same-person voids)
BLUE, TEAL, NAVY, INK, MUTED = '#3B4FA0', '#27B0C8', '#1F2F6B', '#1C2440', '#6B7689'
RED, AMBER, GREY = '#C8414B', '#E39B36', '#B9C3CF'
PRIO_KEY = ('**How to read the priorities.** '
            '**P1 · High**: review first; top 5 % of the week’s risk ranking AND rising or spiking against their own history. '
            '**P2 · Medium**: review next; top 5 % but stable or falling, OR rising while outside the top 5 %. '
            '**P3 · Low**: watch; top 5–10 %, OR a one-week spike outside the top 5 %. '
            '**Risk** = P(fraud | the week’s data). It starts at 3 % for everyone and ranks who to review first; it is not proof.')
THEME = {
    'canvasBackgroundColor': {'light': '#EEF2F8', 'dark': '#121826'},
    'widgetBackgroundColor': {'light': '#FFFFFF', 'dark': '#1B2233'},
    'widgetBorderColor': {'light': '#FFFFFF', 'dark': '#1B2233'},
    'fontColor': {'light': INK, 'dark': '#E6EBF5'},
    'selectionColor': {'light': BLUE, 'dark': '#7CD3E4'},
    'visualizationColors': [BLUE, TEAL, '#7B6FC0', '#1F6F8B', '#8DD3E0', '#5C6B7A', GREY],
    'widgetHeaderAlignment': 'LEFT',
    'widgetCornerRadius': 10,
}
# The logo is not in the repo: deploy.py --logo <file> puts it in the widgets named "*-logo". Without it they show the name.
LOGO_TEXT = (f'<div style="text-align:right;padding-top:14px"><span style="font-size:26px;letter-spacing:4px;color:{NAVY}">'
             f'<b>SUN HOLDINGS</b></span><br/><span style="color:{MUTED}">Applebee’s · discount review</span></div>')
USD = {'type': 'number-currency', 'currencyCode': 'USD', 'abbreviation': 'compact', 'decimalPlaces': {'type': 'max', 'places': 1}}
PCT = {'type': 'number-percent', 'decimalPlaces': {'type': 'max', 'places': 1}}
PCT0 = {'type': 'number-percent', 'decimalPlaces': {'type': 'max', 'places': 0}}
INT = {'type': 'number-plain', 'abbreviation': 'compact', 'decimalPlaces': {'type': 'max', 'places': 1}}


# ---------------------------------------------------------------- datasets
def dataset(key, name=None, where='', order='', columns=None):
    desc, sql = DATASETS[key]
    q = sql + (f"\n{where}" if where else '') + (f"\n{order}" if order else '')
    if where and sql.rstrip().upper().endswith('GROUP BY ALL'):
        q = f"SELECT * FROM (\n{sql}\n) t {where}" + (f"\n{order}" if order else '')
    d = {'name': name or key, 'displayName': desc, 'queryLines': [line + '\n' for line in q.split('\n')]}
    if columns:
        d['columns'] = [{'displayName': n, 'expression': e} for n, e in columns]
    return d


def wrap(key, name, outer):
    """Dataset built on top of another dataset's SQL: SELECT ... FROM (<sql>) t ..."""
    desc, sql = DATASETS[key]
    q = outer.replace('{sql}', sql)
    return {'name': name, 'displayName': desc, 'queryLines': [line + '\n' for line in q.split('\n')]}


# ---------------------------------------------------------------- widgets
class Page:
    def __init__(self, name, title, subtitle):
        self.name, self.title, self.layout, self.y = name, title, [], 0
        self.add({'name': f'{name}-title', 'multilineTextboxSpec': {'lines': [
            f'# <span style="color:{NAVY}">{title}</span>\n\n<span style="color:{MUTED}">{subtitle}</span>']}}, 0, 8, 2)
        self.add({'name': f'{name}-logo', 'multilineTextboxSpec': {'lines': [LOGO_TEXT]}}, 8, 4, 2)
        self.y = 2

    def add(self, widget, x, w, h, y=None):
        self.layout.append({'widget': widget, 'position': {'x': x, 'y': self.y if y is None else y, 'width': w, 'height': h}})

    def text(self, md, h=1, x=0, w=12):
        self.add({'name': f'{self.name}-t{len(self.layout)}', 'multilineTextboxSpec': {'lines': [md]}}, x, w, h)
        self.y += h

    def section(self, label):
        self.text(f'#### <span style="color:{BLUE}">{label}</span>')

    def note(self, md, h=3):
        self.text(f'<span style="color:{MUTED}">{md}</span>', h=h)

    def row(self, items, h):
        x = 0
        for widget, w in items:
            self.add(widget, x, w, h)
            x += w
        assert x == 12, (self.name, x)
        self.y += h

    def json(self):
        return {'name': self.name, 'displayName': self.title, 'pageType': 'PAGE_TYPE_CANVAS', 'layoutVersion': 'GRID_V1', 'layout': self.layout}


_n = [0]


def wid(prefix):
    _n[0] += 1
    return f'{prefix}-{_n[0]}'


def q(ds, fields, disagg=False, orders=None):
    query = {'datasetName': ds, 'fields': [{'name': n, 'expression': e} for n, e in fields], 'disaggregated': disagg}
    if orders:
        query['orders'] = orders
    return [{'name': 'main_query', 'query': query}]


def counter(ds, title, expr, fmt, disagg=False):
    return {'name': wid('kpi'), 'queries': q(ds, [('value', expr)], disagg),
            'spec': {'version': 2, 'widgetType': 'counter',
                     'encodings': {'value': {'fieldName': 'value', 'displayName': title, 'format': fmt}},
                     'frame': {'title': title, 'showTitle': True}}}


def line(ds, title, x, ys, fmt, x_type='temporal', color=None, colors=None):
    fields = [('x', f'`{x}`')] + [(n, e) for n, e, _ in ys] + ([('c', f'`{color}`')] if color else [])
    enc = {'x': {'fieldName': 'x', 'scale': {'type': x_type}, 'axis': {'hideTitle': True}, 'displayName': x}}
    if len(ys) == 1:
        enc['y'] = {'fieldName': ys[0][0], 'displayName': ys[0][2], 'scale': {'type': 'quantitative'}, 'format': fmt}
    else:
        enc['y'] = {'scale': {'type': 'quantitative'}, 'format': fmt, 'fields': [{'fieldName': n, 'displayName': d} for n, _, d in ys]}
    if color:
        enc['color'] = {'fieldName': 'c', 'scale': {'type': 'categorical', **({'mappings': colors} if colors else {})}, 'displayName': color}
    return {'name': wid('line'), 'queries': q(ds, fields),
            'spec': {'version': 3, 'widgetType': 'line', 'encodings': enc, 'frame': {'title': title, 'showTitle': True}}}


def bar(ds, title, cat, value_expr, value_name, fmt, horizontal=True, color=None, colors=None, stack100=False, cat_type='categorical',
        sort_by_value=True):
    fields = [('cat', f'`{cat}`'), ('v', value_expr)] + ([('c', f'`{color}`')] if color else [])
    catenc = {'fieldName': 'cat', 'scale': {'type': cat_type}, 'axis': {'hideTitle': True}, 'displayName': cat}
    if sort_by_value and cat_type == 'categorical':
        catenc['scale']['sort'] = {'by': 'value'}
    valenc = {'fieldName': 'v', 'scale': {'type': 'quantitative'}, 'displayName': value_name, 'format': fmt}
    enc = {'x': valenc, 'y': catenc} if horizontal else {'x': catenc, 'y': valenc}
    if color:
        enc['color'] = {'fieldName': 'c', 'scale': {'type': 'categorical', **({'mappings': colors} if colors else {})}, 'displayName': color}
    spec = {'version': 3, 'widgetType': 'bar', 'encodings': enc, 'frame': {'title': title, 'showTitle': True}}
    if stack100:
        spec['mark'] = {'layout': 'stack-100'}
    return {'name': wid('bar'), 'queries': q(ds, fields), 'spec': spec}


def pie(ds, title, cat, value_expr, fmt, colors=None):
    return {'name': wid('pie'), 'queries': q(ds, [('cat', f'`{cat}`'), ('v', value_expr)]),
            'spec': {'version': 3, 'widgetType': 'pie',
                     'encodings': {'angle': {'fieldName': 'v', 'scale': {'type': 'quantitative'}, 'format': fmt, 'displayName': 'value'},
                                   'color': {'fieldName': 'cat', 'scale': {'type': 'categorical', **({'mappings': colors} if colors else {})},
                                             'displayName': cat},
                                   'label': {'show': True}},
                     'frame': {'title': title, 'showTitle': True}}}


def heatmap(ds, title, x, y, value_expr, fmt):
    return {'name': wid('heat'), 'queries': q(ds, [('x', f'`{x}`'), ('y', f'`{y}`'), ('v', value_expr)]),
            'spec': {'version': 3, 'widgetType': 'heatmap',
                     'encodings': {'x': {'fieldName': 'x', 'scale': {'type': 'categorical'}, 'axis': {'hideTitle': True}, 'displayName': x},
                                   'y': {'fieldName': 'y', 'scale': {'type': 'categorical'}, 'axis': {'hideTitle': True}, 'displayName': y},
                                   'color': {'fieldName': 'v', 'displayName': 'Sales', 'format': fmt,
                                             'scale': {'type': 'quantitative', 'colorRamp': {'mode': 'custom-sequential', 'start': '#EAF4FB', 'end': BLUE}}}},
                     'frame': {'title': title, 'showTitle': True}}}


def table(ds, title, cols):
    """cols: (column, display, format or None)"""
    columns = []
    for c, d, f in cols:
        col = {'fieldName': c, 'displayName': d}
        if f:
            col['format'] = f
        columns.append(col)
    return {'name': wid('table'), 'queries': q(ds, [(c, f'`{c}`') for c, _, _ in cols], disagg=True),
            'spec': {'version': 2, 'widgetType': 'table', 'encodings': {'columns': columns}, 'frame': {'title': title, 'showTitle': True}}}


def filt(title, field, datasets, kind='filter-single-select', default=None, dtype='DATE'):
    queries = [{'name': f'f_{ds}_{field}', 'query': {'datasetName': ds, 'fields': [{'name': field, 'expression': f'`{field}`'}], 'disaggregated': False}}
               for ds in datasets]
    spec = {'version': 2, 'widgetType': kind,
            'encodings': {'fields': [{'fieldName': field, 'displayName': title, 'queryName': x['name']} for x in queries]},
            'frame': {'title': title, 'showTitle': True}}
    if default:
        spec['selection'] = {'defaultSelection': {'values': {'dataType': dtype, 'values': [{'value': default}]}}}
    return {'name': wid('filter'), 'queries': queries, 'spec': spec}


def filters_page(widgets):
    layout, x = [], 0
    for w in widgets:
        layout.append({'widget': w, 'position': {'x': x, 'y': 0, 'width': 4, 'height': 2}})
        x += 4
    return {'name': 'filters', 'displayName': 'Filters', 'pageType': 'PAGE_TYPE_GLOBAL_FILTERS', 'layout': layout}


def dashboard(datasets, pages, filters):
    return {'datasets': datasets, 'pages': [p.json() for p in pages] + [filters_page(filters)], 'uiSettings': {'theme': THEME}}


DOOR_COLORS = [{'value': 'In-store', 'color': BLUE}, {'value': 'To go', 'color': TEAL}, {'value': 'Delivery & online', 'color': GREY}]
PAID_COLORS = [{'value': '1 Card, tip left', 'color': BLUE}, {'value': '2 Card, no tip', 'color': RED},
               {'value': '3 Cash', 'color': TEAL}, {'value': '4 Delivery / other', 'color': GREY}]
PRIO_COLORS = [{'value': 'P1 High', 'color': RED}, {'value': 'P2 Medium', 'color': AMBER}, {'value': 'P3 Low', 'color': GREY}]
MONEY2 = {**USD, 'abbreviation': 'none', 'decimalPlaces': {'type': 'exact', 'places': 2}}
WEEK_NOTE = 'Numbers = the week in the filter panel (default Aug 13–19); trends = every complete week.'


# ================================================================ 1 · General
def general():
    W = 'week_start'
    ds = [dataset('ds_sales'), dataset('ds_sales', 'ds_sales_trend'), dataset('ds_hours'), dataset('ds_codes'), dataset('ds_tips'),
          dataset('ds_tips', 'ds_tips_trend'), dataset('ds_voids'), dataset('ds_rest'), dataset('ds_rest', 'ds_rest_trend')]
    sales = Page('sales', 'Sales', 'How much we sell, through which door, and when. ' + WEEK_NOTE)
    sales.row([(counter('ds_sales', 'Gross sales', 'SUM(`gross_sales`)', USD), 4),
               (counter('ds_sales', 'Checks', 'SUM(`checks`)', INT), 4),
               (counter('ds_sales', 'Average check', 'SUM(`gross_sales`) / SUM(`checks`)', MONEY2), 4)], 3)
    sales.section('Over time and by door')
    sales.row([(line('ds_sales_trend', 'Gross sales per week', W, [('v', 'SUM(`gross_sales`)', 'Gross sales')], USD), 8),
               (pie('ds_sales', 'Where the sales come from', 'door', 'SUM(`gross_sales`)', USD, DOOR_COLORS), 4)], 6)
    sales.section('When we sell')
    sales.row([(heatmap('ds_hours', 'Sales by weekday and hour (darker = more)', 'hour', 'weekday', 'SUM(`gross_sales`)', USD), 12)], 6)

    disc = Page('discounts', 'Discounts', 'How much we give away, on which codes, and whether it is moving. ' + WEEK_NOTE)
    disc.row([(counter('ds_sales', 'Given in discounts', 'SUM(`discount_amount`)', USD), 4),
              (counter('ds_sales', 'Discount share of sales', 'SUM(`discount_amount`) / SUM(`gross_sales`)', PCT), 4),
              (counter('ds_sales', 'Checks with a discount', 'SUM(`discounted_checks`) / SUM(`checks`)', PCT), 4)], 3)
    disc.section('Is it moving?')
    disc.row([(line('ds_sales_trend', 'Discount share of sales per week', W, [('v', 'SUM(`discount_amount`) / SUM(`gross_sales`)', 'Discount share')], PCT), 8),
              (pie('ds_codes', 'Whole check vs one item', 'level', 'SUM(`amount`)', USD, [{'value': 'Whole check', 'color': BLUE}, {'value': 'One item', 'color': TEAL}]), 4)], 6)
    disc.section('Which codes')
    disc.row([(bar('ds_codes', 'Discount codes that cost the most', 'code', 'SUM(`amount`)', 'Amount', USD), 12)], 7)

    tips = Page('tips', 'Tips & voids', 'Do guests who pay by card leave a tip, and why are items voided. ' + WEEK_NOTE)
    tips.row([(counter('ds_tips', 'Card tip rate', 'SUM(`tips`) / SUM(`billed`)', PCT), 4),
              (counter('ds_voids', 'Items voided', 'SUM(`voids`)', INT), 4),
              (counter('ds_voids', 'Voids approved by the same person', "SUM(CASE WHEN `approval` = 'Same person' THEN `voids` ELSE 0 END) / SUM(`voids`)", PCT), 4)], 3)
    tips.section('Tips')
    tips.row([(line('ds_tips_trend', 'Card tip rate per week', W, [('v', 'SUM(`tips`) / SUM(`billed`)', 'Card tip rate')], PCT), 8),
              (bar('ds_tips', 'How guests paid and tipped', 'paid', 'SUM(`payments`)', 'Payments', INT, horizontal=True, sort_by_value=False,
                   color='paid', colors=PAID_COLORS), 4)], 6)
    tips.section('Voids')
    tips.row([(bar('ds_voids', 'Why items were voided', 'reason', 'SUM(`voids`)', 'Voids', INT), 8),
              (pie('ds_voids', 'Who approved the void', 'approval', 'SUM(`voids`)', INT,
                   [{'value': 'Same person', 'color': RED}, {'value': 'Other', 'color': GREY}]), 4)], 6)

    rest = Page('restaurants', 'Restaurants', 'Out of line = discount share above 1.5 × the chain that week. ' + WEEK_NOTE)
    rest.row([(counter('ds_rest', 'Restaurants out of line', 'SUM(CASE WHEN `out_of_line` THEN 1 ELSE 0 END)', INT), 4),
              (counter('ds_rest', 'Chain discount share', 'SUM(`discount_amount`) / SUM(`gross_sales`)', PCT), 4),
              (counter('ds_rest', 'Restaurants with sales', 'COUNT(DISTINCT `restaurant`)', INT), 4)], 3)
    rest.section('Who discounts the most')
    rest.row([(table('ds_rest', 'Restaurants by discount share (highest first)',
                     [('restaurant', 'Restaurant', None), ('discount_share', 'Discount share', PCT), ('chain_share', 'Chain', PCT),
                      ('discount_amount', 'Discounts', USD), ('gross_sales', 'Sales', USD), ('out_of_line', 'Out of line', None)]), 7),
              (line('ds_rest_trend', 'Restaurant vs chain, every week (pick a restaurant in the filter panel)', W,
                    [('v1', 'SUM(`discount_amount`) / SUM(`gross_sales`)', 'Restaurant'), ('v2', 'AVG(`chain_share`)', 'Chain')], PCT), 5)], 8)
    # rest table sorted by discount share
    ds[7] = dataset('ds_rest', order='ORDER BY discount_share DESC')
    filters = [filt('Week (Thu–Wed)', W, ['ds_sales', 'ds_hours', 'ds_codes', 'ds_tips', 'ds_voids', 'ds_rest'], default=DEFAULT_WEEK),
               filt('Restaurant', 'restaurant', ['ds_sales', 'ds_sales_trend', 'ds_hours', 'ds_codes', 'ds_tips', 'ds_tips_trend', 'ds_voids', 'ds_rest_trend'],
                    kind='filter-multi-select')]
    return dashboard(ds, [sales, disc, tips, rest], filters)


# ================================================================ 2 · Risk
def risk():
    W = 'week_start'
    ds = [dataset('ds_emp'),
          dataset('ds_emp', 'ds_flagged', where='WHERE e.priority IN (1, 2)', order='ORDER BY e.priority, e.risk_probability DESC'),
          dataset('ds_emp', 'ds_listed', where='WHERE e.priority IS NOT NULL', order='ORDER BY e.priority, e.risk_probability DESC'),
          dataset('ds_emp', 'ds_emp_trend'),
          dataset('ds_sig', 'ds_sig_high', where='WHERE r.period_weeks = 1 AND r.times_usual >= 2 AND r.employee_id IN '
                  '(SELECT employee_id FROM gold.employee_risk_week x WHERE x.week_start = r.week_start AND x.priority IS NOT NULL)'),
          dataset('ds_mgr', order='ORDER BY g.risk_probability DESC'),
          wrap('ds_mgr', 'ds_mgr_signals', """SELECT week_start, restaurant, signal, sum(high) AS managers_high FROM (
  SELECT week_start, restaurant, stack(4, 'Many approvals per check', high_approvals, 'Approves own discounts', high_self_approval,
    'Approvals on one employee', high_concentration, 'Approves many voids', high_voids) AS (signal, high)
  FROM (
{sql}
  ) m WHERE unusual = 1) GROUP BY ALL"""),
          wrap('ds_emp', 'ds_rest_risk', """SELECT week_start, restaurant, sum(p1) AS p1, sum(p2) AS p2, sum(flagged) AS flagged,
  max(p1) AS has_p1, max(flagged) AS has_flagged FROM (
{sql}
) e GROUP BY ALL ORDER BY p1 DESC, p2 DESC""")]
    # the WHERE of ds_sig_high replaces the base filter: rebuild it cleanly
    ds[4] = wrap('ds_sig', 'ds_sig_high', """SELECT s.* FROM (
{sql}
) s JOIN (
  SELECT m.employee, e.week_start FROM gold.employee_risk_week e JOIN (
    SELECT employee_id, concat('E-', lpad(CAST(row_number() OVER (ORDER BY sha2(concat('stack-overflow-final', CAST(employee_id AS STRING)), 256)) AS STRING), 4, '0')) AS employee
    FROM (SELECT DISTINCT employee_id FROM gold.employee_risk_week)) m USING (employee_id)
  WHERE e.priority IS NOT NULL) l ON l.employee = s.employee AND l.week_start = s.week_start
WHERE s.high = 1""")
    week = Page('this-week', 'This week', 'Who to review first, and why. Week in the filter panel (default Aug 13–19).')
    week.row([(counter('ds_emp', 'P1 · High (review first)', 'SUM(`p1`)', INT), 3),
              (counter('ds_emp', 'P2 · Medium (review next)', 'SUM(`p2`)', INT), 3),
              (counter('ds_emp', 'Employees with risk above 50 %', 'SUM(`above_50`)', INT), 3),
              (counter('ds_mgr', 'Unusual managers', 'SUM(`unusual`)', INT), 3)], 3)
    week.section('Review list')
    week.row([(table('ds_flagged', 'Who goes first and why (P1 and P2)',
                     [('employee', 'Employee', None), ('restaurant', 'Restaurant', None), ('priority', 'Priority', None), ('trend', 'Trend', None),
                      ('risk', 'Risk', PCT0), ('why', 'Why', None)]), 7),
              (bar('ds_emp_trend', 'P1 per week', W, 'SUM(`p1`)', 'P1 employees', INT, horizontal=False, cat_type='temporal', sort_by_value=False), 5)], 8)

    week.note(PRIO_KEY)

    emp = Page('employees', 'Employees', 'Everyone on this week\'s list (P1, P2, P3) and the signals that put them there.')
    emp.row([(counter('ds_listed', 'On the list', 'COUNT(`employee`)', INT), 3),
              (counter('ds_listed', 'Median discount share', 'MEDIAN(`discount_share`)', PCT), 3),
              (counter('ds_listed', 'Their restaurants\' usual', 'MEDIAN(`store_usual`)', PCT), 3),
              (pie('ds_listed', 'Trend against their own history', 'trend', 'COUNT(`employee`)', INT), 3)], 3)
    emp.section('Why they are on the list')
    emp.row([(bar('ds_sig_high', 'What puts them on the list (employees with the signal at 2× their usual or more)', 'signal',
                  'COUNT(DISTINCT `employee`)', 'Employees', INT), 5),
              (table('ds_listed', 'The list',
                     [('employee', 'Employee', None), ('restaurant', 'Restaurant', None), ('priority', 'Priority', None), ('trend', 'Trend', None),
                      ('discount_share', 'Discount share', PCT), ('store_usual', 'Store usual', PCT), ('risk_percentile', 'Risk percentile', PCT0),
                      ('risk', 'Risk', PCT0)]), 7)], 8)

    emp.note(PRIO_KEY)

    mgr = Page('managers', 'Managers', 'Unusual = 3+ of 4 approval signals high (per check, own discounts, one employee, voids).')
    mgr.row([(counter('ds_mgr', 'Unusual managers', 'SUM(`unusual`)', INT), 3),
             (counter('ds_mgr', 'Managers scored', 'COUNT(DISTINCT `manager`)', INT), 3),
             (counter('ds_mgr', 'Discounts approved', 'SUM(`approved_amount`)', {**USD, 'decimalPlaces': {'type': 'max', 'places': 0}}), 3),
             (counter('ds_mgr', 'Approvals', 'SUM(`approvals`)', INT), 3)], 3)
    mgr.section('Manager ranking')
    mgr.row([(table('ds_mgr', 'Manager risk (highest first)',
                    [('manager', 'Manager', None), ('restaurant', 'Restaurant', None), ('manager_risk', 'Manager risk', PCT0), ('high_signals', 'High signals', None),
                     ('approvals', 'Approvals', None), ('own_approvals_share', 'Own approvals', PCT), ('share_to_one_employee', 'To one employee', PCT),
                     ('voids_per_100_checks', 'Voids / 100 checks', {'type': 'number-plain', 'decimalPlaces': {'type': 'max', 'places': 1}})]), 7),
             (bar('ds_mgr_signals', 'What makes the unusual managers unusual', 'signal', 'SUM(`managers_high`)', 'Managers', INT), 5)], 8)

    rst = Page('restaurants', 'Restaurants', 'Where the flagged employees work. Week in the filter panel (default Aug 13–19).')
    rst.row([(counter('ds_rest_risk', 'Restaurants with a P1', 'SUM(`has_p1`)', INT), 4),
             (counter('ds_rest_risk', 'Restaurants with a P1 or P2', 'SUM(`has_flagged`)', INT), 4),
             (counter('ds_mgr', 'Unusual managers there', 'SUM(`unusual`)', INT), 4)], 3)
    rst.section('Where to look')
    rst.row([(table('ds_rest_risk', 'Where the flagged are (most P1 first)',
                    [('restaurant', 'Restaurant', None), ('p1', 'P1', None), ('p2', 'P2', None), ('flagged', 'P1 + P2', None)]), 5),
             (table('ds_flagged', 'Who is flagged at each restaurant (pick a restaurant in Filters)',
                    [('restaurant', 'Restaurant', None), ('employee', 'Employee', None), ('priority', 'Priority', None), ('risk', 'Risk', PCT0),
                     ('why', 'Why', None)]), 7)], 8)
    week_ds = ['ds_emp', 'ds_flagged', 'ds_listed', 'ds_sig_high', 'ds_mgr', 'ds_mgr_signals', 'ds_rest_risk']
    filters = [filt('Week (Thu–Wed)', W, week_ds, default=DEFAULT_WEEK),
               filt('Restaurant', 'restaurant', week_ds[:3] + ['ds_emp_trend', 'ds_mgr', 'ds_mgr_signals', 'ds_rest_risk'], kind='filter-multi-select')]
    return dashboard(ds, [week, emp, mgr, rst], filters)


# ================================================================ 3 · Employee expedient
def expedient():
    W = 'week_start'
    ds = [dataset('ds_emp', order='ORDER BY e.week_start DESC'),
          wrap('ds_emp', 'ds_emp_latest', """SELECT * FROM (
{sql}
) e QUALIFY row_number() OVER (PARTITION BY employee ORDER BY week_start DESC) = 1"""),
          wrap('ds_sig', 'ds_sig_latest', """SELECT * FROM (
{sql}
) s QUALIFY dense_rank() OVER (PARTITION BY employee ORDER BY week_start DESC) = 1 ORDER BY times_usual DESC"""),
          dataset('ds_mgrhist', order='ORDER BY last_date DESC'),
          dataset('ds_ai', order='ORDER BY a.week_start DESC')]
    p = Page('expedient', 'Employee expedient', 'One employee over time: risk, discounts vs their restaurant, managers, AI summary. Search them in the filter panel.')
    p.row([(counter('ds_emp_latest', 'Risk (latest week)', 'MAX(`risk`)', PCT0), 3),
           (table('ds_emp_latest', 'Priority and trend (latest week)',
                  [('priority', 'Priority', None), ('trend', 'Trend', None), ('restaurant', 'Works at', None)]), 5),
           (counter('ds_emp', 'Weeks at P1 or P2', 'SUM(`flagged`)', INT), 2),
           (counter('ds_emp', 'Weeks scored', 'COUNT(`week_start`)', INT), 2)], 3)
    p.section('Over time')
    p.row([(line('ds_emp', 'Risk week by week', W, [('v', 'MAX(`risk`)', 'Risk')], PCT0), 6),
           (line('ds_emp', 'Discount share vs the restaurant\'s usual', W,
                 [('v1', 'MAX(`discount_share`)', 'This employee'), ('v2', 'MAX(`store_usual`)', 'Restaurant usual')], PCT), 6)], 6)
    p.section('What is unusual, and who approved')
    p.row([(table('ds_sig_latest', 'What is unusual (latest week, against their usual level)',
                  [('signal', 'Signal', None), ('observed', 'This week', {'type': 'number-plain', 'decimalPlaces': {'type': 'max', 'places': 0}}),
                   ('expected', 'Usual', {'type': 'number-plain', 'decimalPlaces': {'type': 'max', 'places': 1}}),
                   ('times_usual', '× usual', {'type': 'number-plain', 'decimalPlaces': {'type': 'max', 'places': 1}})]), 6),
           (table('ds_mgrhist', 'Managers over time (who approved their discounts)',
                  [('manager', 'Manager', None), ('restaurant', 'Restaurant', None), ('first_date', 'From', None), ('last_date', 'To', None),
                   ('approvals', 'Approvals', None), ('self_approved', 'Self-approved', None)]), 6)], 6)
    p.section('Week by week')
    p.row([(table('ds_emp', 'Week by week: why they were flagged',
                  [('week_start', 'Week', None), ('priority', 'Priority', None), ('trend', 'Trend', None), ('risk', 'Risk', PCT0),
                   ('discount_share', 'Discount share', PCT), ('checks', 'Checks', None), ('why', 'Why', None)]), 7),
           (table('ds_ai', 'AI summary', [('week_start', 'Week', None), ('ai_summary', 'Summary', None)]), 5)], 7)
    p.note(PRIO_KEY)
    filters = [filt('Search an employee', 'employee', [d['name'] for d in ds], default=DEFAULT_EMPLOYEE, dtype='STRING')]
    return dashboard(ds, [p], filters)


BUILDS = {'Sun Holdings - General': general, 'Sun Holdings - Risk': risk, 'Sun Holdings - Employee expedient': expedient}

if __name__ == '__main__':
    for name, fn in BUILDS.items():
        _n[0] = 0
        d = fn()
        path = os.path.join(AQUI, f'{name}.lvdash.json')
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(d, f, indent=2, ensure_ascii=False)
        print(f'{name}: {len(d["datasets"])} datasets, {sum(len(p["layout"]) for p in d["pages"])} widgets -> {os.path.basename(path)}')
