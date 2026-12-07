"""Generates the report (PBIR) of "Sun Holdings Fraud Analysis": 9 pages = General 1-4, Risk 1-4, Employee expedient.

Same grammar as the HTML dashboards (shared/kit.js) and the team's Power BI / ECAG reports: a dark navigation bar with every
page, a header with the title and the filters, a strip of KPI cards (the first one dark = the hero; shares drawn as a 100 %
bar inside a card), then one row of two big visuals in white frames with a title band. Grey for context, one red for the
focus, values written on the marks.
Usage: python tools/gen_report.py
"""
import json, math, os, shutil, uuid

AQUI = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.normpath(os.path.join(AQUI, '..'))
NAME = 'Sun Holdings Fraud Analysis'
SCH = 'https://developer.microsoft.com/json-schemas/fabric/item/report/definition'

CANVAS, WHITE, INK, MUTED, DARK, BORDER = '#F3EEE8', '#FFFFFF', '#2E2724', '#7A6D64', '#3A2F29', '#E6DDD3'
RED, AMBER, SAND, GREY, OCHRE, GREEN, CREAM = '#B23A2E', '#D48A3A', '#CDBBA7', '#C9C0B7', '#C2873B', '#4F7A4A', '#FAF6F1'
FONT_BOLD = "'Segoe UI Bold', wf_segoe-ui_bold, helvetica, arial, sans-serif"
DEF = {'id': 'default'}
TODOS = {'data': [{'dataViewWildcard': {'matchingOption': 1}}]}

PRIO_KEY = ('P1 · High = review first: top 5% of the week’s risk ranking AND rising or spiking against their own history.   '
            'P2 · Medium = review next: top 5% but stable or falling, OR rising against their own history outside the top 5%.   '
            'P3 · Low = watch: between top 5% and top 10%, OR a one-week spike outside the top 5%.   '
            'Risk = P(fraud | data): it starts at 3% for everyone before the week’s data; it ranks who to review first, it is not proof.')


def nid(*parts):
    return uuid.uuid5(uuid.NAMESPACE_URL, 'sunholdings-rep/' + '/'.join(parts)).hex[:20]


# ---------------------------------------------------------------- expression helpers
def col(t, c):
    return {'Column': {'Expression': {'SourceRef': {'Entity': t}}, 'Property': c}}


def msr(t, m):
    return {'Measure': {'Expression': {'SourceRef': {'Entity': t}}, 'Property': m}}


def lit(v):
    if isinstance(v, bool):
        return 'true' if v else 'false'
    if isinstance(v, int):
        return f'{v}L'
    if isinstance(v, float):
        return f'{v}D'
    return "'" + str(v).replace("'", "''") + "'"


def P(v):
    return {'expr': {'Literal': {'Value': lit(v)}}}


def num(v):
    return {'expr': {'Literal': {'Value': f'{v}D'}}}


def color(c):
    return {'solid': {'color': P(c)}}


def color_fx(field):
    return {'solid': {'color': {'expr': field}}}


def qref(field):
    e = field['Measure'] if 'Measure' in field else field['Column']
    return f"{e['Expression']['SourceRef']['Entity']}.{e['Property']}", e['Property']


def proj(field, display=None):
    q, n = qref(field)
    p = {'field': field, 'queryRef': q, 'nativeQueryRef': n}
    if display:
        p['displayName'] = display
    return p


def _src(field):
    e = field['Measure'] if 'Measure' in field else field['Column']
    return e['Expression']['SourceRef']['Entity'], ('Measure' if 'Measure' in field else 'Column'), e['Property']


def filtro_in(field, valores):
    t, _, c = _src(field)
    return {'Version': 2, 'From': [{'Name': 'f', 'Entity': t, 'Type': 0}],
            'Where': [{'Condition': {'In': {'Expressions': [{'Column': {'Expression': {'SourceRef': {'Source': 'f'}}, 'Property': c}}],
                                            'Values': [[{'Literal': {'Value': lit(v)}}] for v in valores]}}}]}


def filtro_cmp(field, kind, valor):
    """Comparison filter. kind: 0 =, 1 >, 2 >=, 3 <, 4 <=."""
    t, k, c = _src(field)
    return {'Version': 2, 'From': [{'Name': 'f', 'Entity': t, 'Type': 0}],
            'Where': [{'Condition': {'Comparison': {'ComparisonKind': kind,
                                                    'Left': {k: {'Expression': {'SourceRef': {'Source': 'f'}}, 'Property': c}},
                                                    'Right': {'Literal': {'Value': lit(valor)}}}}}]}


def F_in(field, valores):
    return (field, 'Categorical', filtro_in(field, valores))


def F_cmp(field, kind, valor):
    return (field, 'Advanced', filtro_cmp(field, kind, valor))


def sel(field, v):
    return {'data': [{'scopeId': {'Comparison': {'ComparisonKind': 0, 'Left': field, 'Right': {'Literal': {'Value': lit(v)}}}}}]}


def colores(field, mapa):
    return [{'properties': {'fill': color(c)}, 'selector': sel(field, v)} for v, c in mapa.items()]


def measure_colours(measures, cs):
    return [{'properties': {'fill': color(c)}, 'selector': {'metadata': qref(m)[0]}} for m, c in zip(measures, cs)]


# ---------------------------------------------------------------- model fields
WEEK_AXIS = col('Week', 'Week')
WEEK_PICK, STORE, FOCUS = col('Week picker', 'Week'), col('Store', 'Restaurant'), col('Focus restaurant', 'Focus restaurant name')
EMP, MGR = col('Employee', 'Employee'), col('Manager', 'Manager')
DEFAULT_EMPLOYEE = 'E-0295'   # expedient opens on the top P1 of the week of Aug 13 (same default as the Databricks dashboard)
S, PAY, DU, V, EW, MW, SG, MH = 'Sales', 'Payments', 'DiscountUses', 'Voids', 'EmployeeWeek', 'ManagerWeek', 'Signals', 'ManagerHistory'
TREND_COL = {'▲ Rising': RED, '● Spike': AMBER, '— Stable': GREY, '▼ Falling': GREEN, '· New': BORDER, '· n/a': BORDER}

# ---------------------------------------------------------------- layout (1280 x 720)
NAV_H = 34
HEAD_Y = 38
RULE_Y = 98
STRIP_Y, STRIP_H = 106, 110
TOP, Y1 = 224, 684
PX, PW, GAP = 8, 1264, 8


def cols(weights, x=PX, w=PW):
    total = w - GAP * (len(weights) - 1)
    out, xx = [], x
    for i, wt in enumerate(weights):
        ww = round(total * wt / sum(weights)) if i < len(weights) - 1 else x + w - xx
        out.append((xx, ww))
        xx += ww + GAP
    return out


class Page:
    def __init__(self, key, display, title, description):
        self.key, self.display, self.id = key, display, nid(key)
        self.title, self.description = title, description
        self.visuals, self.z = [], 0

    def add(self, key, vtype, x, y, w, h, roles=None, objects=None, vco=None, filters=None, sort=None, sync=None):
        self.z += 1
        v = {'$schema': f'{SCH}/visualContainer/2.4.0/schema.json', 'name': nid(self.key, key),
             'position': {'x': x, 'y': y, 'z': self.z * 100, 'width': w, 'height': h, 'tabOrder': self.z * 100},
             'visual': {'visualType': vtype}}
        if roles:
            v['visual']['query'] = {'queryState': {r: {'projections': ps} for r, ps in roles.items()}}
            if sort:
                v['visual']['query']['sortDefinition'] = {'sort': [{'field': f, 'direction': d} for f, d in sort], 'isDefaultSort': False}
        if objects:
            v['visual']['objects'] = objects
        base = {'title': [{'properties': {'show': P(False)}}], 'background': [{'properties': {'show': P(False)}}],
                'border': [{'properties': {'show': P(False)}}], 'dropShadow': [{'properties': {'show': P(False)}}],
                'visualHeader': [{'properties': {'show': P(False)}}]}
        base.update(vco or {})
        v['visual']['visualContainerObjects'] = base
        v['visual']['drillFilterOtherVisuals'] = True
        if sync:
            v['visual']['syncGroup'] = {'groupName': sync, 'fieldChanges': True, 'filterChanges': True}
        if filters:
            v['filterConfig'] = {'filters': [{'name': nid(self.key, key, str(i)), 'field': f, 'type': tp, 'filter': fd}
                                             for i, (f, tp, fd) in enumerate(filters)]}
        self.visuals.append(v)
        return v

    def text(self, key, x, y, w, h, runs, align='left', grow=True):
        if grow:
            need = 14
            for par in runs:
                pt = max(float(st.get('fontSize', '10pt').replace('pt', '')) for _, st in par)
                px = pt * 1.333
                length = sum(len(t) for t, _ in par) * px * 0.55
                need += max(1, math.ceil(length / max(w - 20, 20))) * px * 1.4
            h = max(h, math.ceil(need))
        pars = [{'textRuns': [{'value': t, 'textStyle': st} for t, st in par], 'horizontalTextAlignment': align} for par in runs]
        return self.add(key, 'textbox', x, y, w, h, objects={'general': [{'properties': {'paragraphs': pars}}]})

    def rect(self, key, x, y, w, h, fill):
        obj = {'shape': [{'properties': {'tileShape': P('rectangle')}, 'selector': DEF}],
               'fill': [{'properties': {'show': P(True), 'fillColor': color(fill), 'transparency': num(0)}, 'selector': DEF}],
               'outline': [{'properties': {'show': P(False)}, 'selector': DEF}]}
        return self.add(key, 'shape', x, y, w, h, objects=obj)

    def card(self, key, x, y, w, h, field, size=22, c=INK, bold=True, units=0, fx=None):
        lab = {'color': color_fx(fx) if fx else color(c), 'fontSize': num(size), 'labelDisplayUnits': num(units)}
        if bold:
            lab['fontFamily'] = P(FONT_BOLD)
        obj = {'labels': [{'properties': lab}], 'categoryLabels': [{'properties': {'show': P(False)}}],
               'wordWrap': [{'properties': {'show': P(True)}}]}
        return self.add(key, 'card', x, y, w, h, roles={'Values': [proj(field)]}, objects=obj)

    def frame(self, key, x, y, w, h, title):
        """White frame with a title band (red marker + bold title); returns the chart area."""
        self.rect(key + '_frame', x, y, w, h, WHITE)
        self.rect(key + '_mark', x + 10, y + 11, 4, 16, RED)
        self.text(key + '_title', x + 18, y + 2, w - 26, 32, [[(title, {'fontWeight': 'bold', 'fontSize': '11pt', 'color': INK})]], grow=False)
        self.rect(key + '_line', x + 10, y + 34, w - 20, 1, BORDER)
        return x + 6, y + 40, w - 12, h - 46

    def chrome(self, slicers, foot):
        self.rect('nav', 0, 0, 1280, NAV_H, DARK)
        self.add('navigator', 'pageNavigator', 4, 2, 1272, NAV_H - 4, objects={
            'shape': [{'properties': {'tileShape': P('rectangle')}, 'selector': DEF}],
            'text': [{'properties': {'fontColor': color(SAND), 'fontSize': num(10), 'bold': P(True)}, 'selector': DEF},
                     {'properties': {'fontColor': color(WHITE)}, 'selector': {'id': 'selected'}},
                     {'properties': {'fontColor': color(WHITE)}, 'selector': {'id': 'hover'}}],
            'fill': [{'properties': {'show': P(True)}},
                     {'properties': {'fillColor': color(DARK), 'transparency': num(0)}, 'selector': DEF},
                     {'properties': {'fillColor': color(RED), 'transparency': num(0)}, 'selector': {'id': 'selected'}}],
            'outline': [{'properties': {'show': P(False)}}],
            'layout': [{'properties': {'orientation': num(0)}}],
            'pages': [{'properties': {'showHiddenPages': P(False), 'showByDefault': P(True)}}]})
        self.rect('head', 0, NAV_H, 1280, RULE_Y - NAV_H, WHITE)
        self.text('title', 14, HEAD_Y, 600, 34, [[(self.title, {'fontWeight': 'bold', 'fontSize': '17pt', 'color': INK})]], grow=False)
        self.text('desc', 14, HEAD_Y + 30, 640, 28, [[(self.description, {'fontSize': '9pt', 'color': MUTED})]], grow=False)
        self.rect('rule', 0, RULE_Y, 1280, 3, RED)
        x = 1272
        for k, field, header, w, single, sync in reversed(slicers):
            x -= w
            obj = {'data': [{'properties': {'mode': P('Dropdown')}}],
                   'header': [{'properties': {'show': P(True), 'text': P(header), 'fontColor': color(MUTED), 'textSize': num(9), 'fontFamily': P(FONT_BOLD)}}],
                   'items': [{'properties': {'fontColor': color(INK), 'background': color(CREAM), 'textSize': num(10)}}],
                   'general': [{'properties': {'selfFilterEnabled': P(True)}}],
                   'selection': [{'properties': {'singleSelect': P(single is not False), 'strictSingleSelect': P(single == 'strict'),
                                                 'selectAllCheckboxEnabled': P(single is False)}}]}
            if k == 'emp':   # open the expedient on one employee (empty would mix everyone): the top P1 of the week of Aug 13
                ent, prop = field['Column']['Expression']['SourceRef']['Entity'], field['Column']['Property']
                obj['general'][0]['properties']['filter'] = {'filter': {
                    'Version': 2, 'From': [{'Name': 'e', 'Entity': ent, 'Type': 0}],
                    'Where': [{'Condition': {'In': {
                        'Expressions': [{'Column': {'Expression': {'SourceRef': {'Source': 'e'}}, 'Property': prop}}],
                        'Values': [[{'Literal': {'Value': f"'{DEFAULT_EMPLOYEE}'"}}]]}}}]}}
            self.add('sl_' + k, 'slicer', x, HEAD_Y + 2, w, 54, roles={'Values': [proj(field, header)]}, objects=obj, sync=sync)
            x -= 10
        self.text('foot', 12, 688, 1256, 30, [[(foot, {'fontSize': '7.5pt', 'color': MUTED})]], grow=False)

    # ---- KPI strip
    def strip(self, items, weights):
        for i, ((x, w), it) in enumerate(zip(cols(weights), items)):
            hero = i == 0
            fill, lab_c, val_c, sub_c = (DARK, SAND, WHITE, BORDER) if hero else (WHITE, MUTED, it.get('color', INK), MUTED)
            k = f'kpi{i}'
            self.rect(k + '_frame', x, STRIP_Y, w, STRIP_H, fill)
            if hero:
                self.rect(k + '_accent', x, STRIP_Y, 5, STRIP_H, RED)
            if isinstance(it['k'], dict):
                self.card(k + '_k', x + 8, STRIP_Y + 2, w - 16, 30, it['k'], size=10, c=lab_c)
            else:
                self.text(k + '_k', x + 10, STRIP_Y + 4, w - 20, 26, [[(it['k'].upper(), {'fontWeight': 'bold', 'fontSize': '8.5pt', 'color': lab_c})]], grow=False)
            if 'bar' in it:
                cat, ys, cs = it['bar']
                roles = {'Y': [proj(m) for m in ys]}
                if cat:
                    roles['Series'] = [proj(cat)]
                dp = colores(cat, cs) if cat else measure_colours(ys, cs)
                obj = {'categoryAxis': [{'properties': {'show': P(False)}}], 'valueAxis': [{'properties': {'show': P(False), 'gridlineShow': P(False)}}],
                       'legend': [{'properties': {'show': P(True), 'position': P('Bottom'), 'showTitle': P(False), 'fontSize': num(8)}}],
                       'labels': [{'properties': {'show': P(True), 'fontSize': num(8), 'color': color(WHITE)}}], 'dataPoint': dp}
                self.add(k + '_bar', 'hundredPercentStackedBarChart', x + 6, STRIP_Y + 28, w - 12, STRIP_H - 32, roles=roles, objects=obj)
            else:
                self.card(k + '_v', x + 6, STRIP_Y + 28, w - 12, 46, it['v'], size=it.get('size', 22), c=val_c, units=it.get('units', 0),
                          fx=it.get('fx'))
                if it.get('s') is not None:
                    if isinstance(it['s'], dict):
                        self.card(k + '_s', x + 6, STRIP_Y + 74, w - 12, 32, it['s'], size=9, c=sub_c, bold=False)
                    else:
                        self.text(k + '_s', x + 10, STRIP_Y + 78, w - 20, 26, [[(it['s'], {'fontSize': '9pt', 'color': sub_c})]], grow=False)


# ---------------------------------------------------------------- charts
def labels(size=9, units=0, prec=None, c=INK, show=True):
    p = {'show': P(show), 'fontSize': num(size), 'color': color(c), 'labelDisplayUnits': num(units)}
    if prec is not None:
        p['labelPrecision'] = num(prec)
    return [{'properties': p}]


def legend(show=True):
    return [{'properties': {'show': P(show), 'position': P('TopRight'), 'showTitle': P(False), 'fontSize': num(8)}}]


def bar(pg, key, area, cat, ys, horizontal=True, fx=None, fill=GREY, colours=None, stacked=False, units=0, prec=None, sort=None,
        filters=None, tooltips=None, cat_size=9):
    x, y, w, h = area
    ys = ys if isinstance(ys, list) else [ys]
    vtype = ('barChart' if stacked else 'clusteredBarChart') if horizontal else ('columnChart' if stacked else 'clusteredColumnChart')
    roles = {'Category': [proj(cat)], 'Y': [proj(m) for m in ys]}
    if tooltips:
        roles['Tooltips'] = [proj(t) for t in tooltips]
    if fx:
        dp = [{'properties': {'fill': color_fx(fx)}, 'selector': TODOS}]
    elif colours:
        dp = measure_colours(ys, colours)
    else:
        dp = [{'properties': {'fill': color(fill)}}]
    obj = {'categoryAxis': [{'properties': {'showAxisTitle': P(False), 'fontSize': num(cat_size), 'labelColor': color(INK)}}],
           'valueAxis': [{'properties': {'show': P(False), 'gridlineShow': P(False)}}],
           'labels': labels(9, units, prec), 'dataPoint': dp, 'legend': legend(len(ys) > 1)}
    return pg.add(key, vtype, x, y, w, h, roles=roles, objects=obj, sort=sort or [(ys[0], 'Descending')], filters=filters)


def line(pg, key, area, ys, cs, cat=WEEK_AXIS, prec=None):
    x, y, w, h = area
    obj = {'legend': legend(len(ys) > 1), 'labels': [{'properties': {'show': P(False)}}],
           'categoryAxis': [{'properties': {'showAxisTitle': P(False), 'fontSize': num(8)}}],
           'valueAxis': [{'properties': {'show': P(True), 'showAxisTitle': P(False), 'fontSize': num(8), 'gridlineShow': P(True), 'gridlineColor': color(BORDER)}}],
           'lineStyles': [{'properties': {'strokeWidth': num(2.5), 'showMarker': P(True)}}], 'dataPoint': measure_colours(ys, cs)}
    return pg.add(key, 'lineChart', x, y, w, h, roles={'Category': [proj(cat)], 'Y': [proj(m) for m in ys]}, objects=obj, sort=[(cat, 'Ascending')])


def heatmap(pg, key, area, value, back, fore):
    x, y, w, h = area
    meta = qref(value)[0]
    obj = {'grid': [{'properties': {'textSize': num(8), 'rowPadding': num(0), 'gridHorizontal': P(True), 'gridVertical': P(True),
                                    'gridHorizontalColor': color(WHITE), 'gridVerticalColor': color(WHITE), 'outlineColor': color(WHITE)}}],
           'columnHeaders': [{'properties': {'fontColor': color(INK), 'backColor': color(WHITE), 'fontSize': num(8), 'bold': P(True), 'alignment': P('Center')}}],
           'rowHeaders': [{'properties': {'fontColor': color(MUTED), 'backColor': color(WHITE), 'fontSize': num(8)}}],
           'values': [{'properties': {'fontSize': num(8)}},
                      {'properties': {'backColor': color_fx(back), 'fontColor': color_fx(fore)}, 'selector': {**TODOS, 'metadata': meta}}],
           'subTotals': [{'properties': {'rowSubtotals': P(False), 'columnSubtotals': P(False)}}]}
    return pg.add(key, 'pivotTable', x, y, w, h, roles={'Rows': [proj(col('Hour', 'Hour'))], 'Columns': [proj(col('Calendar', 'Weekday'))],
                                                        'Values': [proj(value, ' ')]},
                  objects=obj, filters=[F_in(col('Hour', 'In service'), ['Yes'])])


def table(pg, key, area, fields, sort=None, filters=None, fx=None, wrap=True, size=9):
    x, y, w, h = area
    obj = {'grid': [{'properties': {'gridVertical': P(False), 'gridHorizontalColor': color(BORDER), 'rowPadding': num(3), 'textSize': num(size),
                                    'outlineColor': color(BORDER)}}],
           'columnHeaders': [{'properties': {'fontColor': color(WHITE), 'backColor': color(DARK), 'bold': P(True), 'fontSize': num(size), 'wordWrap': P(True)}}],
           'values': [{'properties': {'fontSize': num(size), 'wordWrap': P(wrap), 'fontColorPrimary': color(INK), 'fontColorSecondary': color(INK),
                                      'backColorPrimary': color(WHITE), 'backColorSecondary': color(CREAM)}}],
           'total': [{'properties': {'totals': P(False)}}]}
    for meta, f in (fx or {}).items():
        obj['values'].append({'properties': {'fontColor': color_fx(f)}, 'selector': {**TODOS, 'metadata': meta}})
    return pg.add(key, 'tableEx', x, y, w, h, roles={'Values': [proj(f, d) for f, d in fields]}, objects=obj, sort=sort, filters=filters)


# ---------------------------------------------------------------- slicers
SL_WEEK = ('week', WEEK_PICK, 'Week (Thu–Wed) · empty = latest', 230, True, 'sync_week')
SL_STORE = ('store', STORE, 'Restaurant', 200, False, 'sync_store')
SL_FOCUS = ('focus', FOCUS, 'Focus restaurant · empty = top one', 230, True, 'sync_focus')
SL_PRIO = ('prio', col(EW, 'Priority'), 'Priority', 130, False, 'sync_prio')
SL_EMP = ('emp', EMP, 'Search an employee', 200, 'strict', 'sync_emp')
G_FOOT = 'Source: applebees_semantic (Databricks, read-only) · People and restaurants anonymized · weeks run Thursday to Wednesday · partial weeks are left out of the lines'


def g_page(key, display, title, desc, slicers=(SL_WEEK, SL_STORE)):
    pg = Page(key, display, title, desc)
    pg.chrome(list(slicers), G_FOOT)
    return pg


def r_page(key, display, title, desc, slicers=(SL_WEEK, SL_STORE)):
    pg = Page(key, display, title, desc)
    pg.chrome(list(slicers), PRIO_KEY)
    return pg


def wk_sub():
    return msr('Week', 'Week shown')


# ---------------------------------------------------------------- GENERAL
def g_sales():
    pg = g_page('g_sales', 'General · Sales', 'General · Sales', 'How much did we sell, through which door, and when? Source: semantic.fct_check.')
    pg.strip([{'k': 'Gross sales', 'v': msr(S, 'Gross sales (week)'), 's': msr(S, 'Gross sales (change)')},
              {'k': 'Checks', 'v': msr(S, 'Checks served (week)'), 's': msr(S, 'Checks served (change)')},
              {'k': 'Average check', 'v': msr(S, 'Average check (week)'), 's': msr(S, 'Average check (change)')},
              {'k': 'Where the sales come from', 'bar': (col('Channel', 'Door'), [msr(S, 'Gross sales (week)')],
                                                         {'In-store': DARK, 'To go': OCHRE, 'Delivery & online': SAND})}], [1, 1, 1, 1.7])
    (x1, w1), (x2, w2) = cols([.6, .4])
    bar(pg, 'trend', pg.frame('trend', x1, TOP, w1, Y1 - TOP, 'Sales per week'), WEEK_AXIS, msr(S, 'Gross sales'), horizontal=False,
        fx=msr('Week', 'Week bar colour'), units=1000, sort=[(WEEK_AXIS, 'Ascending')], cat_size=8)
    heatmap(pg, 'heat', pg.frame('heat', x2, TOP, w2, Y1 - TOP, 'When do we sell? (picked week)'), msr(S, 'Gross sales (week)'),
            msr(S, 'Sales heat colour'), msr(S, 'Sales heat text'))
    return pg


def g_discounts():
    pg = g_page('g_disc', 'General · Discounts', 'General · Discounts', 'How much do we give away in discounts, is it normal, and which codes? Source: fct_check, gold.discount_events.')
    pg.strip([{'k': 'Given in discounts', 'v': msr(S, 'Discounts given (week)'), 's': msr(S, 'Discounts given (change)')},
              {'k': 'Share of sales', 'v': msr(S, 'Discount share of sales (week)'), 'color': RED, 's': msr(S, 'Discount share of sales (change)')},
              {'k': 'Checks with a discount', 'v': msr(S, 'Checks with a discount (week)'), 's': msr(S, 'Checks with a discount (change)')},
              {'k': 'Discount on the whole check or on one item', 'bar': (col('Discount', 'Level'), [msr(DU, 'Code amount (week)')],
                                                                          {'Whole check': DARK, 'One item': OCHRE})}], [1, 1, 1, 1.7])
    (x1, w1), (x2, w2) = cols([.56, .44])
    line(pg, 'trend', pg.frame('trend', x1, TOP, w1, Y1 - TOP, 'Share of sales given in discounts, week by week (restaurant vs chain)'),
         [msr(S, 'Discount share (full weeks)'), msr(S, 'Chain discount share (full weeks)')], [RED, GREY])
    bar(pg, 'codes', pg.frame('codes', x2, TOP, w2, Y1 - TOP, 'Which codes cost the most? (picked week, top 10)'), col('Discount', 'Code'),
        msr(DU, 'Top 10 code amount (week)'), fx=msr(DU, 'Code bar colour'), tooltips=[msr(DU, 'Code uses (week)')])
    return pg


def g_tips():
    pg = g_page('g_tips', 'General · Tips & voids', 'General · Tips & voids', 'Do guests tip on card, Olo and gift card (cash tips are not recorded), and why are items voided? Source: silver.payments, silver.voids.')
    pg.strip([{'k': 'Card tip rate', 'v': msr(PAY, 'Card tip rate (week)'), 's': msr(PAY, 'Card tip rate (change)')},
              {'k': 'How guests paid and tipped', 'bar': (col(PAY, 'How the check was paid'), [msr(PAY, 'Payments counted (week)')],
                                                          {'Card, tip left': DARK, 'Card, no tip': RED, 'Cash': SAND, 'Delivery / other': GREY})},
              {'k': 'Items voided', 'v': msr(V, 'Items voided (week)'), 's': msr(V, 'Items voided (change)')},
              {'k': 'Voids approved by the same person', 'v': msr(V, 'Same-person void share (week)'), 'color': RED, 's': msr(V, 'Same-person voids (text)')}],
             [1, 2, 1, 1.1])
    (x1, w1), (x2, w2) = cols([.55, .45])
    line(pg, 'trend', pg.frame('trend', x1, TOP, w1, Y1 - TOP, 'Card tip rate, week by week'), [msr(PAY, 'Card tip rate (full weeks)')], [DARK])
    bar(pg, 'voids', pg.frame('voids', x2, TOP, w2, Y1 - TOP, 'Why were items voided? (picked week, top 10)'), col(V, 'Void reason'),
        msr(V, 'Top 10 void reasons (week)'), fx=msr(V, 'Void bar colour'), tooltips=[msr(V, 'Voided amount (week)')])
    return pg


def g_restaurants():
    pg = g_page('g_rest', 'General · Restaurants', 'General · Restaurants',
                'Who is out of line, and is it every week? Out of line = discounts above 1.5× the chain share of sales.', (SL_WEEK, SL_FOCUS))
    pg.strip([{'k': 'Restaurants out of line', 'v': msr(S, 'Restaurants out of line (text)'), 's': 'discount more than 1.5× the chain'},
              {'k': 'Chain share of sales in discounts', 'v': msr(S, 'Chain discount share (week)'), 's': msr(S, 'Out-of-line threshold (text)')},
              {'k': 'Who gave the discounts', 'bar': (None, [msr(S, 'Discounts by out-of-line restaurants (week)'), msr(S, 'Discounts by everyone else (week)')], [RED, GREY])},
              {'k': 'Focus restaurant rank', 'v': msr(S, 'Focus restaurant rank'), 'color': RED, 's': msr(S, 'Focus restaurant (text)')}], [1, 1, 1.5, 1])
    (x1, w1), (x2, w2) = cols([.42, .58])
    bar(pg, 'rank', pg.frame('rank', x1, TOP, w1, Y1 - TOP, 'Which restaurants discount the most? (top 13)'), STORE,
        msr(S, 'Discount share of sales (week)'), fx=msr(S, 'Restaurant bar colour'), prec=2, cat_size=8,
        filters=[F_cmp(msr(S, 'Restaurant discount rank (week)'), 4, 13)])
    line(pg, 'trend', pg.frame('trend', x2, TOP, w2, Y1 - TOP, 'Is the focus restaurant out of line every week?'),
         [msr(S, 'Focus discount share (full weeks)'), msr(S, 'Out-of-line line (full weeks)'), msr(S, 'Chain discount share (full weeks)')], [DARK, RED, GREY])
    return pg


# ---------------------------------------------------------------- RISK
def r_week():
    pg = r_page('r_week', 'Risk · This week', 'Risk · This week', 'How many employees do we review this week, and who goes first? Source: gold.employee_risk_week, manager_risk_week.')
    pg.strip([{'k': 'Review first (P1)', 'v': msr(EW, 'P1 employees (week)'), 's': msr(EW, 'P1 employees (change)')},
              {'k': 'Review next (P2)', 'v': msr(EW, 'P2 employees (week)'), 'color': AMBER, 's': msr(EW, 'P2 employees (change)')},
              {'k': 'Are the flagged getting worse? (P1 + P2)', 'bar': (col(EW, 'Trend'), [msr(EW, 'Flagged employees (week)')], TREND_COL)},
              {'k': 'Managers approving unusually', 'v': msr(MW, 'Unusual managers (week)'), 's': msr(MW, 'Unusual managers (rule)')}], [1, 1, 1.9, 1.1])
    (x1, w1), (x2, w2) = cols([.6, .4])
    table(pg, 'list', pg.frame('list', x1, TOP, w1, Y1 - TOP, 'Who goes first, and why? (P1 and P2 of the review week)'),
          [(EMP, 'Employee'), (STORE, 'Restaurant'), (msr(EW, 'Priority (week)'), 'Priority'), (msr(EW, 'Trend (week)'), 'Own history'),
           (msr(EW, 'Risk (week)'), 'Risk'), (msr(EW, 'Why (week)'), 'Why')],
          sort=[(msr(EW, 'Risk (week)'), 'Descending')], filters=[F_cmp(msr(EW, 'Flagged (week)'), 0, 1)], size=8,
          fx={f'{EW}.Priority (week)': msr(EW, 'Priority colour (week)')})
    bar(pg, 'p1', pg.frame('p1', x2, TOP, w2, Y1 - TOP, 'Is the review list growing? (P1 · High per week)'), WEEK_AXIS, msr(EW, 'P1 employees per week'),
        horizontal=False, fx=msr('Week', 'Risk week bar colour'), sort=[(WEEK_AXIS, 'Ascending')], cat_size=8)
    return pg


def r_employees():
    pg = r_page('r_emp', 'Risk · Employees', 'Risk · Employees', 'What puts employees on the list, and the full list. Signal ≥ 2× = at least twice the employee’s usual level.',
                (SL_WEEK, SL_STORE, SL_PRIO))
    pg.strip([{'k': 'Employees on the list', 'v': msr(EW, 'Employees on the list (week)'), 's': msr(EW, 'Scored this week (text)')},
              {'k': 'Checks they discount (median)', 'v': msr(EW, 'Median discount share of the listed (week)'), 'color': RED, 's': msr(EW, 'Their restaurants (text)')},
              {'k': 'New on the list or repeating?', 'bar': (None, [msr(EW, 'New on the list (week)'), msr(EW, 'Also listed last week (week)')], [RED, GREY])},
              {'k': 'Most common signal', 'v': msr(SG, 'Most common signal'), 's': msr(SG, 'Most common signal (text)')}], [1, 1, 1.6, 1.2])
    (x1, w1), (x2, w2) = cols([.36, .64])
    bar(pg, 'sig', pg.frame('sig', x1, TOP, w1, Y1 - TOP, 'What puts them on the list?'), col(SG, 'Signal'), msr(SG, 'Listed employees with the signal (week)'),
        fx=msr(SG, 'Signal bar colour'))
    table(pg, 'list', pg.frame('list', x2, TOP, w2, Y1 - TOP, 'The list (P1, P2, P3 of the review week)'),
          [(EMP, 'Employee'), (STORE, 'Restaurant'), (msr(EW, 'Priority (week)'), 'Priority'), (msr(EW, 'Discount share (week)'), 'Discount share'),
           (msr(EW, 'Store usual (week)'), 'Store usual'), (msr(EW, 'Trend (week)'), 'Own history'), (msr(EW, 'Risk (week)'), 'Risk')],
          sort=[(msr(EW, 'Risk (week)'), 'Descending')], filters=[F_cmp(msr(EW, 'Listed (week)'), 0, 1)], size=9, wrap=False,
          fx={f'{EW}.Priority (week)': msr(EW, 'Priority colour (week)')})
    return pg


def r_managers():
    pg = r_page('r_mgr', 'Risk · Managers', 'Risk · Managers', 'Which managers approve unusually, and why? Same Bayesian network with 4 signals; scored = 10+ approvals in the week.')
    pg.strip([{'k': 'Managers approving unusually', 'v': msr(MW, 'Unusual managers (week)'), 's': msr(MW, 'Unusual managers (change)')},
              {'k': 'Managers scored', 'v': msr(MW, 'Managers scored (week)'), 's': '10+ approvals this week'},
              {'k': 'Approvals made by the unusual ones', 'bar': (None, [msr(MW, 'Approvals by unusual managers (week)'), msr(MW, 'Approvals by everyone else (week)')], [RED, GREY])},
              {'k': 'Discounts approved', 'v': msr(MW, 'Discounts approved (week)'), 's': msr(MW, 'Approvals (text)')}], [1, 1, 1.6, 1])
    (x1, w1), (x2, w2) = cols([.6, .4])
    bar(pg, 'top', pg.frame('top', x1, TOP, w1, Y1 - TOP, 'Which managers approve the most unusually? (manager risk, top 10)'), MGR,
        msr(MW, 'Top 10 manager risk (week)'), fx=msr(MW, 'Manager bar colour'),
        tooltips=[msr(MW, 'Approvals of the manager (week)'), msr(MW, 'Share to one employee (week)'), msr(MW, 'Own approvals share (week)'), msr(MW, 'High signals (week)')])
    bar(pg, 'why', pg.frame('why', x2, TOP, w2, Y1 - TOP, 'What makes them unusual? (signals high among the unusual)'), col('Manager signal', 'Signal'),
        msr(MW, 'Unusual managers with the signal (week)'), fill=RED)
    return pg


def r_restaurants():
    pg = r_page('r_rest', 'Risk · Restaurants', 'Risk · Restaurants', 'Where are the flagged employees, and who are they? Pick a focus restaurant (empty = the one with the most P1).',
                (SL_WEEK, SL_FOCUS))
    pg.strip([{'k': 'Restaurants with someone at P1', 'v': msr(EW, 'Restaurants with P1 (week)'), 's': msr(EW, 'Restaurants (text)')},
              {'k': 'Restaurants with P1 or P2', 'v': msr(EW, 'Restaurants with P1 or P2 (week)'), 's': 'this week'},
              {'k': 'Focus restaurant', 'v': msr(EW, 'Focus P1 · P2 (text)'), 'color': RED, 's': msr(EW, 'Focus flagged change')},
              {'k': 'Unusual managers at the focus', 'v': msr(MW, 'Unusual managers at focus (week)'), 's': msr(MW, 'Unusual managers at focus (text)')}], [1, 1, 1.2, 1.2])
    (x1, w1), (x2, w2) = cols([.42, .58])
    bar(pg, 'where', pg.frame('where', x1, TOP, w1, Y1 - TOP, 'Where are the flagged employees? (P1 red, P2 amber)'), STORE,
        [msr(EW, 'P1 employees (week)'), msr(EW, 'P2 employees (week)')], colours=[RED, AMBER], stacked=True, cat_size=8,
        sort=[(msr(EW, 'P1 employees (week)'), 'Descending')], filters=[F_cmp(msr(EW, 'Flag rank (week)'), 4, 14)])
    table(pg, 'who', pg.frame('who', x2, TOP, w2, Y1 - TOP, 'Who is flagged at the focus restaurant?'),
          [(EMP, 'Employee'), (msr(EW, 'Priority (week)'), 'Priority'), (msr(EW, 'Trend (week)'), 'Own history'), (msr(EW, 'Risk (week)'), 'Risk'),
           (msr(EW, 'Why (week)'), 'Why')],
          sort=[(msr(EW, 'Risk (week)'), 'Descending')], filters=[F_cmp(msr(EW, 'Flagged at focus (week)'), 0, 1)], size=8,
          fx={f'{EW}.Priority (week)': msr(EW, 'Priority colour (week)')})
    return pg


# ---------------------------------------------------------------- EXPEDIENT
def expedient():
    pg = r_page('expedient', 'Employee expedient', 'Employee expedient',
                'Who is this employee, who supervises them, and what is unusual? Managers = who approved their discounts (no org chart in the data).',
                (SL_EMP, SL_WEEK))
    pg.strip([{'k': msr('Employee', 'Selected employee'), 'v': msr(EW, 'Expedient risk (text)'), 'size': 18, 'fx': msr(EW, 'Expedient risk colour'),
               's': msr(EW, 'Expedient percentile (text)')},
              {'k': 'Works at', 'v': msr(EW, 'Works at'), 'size': 16, 's': msr(EW, 'Works at (text)')},
              {'k': 'Current manager', 'v': msr(MH, 'Current manager'), 'size': 16, 's': msr(MH, 'Current manager (text)')},
              {'k': 'Against their own history', 'v': msr(EW, 'Own history (week)'), 'size': 16, 's': 'this week vs their earlier weeks'},
              {'k': 'Weeks at P1 or P2', 'v': msr(EW, 'Weeks at P1 or P2 (text)'), 'size': 18, 's': 'scored weeks so far'}], [1.35, 1, 1, 1, 0.9])
    (xa, wa), (xb, wb), (xc, wc) = cols([.27, .46, .27])
    H = Y1 - TOP
    table(pg, 'mgrs', pg.frame('mgrs', xa, TOP, wa, H, 'Who has supervised them?'),
          [(MGR, 'Manager'), (STORE, 'Restaurant'), (col(MH, 'From'), 'From'), (col(MH, 'To'), 'To'), (msr(MH, 'Approvals by manager'), 'Approvals'),
           (col(MH, 'Self-approved'), 'Self')], sort=[(col(MH, 'From'), 'Ascending')], size=8, wrap=False)
    hh, ww = (H - GAP) // 2, (wb - GAP) // 2
    E = lambda m: msr(EW, m)
    line(pg, 'sales', pg.frame('sales', xb, TOP, ww, hh, 'Sales per week vs typical'), [E('Employee sales'), E('Typical sales')], [DARK, GREY])
    line(pg, 'disc', pg.frame('disc', xb + ww + GAP, TOP, wb - ww - GAP, hh, 'Share of checks with a discount'),
         [E('Employee discount share'), E('Their store usual share'), E('Typical discount share')], [DARK, OCHRE, GREY])
    line(pg, 'cash', pg.frame('cash', xb, TOP + hh + GAP, ww, H - hh - GAP, 'Cash or no tip on discounts (×)'), [E('Employee cash ratio'), E('Typical cash ratio')], [DARK, GREY])
    bar(pg, 'risk', pg.frame('risk', xb + ww + GAP, TOP + hh + GAP, wb - ww - GAP, H - hh - GAP, 'Risk each week (Bayesian network)'), WEEK_AXIS,
        E('Employee risk'), horizontal=False, fx=E('Employee risk colour'), sort=[(WEEK_AXIS, 'Ascending')], cat_size=7)
    hs = round(H * .44)
    bar(pg, 'sig', pg.frame('sig', xc, TOP, wc, hs, 'What is unusual this week? (× their usual)'), col(SG, 'Signal'), msr(SG, 'Times usual (week)'),
        fx=msr(SG, 'Signal colour (week)'), prec=2, tooltips=[msr(SG, 'Observed (week)'), msr(SG, 'Expected (week)')], cat_size=8)
    x, y, w, h = pg.frame('check', xc, TOP + hs + GAP, wc, H - hs - GAP, 'What to check')
    pg.text('why_lab', x + 2, y, w - 4, 20, [[('WHY THE MODEL FLAGGED THEM', {'fontWeight': 'bold', 'fontSize': '8pt', 'color': MUTED})]], grow=False)
    pg.card('why', x, y + 18, w, round(h * .42) - 18, E('Why the model flagged them'), size=9, bold=False)
    y2 = y + round(h * .42)
    pg.text('ai_lab', x + 2, y2, w - 4, 20, [[('AI SUMMARY', {'fontWeight': 'bold', 'fontSize': '8pt', 'color': MUTED})]], grow=False)
    pg.card('ai', x, y2 + 18, w, h - round(h * .42) - 18, msr('AIExpedient', 'AI summary (week)'), size=9, bold=False)
    return pg


# ---------------------------------------------------------------- writing
def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write('\n')


RESOURCES = ['ThemeApplebees.json']


def generate():
    rep = os.path.join(PROJECT, f'{NAME}.Report')
    if os.path.isdir(os.path.join(rep, 'definition')):
        def _clear_readonly(func, path, _exc):  # OneDrive marks synced folders read-only
            import stat
            os.chmod(path, stat.S_IWRITE)
            func(path)
        shutil.rmtree(os.path.join(rep, 'definition'), onexc=_clear_readonly)
    d = os.path.join(rep, 'definition')
    write_json(os.path.join(PROJECT, f'{NAME}.pbip'), {
        '$schema': 'https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json',
        'version': '1.0', 'artifacts': [{'report': {'path': f'{NAME}.Report'}}], 'settings': {'enableAutoRecovery': True}})
    write_json(os.path.join(rep, 'definition.pbir'), {
        '$schema': 'https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json',
        'version': '4.0', 'datasetReference': {'byPath': {'path': f'../{NAME}.SemanticModel'}}})
    res = os.path.join(rep, 'StaticResources', 'RegisteredResources')
    os.makedirs(res, exist_ok=True)
    for f in RESOURCES:
        shutil.copy(os.path.join(AQUI, 'resources', f), os.path.join(res, f))
    write_json(os.path.join(d, 'version.json'), {'$schema': f'{SCH}/versionMetadata/1.0.0/schema.json', 'version': '2.0.0'})
    write_json(os.path.join(d, 'report.json'), {
        '$schema': f'{SCH}/report/3.3.0/schema.json',
        'themeCollection': {'customTheme': {'name': 'ThemeApplebees.json', 'reportVersionAtImport': {'visual': '2.4.0', 'report': '3.3.0', 'page': '2.1.0'},
                                            'type': 'RegisteredResources'}},
        'resourcePackages': [{'name': 'RegisteredResources', 'type': 'RegisteredResources',
                              'items': [{'name': f, 'path': f, 'type': 'CustomTheme'} for f in RESOURCES]}],
        'settings': {'useStylableVisualContainerHeader': True, 'exportDataMode': 'AllowSummarized', 'defaultDrillFilterOtherVisuals': True,
                     'allowChangeFilterTypes': True, 'useEnhancedTooltips': True, 'useDefaultAggregateDisplayName': True}})
    pages = [g_sales(), g_discounts(), g_tips(), g_restaurants(), r_week(), r_employees(), r_managers(), r_restaurants(), expedient()]
    write_json(os.path.join(d, 'pages', 'pages.json'), {'$schema': f'{SCH}/pagesMetadata/1.1.0/schema.json',
                                                        'pageOrder': [p.id for p in pages], 'activePageName': pages[0].id})
    for pg in pages:
        pj = {'$schema': f'{SCH}/page/2.1.0/schema.json', 'name': pg.id, 'displayName': pg.display, 'displayOption': 'FitToPage',
              'height': 720, 'width': 1280,
              'objects': {'background': [{'properties': {'color': color(CANVAS), 'transparency': num(0)}}],
                          'outspace': [{'properties': {'color': color('#E9E3DC')}}]}}
        write_json(os.path.join(d, 'pages', pg.id, 'page.json'), pj)
        for v in pg.visuals:
            write_json(os.path.join(d, 'pages', pg.id, 'visuals', v['name'], 'visual.json'), v)
    return pages


DECOR = ('shape', 'textbox', 'image', 'actionButton', 'slicer', 'pageNavigator')

if __name__ == '__main__':
    import desktop_guard
    desktop_guard.check()
    ps = generate()
    print('report generated:', sum(len(p.visuals) for p in ps), 'visuals in', len(ps), 'pages')
    for p in ps:
        charts = [v for v in p.visuals if v['visual']['visualType'] not in DECOR]
        print(f'  {p.display}: {len(charts)} data visuals')
