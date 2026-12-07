"""Generates the report (PBIR) of the Applebee's Discount Dashboard: a cover with a page navigator and ten pages.

Presentation copied from the user's Power BI projects (Tablero Egresados / Inscritos, gen_reporte.py): white header with
the page title and logos, a menu button back to the cover, a narrow band of synced filters, KPI cards in a narrow left
column, 2-3 charts per row in white frames, clean matrices, a footer with source and refresh time. Colours are new:
warm neutrals with one red for risk (Applebee's / Sun Holdings). Text in English; every chart and KPI title is a question.
Usage: python tools_applebees/gen_report.py
"""
import json, math, os, shutil, sys, uuid

AQUI = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.normpath(os.path.join(AQUI, '..'))
SCH = 'https://developer.microsoft.com/json-schemas/fabric/item/report/definition'

# ---------------------------------------------------------------- palette
CANVAS, WHITE, INK, MUTED, BAND, BORDER = '#F3EEE8', '#FFFFFF', '#2E2724', '#7A6D64', '#3A2F29', '#E6DDD3'
RED, AMBER, SAND, GREY = '#B23A2E', '#D48A3A', '#CDBBA7', '#B5AAA0'
CHECK, ITEM = '#4F5B66', '#C2873B'          # check-level visuals vs item-level visuals
CAT = ['#4F5B66', '#C2873B', '#8C9A7E', '#9C6B4E', '#D9BFA0', '#6E7F8D', '#B5AAA0']
CREAM = '#FAF6F1'
GREEN = '#6B8F5E'
FONT_BOLD = "'Segoe UI Bold', wf_segoe-ui_bold, helvetica, arial, sans-serif"
FONT = "'Segoe UI', wf_segoe-ui_normal, helvetica, arial, sans-serif"
DEF = {'id': 'default'}
TODOS = {'data': [{'dataViewWildcard': {'matchingOption': 1}}]}


def nid(*parts):
    return uuid.uuid5(uuid.NAMESPACE_URL, 'applebees-rep/' + '/'.join(parts)).hex[:20]


# ---------------------------------------------------------------- expressions (same helpers as gen_reporte.py)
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
    """Comparison filter on a measure or column. kind: 0 =, 1 >, 2 >=, 3 <, 4 <=."""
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


# ---------------------------------------------------------------- model fields used by the report
S, PAY, DU, V = 'Sales', 'Payments', 'DiscountUses', 'Voids'
CAL_DATE, CAL_WEEK, CAL_MONTH, WEEKDAY = col('Calendar', 'Date'), col('Calendar', 'Week'), col('Calendar', 'Month'), col('Calendar', 'Weekday')
STORE, CHANNEL, RC = col('Store', 'Store'), col('Channel', 'Channel'), col('Channel', 'Revenue center')
HOUR, IN_SERVICE = col('Hour', 'Hour'), col('Hour', 'In service')
TIME_UNIT = col('Time unit', 'Time unit')
CODE, LEVEL, CONF = col('Discount', 'Code'), col('Discount', 'Level'), col('Discount', 'Meaning confidence')
REVIEW_WEEK = col('Review weeks', 'Review week')
EMPLOYEE = col('Employee', 'Employee')
PRIORITY = col('ReviewList', 'Priority')
RC_COL = dict(zip(['In-Store', 'To Go', 'Online', 'DoorDash', 'Uber Eats', 'Other delivery & catering'], CAT))
PRIO_COL = {'1 · High': RED, '2 · Medium': AMBER, '3 · Watch': SAND}
STATUS_COL = {'Outlier': RED, 'Within range': GREY}
CONF_COL = {'Confirmed': CHECK, 'Partial': SAND, 'Not found online': RED}
KEY_CODES = ['FREEAPP', 'MANAGER', 'EMP 50', 'SERVERERR', 'KITCHNERR', 'TASTE']

# ---------------------------------------------------------------- layout (1280 x 720)
HEAD_H, BAND_Y, BAND_H = 64, 67, 64
Y0, Y1 = 139, 684                # content area
KX, KW = 8, 212                  # KPI column
CX, CW = 228, 1044               # charts area
GAP = 8


def cols(weights, x=CX, w=CW):
    """Splits the charts area into columns with the given weights: [(x, w), ...]."""
    total = w - GAP * (len(weights) - 1)
    out, xx = [], x
    for i, wt in enumerate(weights):
        ww = round(total * wt / sum(weights)) if i < len(weights) - 1 else x + w - xx
        out.append((xx, ww))
        xx += ww + GAP
    return out


def rows(heights=(1, 1), y=Y0, h=Y1 - Y0):
    total = h - GAP * (len(heights) - 1)
    out, yy = [], y
    for i, ht in enumerate(heights):
        hh = round(total * ht / sum(heights)) if i < len(heights) - 1 else y + h - yy
        out.append((yy, hh))
        yy += hh + GAP
    return out


class Page:
    def __init__(self, key, display, title=None, description=None, filters=None, note=None):
        self.key, self.display, self.id = key, display, nid(key)
        self.title, self.description, self.note = title or display, description, note
        self.visuals, self.filters, self.z = [], filters or [], 0
        self.background = None

    def add(self, key, vtype, x, y, w, h, roles=None, objects=None, vco=None, filters=None, sort=None, hidden=False, sync=None, extra=None):
        self.z += 1
        v = {'$schema': f'{SCH}/visualContainer/2.4.0/schema.json', 'name': nid(self.key, key),
             'position': {'x': x, 'y': y, 'z': self.z * 100, 'width': w, 'height': h, 'tabOrder': self.z * 100},
             'visual': {'visualType': vtype}}
        if roles:
            v['visual']['query'] = {'queryState': {r: (ps if isinstance(ps, dict) else {'projections': ps}) for r, ps in roles.items()}}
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
        if extra:
            v['visual'].update(extra)
        if filters:
            v['filterConfig'] = {'filters': [{'name': nid(self.key, key, str(i)), 'field': f, 'type': tp, 'filter': fd}
                                             for i, (f, tp, fd) in enumerate(filters)]}
        if hidden:
            v['isHidden'] = True
        self.visuals.append(v)
        return v['name']

    # ---- pieces
    def text(self, key, x, y, w, h, runs, align='left'):
        """runs: paragraphs, each a list of (text, style). Height grows so the text never scrolls (as in gen_reporte.py)."""
        need = 14
        for par in runs:
            pt = max(float(st.get('fontSize', '10pt').replace('pt', '')) for _, st in par)
            px = pt * 1.333
            length = sum(len(t) for t, _ in par) * px * 0.55
            need += max(1, math.ceil(length / max(w - 20, 20))) * px * 1.4
        h = max(h, math.ceil(need))
        pars = [{'textRuns': [{'value': t, 'textStyle': st} for t, st in par], 'horizontalTextAlignment': align} for par in runs]
        return self.add(key, 'textbox', x, y, w, h, objects={'general': [{'properties': {'paragraphs': pars}}]})

    def rect(self, key, x, y, w, h, fill, outline=None):
        obj = {'shape': [{'properties': {'tileShape': P('rectangle')}, 'selector': DEF}],
               'fill': [{'properties': {'show': P(True), 'fillColor': color(fill), 'transparency': num(0)}, 'selector': DEF}],
               'outline': [{'properties': {'show': P(bool(outline)), **({'lineColor': color(outline), 'weight': num(1)} if outline else {})}, 'selector': DEF}]}
        return self.add(key, 'shape', x, y, w, h, objects=obj)

    def image(self, key, x, y, w, h, file):
        return self.add(key, 'image', x, y, w, h, objects={'general': [{'properties': {'imageUrl': {'expr': {'ResourcePackageItem': {
            'PackageName': 'RegisteredResources', 'PackageType': 1, 'ItemName': file}}}}}],
            'imageScaling': [{'properties': {'imageScalingType': P('Fit')}}]})

    def number(self, key, x, y, w, h, field, size=22, value_color=INK, units=0, label=False):
        obj = {'labels': [{'properties': {'color': color(value_color), 'fontSize': num(size), 'fontFamily': P(FONT_BOLD), 'labelDisplayUnits': num(units)}}],
               'categoryLabels': [{'properties': {'show': P(label), 'color': color(MUTED), 'fontSize': num(8)}}]}
        return self.add(key, 'card', x, y, w, h, roles={'Values': [proj(field)]}, objects=obj)

    def text_card(self, key, x, y, w, h, field, size=10, txt=INK, bold=True):
        obj = {'labels': [{'properties': {'color': color(txt), 'fontSize': num(size), 'fontFamily': P(FONT_BOLD if bold else FONT)}}],
               'categoryLabels': [{'properties': {'show': P(False)}}], 'wordWrap': [{'properties': {'show': P(True)}}]}
        return self.add(key, 'card', x, y, w, h, roles={'Values': [proj(field)]}, objects=obj)

    def frame(self, key, x, y, w, h, title, right=0):
        """White frame with a centred question as title; returns the chart area (x, y, w, h)."""
        self.rect(key + '_frame', x, y, w, h, WHITE)
        self.text(key + '_title', x + 8 + right, y + 2, w - 16 - 2 * right, 30,
                  [[(title, {'fontWeight': 'bold', 'fontSize': '11pt', 'color': INK, 'fontFamily': 'Segoe UI'})]], align='center')
        return x + 6, y + 36, w - 12, h - 42

    def chrome(self, band_fields):
        """Header (title, one-line description, menu button, logos), filter band and footer."""
        self.rect('head', 0, 0, 1280, HEAD_H, WHITE)
        self.text('title', 16, 2, 900, 34, [[(self.title, {'fontWeight': 'bold', 'fontSize': '17pt', 'color': INK, 'fontFamily': 'Segoe UI'})]])
        if self.description:
            self.text('desc', 16, 34, 940, 28, [[(self.description, {'fontSize': '9pt', 'color': MUTED})]])
        self.rect('head_line', 0, HEAD_H, 1280, 3, RED)
        menu_button(self, 1000, 12)
        self.image('logo_app', 1052, 5, 100, 54, 'applebees.png')
        self.image('logo_sun', 1160, 17, 108, 30, 'sun_holdings.png')
        self.rect('band', 0, BAND_Y, 1280, BAND_H, BAND)
        band(self, band_fields)
        self.text_card('footer', 12, 690, 760, 26, msr('Calendar', 'Footer'), size=8, txt=MUTED, bold=False)
        if self.note:
            self.text('note', 760, 688, 512, 30, [[(self.note, {'fontSize': '7.5pt', 'color': MUTED})]], align='right')


# ---------------------------------------------------------------- shared visuals
def menu_button(pg, x, y):
    """Menu icon + transparent action button that goes back to the cover (as the menu button of Inscritos/Egresados)."""
    pg.image('menu_ico', x + 4, y + 4, 32, 32, 'menu_ink.png')
    obj = {'icon': [{'properties': {'show': P(False)}}], 'text': [{'properties': {'show': P(False)}}],
           'outline': [{'properties': {'show': P(False)}}],
           'fill': [{'properties': {'show': P(True)}}, {'properties': {'fillColor': color(INK), 'transparency': num(100)}, 'selector': DEF},
                    {'properties': {'fillColor': color(INK), 'transparency': num(88)}, 'selector': {'id': 'hover'}}]}
    pg.add('menu_btn', 'actionButton', x, y, 40, 40, objects=obj,
           vco={'visualLink': [{'properties': {'show': P(True), 'type': P('PageNavigation'), 'navigationSection': P(COVER), 'tooltip': P('Cover')}}]})


SLICERS = {  # key: (field, header, width, mode, single select, sync group, default)
    'date': (CAL_DATE, 'Business date', 300, 'Between', False, 'sync_date', None),
    'weekday': (WEEKDAY, 'Day of week', 170, 'Dropdown', False, 'sync_weekday', None),
    'store': (STORE, 'Store', 240, 'Dropdown', False, 'sync_store', None),
    'channel': (CHANNEL, 'Channel', 190, 'Dropdown', False, 'sync_channel', None),
    'week': (REVIEW_WEEK, 'Review week (Thu–Wed)', 240, 'Dropdown', False, 'sync_review_week', None),
    'employee': (EMPLOYEE, 'Employee', 420, 'Dropdown', True, 'sync_employee', None),
}


def band(pg, keys):
    total = sum(SLICERS[k][2] for k in keys) + 10 * (len(keys) - 1)
    x = round((1280 - total) / 2)
    for k in keys:
        field, header, w, mode, single, sync, default = SLICERS[k]
        obj = {'data': [{'properties': {'mode': P(mode)}}],
               'header': [{'properties': {'show': P(True), 'text': P(header), 'fontColor': color(WHITE), 'textSize': num(10), 'fontFamily': P(FONT_BOLD)}}],
               'items': [{'properties': {'fontColor': color(INK), 'background': color(WHITE), 'textSize': num(10)}}],
               'general': [{'properties': {'selfFilterEnabled': P(True)}}]}
        if mode == 'Between':
            obj['date'] = [{'properties': {'fontColor': color(INK), 'background': color(WHITE)}}]
            obj['slider'] = [{'properties': {'color': color(SAND)}}]
            obj.pop('general')
        else:
            obj['selection'] = [{'properties': {'singleSelect': P(single), 'strictSingleSelect': P(single), 'selectAllCheckboxEnabled': P(not single)}}]
        pg.add('sl_' + k, 'slicer', x, BAND_Y + 4, w, BAND_H - 8, roles={'Values': [proj(field, header)]}, objects=obj, sync=sync)
        x += w + 10


def kpi_column(pg, items, units=0):
    """KPI cards in the narrow left column: question on top (centred), big number below. items: (question, field, colour[, units])."""
    n = len(items)
    h = (Y1 - Y0 - GAP * (n - 1)) / n
    for i, it in enumerate(items):
        q, field, c = it[:3]
        units_ = it[3] if len(it) > 3 else units
        y = round(Y0 + i * (h + GAP))
        hh = round(h)
        pg.rect(f'kpi{i}_frame', KX, y, KW, hh, WHITE)
        size_q = '9pt' if n <= 5 else '8.5pt'
        pg.text(f'kpi{i}_q', KX + 4, y + 2, KW - 8, 30, [[(q, {'fontWeight': 'bold', 'fontSize': size_q, 'color': MUTED})]], align='center')
        num_h = 40 if n <= 5 else 34
        if 'Measure' in field and field['Measure']['Property'] in TEXT_MEASURES:
            pg.text_card(f'kpi{i}', KX + 4, y + hh - num_h - 4, KW - 8, num_h, field, size=13, txt=c)
        else:
            pg.number(f'kpi{i}', KX + 4, y + hh - num_h - 4, KW - 8, num_h, field, size=22 if n <= 5 else 19, value_color=c, units=units_)


TEXT_MEASURES = {'Week reviewed', 'Highest priority', 'Full-period status', 'Selected employee', 'Selected restaurant',
                 'Average check vs chain', 'Discount rate vs chain', 'Gratuity rate vs chain', 'Walkouts vs chain', 'Voids vs chain',
                 'Sales change vs chain'}

NO_AXIS = [{'properties': {'show': P(False), 'gridlineShow': P(False)}}]


def axis_cat(size=9):
    return [{'properties': {'showAxisTitle': P(False), 'fontSize': num(size), 'labelColor': color(INK)}}]


def labels(size=9, units=0, prec=None, c=INK):
    p = {'show': P(True), 'fontSize': num(size), 'color': color(c), 'labelDisplayUnits': num(units)}
    if prec is not None:
        p['labelPrecision'] = num(prec)
    return [{'properties': p}]


def legend(pos='BottomCenter', show=True):
    return [{'properties': {'show': P(show), 'position': P(pos), 'showTitle': P(False), 'fontSize': num(8)}}]


def bar(pg, key, area, cat, y, fill=CHECK, horizontal=True, sort_desc=True, filters=None, fx=None, series=None, series_colors=None,
        stacked=False, units=0, prec=None, sort=None, cat_size=9, tooltips=None):
    x, yy, w, h = area
    vtype = ('barChart' if stacked else 'clusteredBarChart') if horizontal else ('columnChart' if stacked else 'clusteredColumnChart')
    roles = {'Category': [proj(cat)], 'Y': [proj(y)]}
    if series:
        roles['Series'] = [proj(series)]
    if tooltips:
        roles['Tooltips'] = [proj(t) for t in tooltips]
    if fx:
        dp = [{'properties': {'fill': color_fx(fx)}, 'selector': TODOS}]
    elif series_colors:
        dp = colores(series or cat, series_colors)
    else:
        dp = [{'properties': {'fill': color(fill)}}]
    obj = {'categoryAxis': axis_cat(cat_size), 'valueAxis': NO_AXIS, 'labels': labels(8 if stacked else 9, units, prec, WHITE if stacked else INK),
           'dataPoint': dp, 'legend': legend(show=bool(series))}
    if sort is None:
        sort = [(y, 'Descending')] if sort_desc else [(cat, 'Ascending')]
    return pg.add(key, vtype, x, yy, w, h, roles=roles, objects=obj, sort=sort, filters=filters)


def line(pg, key, area, ys, cat=None, series=None, colors_by=None, line_colors=None, time_unit=True, filters=None, show_axis=True, sort=None):
    """Line chart. time_unit=True puts the 'Time unit' field parameter (Day / Week / Month) on the axis."""
    x, y, w, h = area
    if time_unit:
        cat_role = {'projections': [proj(CAL_DATE, 'Day'), proj(CAL_WEEK, 'Week'), proj(CAL_MONTH, 'Month')],
                    'fieldParameters': [{'parameterExpr': TIME_UNIT, 'index': 0, 'length': 3}]}
    else:
        cat_role = [proj(cat)]
    roles = {'Category': cat_role, 'Y': [proj(m) for m in ys]}
    if series:
        roles['Series'] = [proj(series)]
    dp = []
    if colors_by:
        dp = colores(series, colors_by)
    elif line_colors:
        dp = [{'properties': {'fill': color(c)}, 'selector': {'metadata': qref(m)[0]}} for m, c in zip(ys, line_colors)]
    obj = {'legend': legend(show=bool(series) or len(ys) > 1), 'labels': [{'properties': {'show': P(False)}}],
           'categoryAxis': [{'properties': {'showAxisTitle': P(False), 'fontSize': num(8)}}],
           'valueAxis': [{'properties': {'show': P(show_axis), 'showAxisTitle': P(False), 'fontSize': num(8), 'gridlineShow': P(True),
                                         'gridlineColor': color(BORDER)}}],
           'lineStyles': [{'properties': {'strokeWidth': num(2.5), 'showMarker': P(False)}}]}
    if dp:
        obj['dataPoint'] = dp
    return pg.add(key, 'lineChart', x, y, w, h, roles=roles, objects=obj, filters=filters, sort=sort)


def time_unit_slicer(pg, key, frame_x, frame_y, frame_w):
    """Small Day / Week / Month selector in the top-right corner of a trend frame (synced across pages)."""
    obj = {'data': [{'properties': {'mode': P('Dropdown')}}],
           'selection': [{'properties': {'singleSelect': P(True), 'strictSingleSelect': P(True)}}],
           'header': [{'properties': {'show': P(False)}}],
           'items': [{'properties': {'fontColor': color(INK), 'background': color(CREAM), 'textSize': num(9)}}],
           'general': [{'properties': {'filter': {'filter': filtro_in(TIME_UNIT, ['Week'])}}}]}
    pg.add(key, 'slicer', frame_x + frame_w - 98, frame_y + 4, 90, 28, roles={'Values': [proj(TIME_UNIT, 'Time unit')]}, objects=obj, sync='sync_time_unit')


def trend(pg, key, x, y, w, h, title, measure, c):
    area = pg.frame(key, x, y, w, h, title, right=100)
    time_unit_slicer(pg, key + '_unit', x, y, w)
    return line(pg, key, area, [measure], line_colors=[c])


def donut(pg, key, area, cat, y, mapa=None):
    x, yy, w, h = area
    obj = {'legend': legend('Right'), 'labels': [{'properties': {'show': P(True), 'labelStyle': P('Percent of total'), 'fontSize': num(9),
                                                                 'labelPrecision': num(1)}}],
           'slices': [{'properties': {'innerRadiusRatio': num(55)}}]}
    if mapa:
        obj['dataPoint'] = colores(cat, mapa)
    return pg.add(key, 'donutChart', x, yy, w, h, roles={'Category': [proj(cat)], 'Y': [proj(y)]}, objects=obj)


def heatmap(pg, key, area, value, back, fore):
    """Weekday x hour matrix coloured by a measure (Power BI has no heatmap visual). Hours 10:00-01:00, as in the original."""
    x, y, w, h = area
    meta = qref(value)[0]
    obj = {'grid': [{'properties': {'textSize': num(8), 'rowPadding': num(0), 'gridHorizontal': P(True), 'gridVertical': P(True),
                                    'gridHorizontalColor': color(WHITE), 'gridVerticalColor': color(WHITE), 'outlineColor': color(WHITE)}}],
           'columnHeaders': [{'properties': {'fontColor': color(INK), 'backColor': color(WHITE), 'fontSize': num(8), 'bold': P(True), 'alignment': P('Center')}}],
           'rowHeaders': [{'properties': {'fontColor': color(MUTED), 'backColor': color(WHITE), 'fontSize': num(8)}}],
           'values': [{'properties': {'fontSize': num(8)}},
                      {'properties': {'backColor': color_fx(back), 'fontColor': color_fx(fore)}, 'selector': {**TODOS, 'metadata': meta}}],
           'subTotals': [{'properties': {'rowSubtotals': P(False), 'columnSubtotals': P(False)}}]}
    return pg.add(key, 'pivotTable', x, y, w, h, roles={'Rows': [proj(HOUR)], 'Columns': [proj(WEEKDAY)], 'Values': [proj(value, ' ')]},
                  objects=obj, filters=[F_in(IN_SERVICE, ['Yes'])])


def heat_matrix(pg, key, area, row, column, value, back, fore, size=8):
    """Matrix of row x column coloured by measures (used for restaurant x week risk)."""
    x, y, w, h = area
    meta = qref(value)[0]
    obj = {'grid': [{'properties': {'textSize': num(size), 'rowPadding': num(0), 'gridHorizontal': P(True), 'gridVertical': P(True),
                                    'gridHorizontalColor': color(WHITE), 'gridVerticalColor': color(WHITE), 'outlineColor': color(WHITE)}}],
           'columnHeaders': [{'properties': {'fontColor': color(INK), 'backColor': color(WHITE), 'fontSize': num(size), 'bold': P(True), 'alignment': P('Center')}}],
           'rowHeaders': [{'properties': {'fontColor': color(INK), 'backColor': color(WHITE), 'fontSize': num(size)}}],
           'values': [{'properties': {'fontSize': num(size)}},
                      {'properties': {'backColor': color_fx(back), 'fontColor': color_fx(fore)}, 'selector': {**TODOS, 'metadata': meta}}],
           'subTotals': [{'properties': {'rowSubtotals': P(False), 'columnSubtotals': P(False)}}]}
    return pg.add(key, 'pivotTable', x, y, w, h, roles={'Rows': [proj(row)], 'Columns': [proj(column)], 'Values': [proj(value, ' ')]}, objects=obj)


def table(pg, key, area, fields, sort=None, filters=None, fx=None, wrap=False, size=9):
    """Clean table: dark warm header, cream banding, light grid. fields: [(field, display)]. fx: {queryRef: font colour field}."""
    x, y, w, h = area
    obj = {'grid': [{'properties': {'gridVertical': P(False), 'gridHorizontalColor': color(BORDER), 'rowPadding': num(3), 'textSize': num(size),
                                    'outlineColor': color(BORDER)}}],
           'columnHeaders': [{'properties': {'fontColor': color(WHITE), 'backColor': color(BAND), 'bold': P(True), 'fontSize': num(size), 'wordWrap': P(True)}}],
           'values': [{'properties': {'fontSize': num(size), 'wordWrap': P(wrap), 'fontColorPrimary': color(INK), 'fontColorSecondary': color(INK),
                                      'backColorPrimary': color(WHITE), 'backColorSecondary': color(CREAM)}}],
           'total': [{'properties': {'totals': P(False)}}]}
    for meta, f in (fx or {}).items():
        obj['values'].append({'properties': {'fontColor': color_fx(f)}, 'selector': {**TODOS, 'metadata': meta}})
    return pg.add(key, 'tableEx', x, y, w, h, roles={'Values': [proj(f, d) for f, d in fields]}, objects=obj, sort=sort, filters=filters)


def scatter(pg, key, area, details, xm, ym, series, mapa):
    x, y, w, h = area
    obj = {'legend': legend(), 'dataPoint': colores(series, mapa),
           'categoryAxis': [{'properties': {'showAxisTitle': P(True), 'fontSize': num(8), 'gridlineShow': P(False)}}],
           'valueAxis': [{'properties': {'showAxisTitle': P(True), 'fontSize': num(8), 'gridlineColor': color(BORDER)}}],
           'bubbles': [{'properties': {'bubbleSize': num(-10)}}]}
    return pg.add(key, 'scatterChart', x, y, w, h, roles={'Category': [proj(details)], 'Series': [proj(series)], 'X': [proj(xm)], 'Y': [proj(ym)]},
                  objects=obj)


# ---------------------------------------------------------------- pages
COVER = nid('cover')
DATE_BAND = ['date', 'weekday', 'store', 'channel']


def page_cover(title):
    pg = Page('cover', 'Cover')
    pg.id = COVER
    pg.rect('panel', 0, 0, 600, 720, BAND)
    pg.rect('accent', 0, 0, 10, 720, RED)
    pg.text('kicker', 52, 92, 500, 30, [[("APPLEBEE'S  ·  SUN HOLDINGS", {'fontWeight': 'bold', 'fontSize': '11pt', 'color': SAND})]])
    pg.text('title', 50, 120, 520, 110, [[(title, {'fontWeight': 'bold', 'fontSize': '30pt', 'color': WHITE, 'fontFamily': 'Segoe UI Bold'})]])
    pg.text_card('subtitle', 52, 236, 520, 34, msr('Calendar', 'Cover subtitle'), size=12, txt=WHITE, bold=False)
    pg.rect('rule', 54, 280, 80, 4, RED)
    pg.add('navigator', 'pageNavigator', 46, 304, 440, 380, objects={
        'shape': [{'properties': {'tileShape': P('rectangle')}, 'selector': DEF}],
        'text': [{'properties': {'fontColor': color(WHITE), 'horizontalAlignment': P('left'), 'verticalAlignment': P('top'),
                                 'fontSize': num(15), 'bold': P(True)}, 'selector': DEF},
                 {'properties': {'fontColor': color(SAND)}, 'selector': {'id': 'hover'}}],
        'layout': [{'properties': {'orientation': num(1)}}],
        'pages': [{'properties': {'showHiddenPages': P(False), 'showByDefault': P(True)}},
                  {'properties': {'showPage': P(False)}, 'selector': {'id': COVER}}],
        'fill': [{'properties': {'show': P(False)}}],
        'outline': [{'properties': {'show': P(False)}}]})
    pg.image('logo_app', 720, 120, 440, 200, 'applebees.png')
    pg.image('logo_sun', 760, 380, 360, 87, 'sun_holdings.png')
    pg.text('challenge', 640, 560, 600, 30, [[('Sun Holdings × Databricks × Tec de Monterrey data challenge',
                                               {'fontSize': '10pt', 'color': MUTED})]], align='center')
    pg.image('logo_dbx', 870, 600, 56, 60, 'databricks.png')
    pg.image('logo_tec', 954, 600, 56, 60, 'tec.png')
    return pg


def page_sales():
    pg = Page('sales', 'Sales', description='Gross sales over time, by revenue center and hour, where each sales dollar goes, and by restaurant.',
              note='The money-flow chart is built per day and revenue center: the store filter does not apply to it.')
    pg.chrome(DATE_BAND)
    kpi_column(pg, [('How much did we sell before discounts?', msr(S, 'Gross sales'), INK),
                    ('How many checks did we serve?', msr(S, 'Checks'), INK),
                    ('What is the average check before discounts?', msr(S, 'Average check'), INK),
                    ('What share of sales is off-premise?', msr(S, 'Off-premise share'), INK)])
    (r1y, r1h), (r2y, r2h) = rows()
    (ax, aw), (bx, bw) = cols([0.6, 0.4])
    trend(pg, 'trend', ax, r1y, aw, r1h, 'How do sales change over time?', msr(S, 'Gross sales'), CHECK)
    donut(pg, 'rc', pg.frame('rc', bx, r1y, bw, r1h, 'Which revenue centers bring in the sales?'), RC, msr(S, 'Gross sales'), RC_COL)
    (ax, aw), (bx, bw), (cx, cw) = cols([0.40, 0.30, 0.30])
    x, y, w, h = pg.frame('flow', ax, r2y, aw, r2h, 'Where does each sales dollar go?')
    pg.add('flow', 'sankey02300D1BE6F5427989F3DE31CCA9E0F32020', x, y, w, h,
           roles={'Source': [proj(col('MoneyFlow', 'From'))], 'Destination': [proj(col('MoneyFlow', 'To'))], 'Weight': [proj(msr('MoneyFlow', 'Flow amount'), 'Amount')]})
    heatmap(pg, 'heat', pg.frame('heat', bx, r2y, bw, r2h, 'When do we sell the most?'), msr(S, 'Sales heat value'),
            msr(S, 'Sales heat colour'), msr(S, 'Sales heat text'))
    table(pg, 'stores', pg.frame('stores', cx, r2y, cw, r2h, 'Which restaurants sell the most?'),
          [(STORE, 'Restaurant'), (msr(S, 'Gross sales'), 'Sales'), (msr(S, 'Checks'), 'Checks')], sort=[(msr(S, 'Gross sales'), 'Descending')])
    return pg


def page_discounts():
    pg = Page('discounts', 'Discounts', description='How much is discounted, when, and with which codes, split into check-level and item-level discounts.')
    pg.chrome(DATE_BAND)
    kpi_column(pg, [('What % of sales is discounted?', msr(S, 'Discount rate'), RED),
                    ('How much money was discounted?', msr(S, 'Money discounted'), INK),
                    ('How many discounts were applied?', msr(S, 'Discounts applied'), INK),
                    ('What share of discounts took money off?', msr(S, 'Money-off share'), INK),
                    ('What share of checks had a discount?', msr(S, 'Share of checks with a discount'), INK)])
    (r1y, r1h), (r2y, r2h) = rows()
    (ax, aw), (bx, bw), (cx, cw) = cols([0.46, 0.27, 0.27])
    trend(pg, 'trend', ax, r1y, aw, r1h, 'How does the discount rate change over time?', msr(S, 'Discount rate'), RED)
    bar(pg, 'channel', pg.frame('channel', bx, r1y, bw, r1h, 'Which channels discount the most?'), CHANNEL, msr(S, 'Discount rate'), fill=MUTED, prec=2)
    bar(pg, 'daypart', pg.frame('daypart', cx, r1y, cw, r1h, 'Which dayparts discount the most?'), col(S, 'Daypart'), msr(S, 'Discount rate'),
        fill=MUTED, horizontal=False, sort=[(col(S, 'Daypart'), 'Ascending')], prec=2)
    (ax, aw), (bx, bw), (cx, cw) = cols([0.30, 0.35, 0.35])
    heatmap(pg, 'heat', pg.frame('heat', ax, r2y, aw, r2h, 'When is the discount rate highest?'), msr(S, 'Discount rate'),
            msr(S, 'Discount heat colour'), msr(S, 'Discount heat text'))
    for k, (x0, w0), title, money, uses, top, c in (
            ('check', (bx, bw), 'Which check-level discounts cost the most?', 'Check-level discount money', 'Check-level discount uses', 'Top 10 check-level amount', CHECK),
            ('item', (cx, cw), 'Which item-level discounts cost the most?', 'Item-level discount money', 'Item-level discount uses', 'Top 10 item-level amount', ITEM)):
        x, y, w, h = pg.frame(k, x0, r2y, w0, r2h, title)
        pg.number(k + '_money', x, y, w // 2, 44, msr(S, money), size=14, value_color=c, label=True)
        pg.number(k + '_uses', x + w // 2, y, w - w // 2, 44, msr(S, uses), size=14, value_color=c, label=True)
        bar(pg, k + '_top', (x, y + 46, w, h - 46), CODE, msr(DU, top), fill=c, cat_size=8)
    return pg


def page_codes():
    pg = Page('codes', 'Discount codes', description='Which codes drive discounts, and are they legitimate? Codes with no public definition must be confirmed with Sun Holdings.')
    pg.chrome(DATE_BAND)
    kpi_column(pg, [('How many codes were used?', msr(DU, 'Codes used'), INK),
                    ('How many codes have no public definition?', msr(DU, 'Codes without a public definition'), RED),
                    ('How much money went to codes we cannot confirm?', msr(DU, 'Money on unconfirmed codes'), RED),
                    ('What share of code money is that?', msr(DU, 'Unconfirmed share of code money'), RED)])
    (r1y, r1h), (r2y, r2h) = rows()
    (ax, aw), (bx, bw), (cx, cw) = cols([0.38, 0.24, 0.38])
    bar(pg, 'top12', pg.frame('top12', ax, r1y, aw, r1h, 'Which codes cost the most, and do we know what they mean?'), CODE,
        msr(DU, 'Top 12 code amount'), series=CONF, series_colors=CONF_COL, stacked=True, cat_size=8)
    bar(pg, 'conf', pg.frame('conf', bx, r1y, bw, r1h, 'How much money goes to each confidence level?'), CONF, msr(DU, 'Code amount'),
        horizontal=False, series_colors=CONF_COL)
    line(pg, 'keycodes', pg.frame('keycodes', cx, r1y, cw, r1h, 'Are key codes used more in some weeks?'), [msr(DU, 'Code uses')],
         cat=CAL_WEEK, series=CODE, time_unit=False, filters=[F_in(CODE, KEY_CODES)], sort=[(CAL_WEEK, 'Ascending')])
    (ax, aw), (bx, bw) = cols([0.5, 0.5])
    table(pg, 'unconfirmed', pg.frame('unconfirmed', ax, r2y, aw, r2h, 'Which codes have no public definition?'),
          [(CODE, 'Code'), (LEVEL, 'Level'), (msr(DU, 'Code uses'), 'Uses'), (msr(DU, 'Code amount'), 'Amount'),
           (col('Discount', 'When used'), 'When used'), (col('Discount', 'What the research found'), 'What the research found')],
          sort=[(msr(DU, 'Code amount'), 'Descending')], filters=[F_in(CONF, ['Not found online'])], wrap=True, size=8)
    table(pg, 'promos', pg.frame('promos', bx, r2y, bw, r2h, 'Which promotions explain legitimate spikes?'),
          [(col('Promotions', c), c) for c in ('Promotion', 'Dates', 'Related codes', 'Link to data', 'Evidence in POS data')], wrap=True, size=8)
    return pg


def page_gratuity():
    pg = Page('gratuity', 'Gratuity & voids', description='Tips recorded on card, Olo and gift-card payments (cash tips are not recorded), and voided items by reason and approval.',
              note='The tip-distribution chart covers in-store checks and is built per day: store and channel filters do not apply to it.')
    pg.chrome(DATE_BAND)
    kpi_column(pg, [('What % of the check do guests tip by card, Olo or gift card?', msr(PAY, 'Gratuity rate'), INK),
                    ('How much tip money was recorded?', msr(PAY, 'Tips recorded'), INK),
                    ('What share of checks is paid in cash, where the tip is unknown?', msr(PAY, 'Cash check share'), INK),
                    ('How many items were voided?', msr(V, 'Voids'), INK),
                    ('How much money was voided?', msr(V, 'Void amount'), INK),
                    ('How many voids were self-approved?', msr(V, 'Self-approved voids'), RED)])
    (r1y, r1h), (r2y, r2h) = rows()
    (ax, aw), (bx, bw), (cx, cw) = cols([0.44, 0.28, 0.28])
    trend(pg, 'trend', ax, r1y, aw, r1h, 'How does the gratuity rate change over time?', msr(PAY, 'Gratuity rate'), CHECK)
    donut(pg, 'method', pg.frame('method', bx, r1y, bw, r1h, 'How do guests pay their tips?'), col(PAY, 'Payment method'), msr(PAY, 'Tips recorded'),
          dict(zip(['Credit card', 'Online (Olo)', 'Gift card', 'Cash', 'Delivery partner', 'Other'], CAT)))
    donut(pg, 'outcome', pg.frame('outcome', cx, r1y, cw, r1h, 'How did each check end: card tip, cash, or no tip?'), col(PAY, 'Tip outcome'),
          msr(PAY, 'Checks by tip outcome'), {'Tip left by card': CHECK, 'Paid in cash (tip unknown)': ITEM, 'Paid by card, no tip': RED,
                                              'Delivery partner or other (no tip possible)': GREY})
    (ax, aw), (bx, bw), (cx, cw) = cols([0.44, 0.28, 0.28])
    tip = col('TipDistribution', 'Tip as % of the check')
    line(pg, 'tipdist', pg.frame('tipdist', ax, r2y, aw, r2h, 'How does the tip % per check vary with party size?'), [msr('TipDistribution', 'Share of checks')],
         cat=tip, series=col('TipDistribution', 'Party size'), time_unit=False, filters=[F_cmp(tip, 3, 0.5)],
         colors_by={'All parties': INK, 'Up to 3 guests': ITEM, 'Over 3 to 6 guests': '#8C9A7E', 'Over 6 guests': CHECK}, sort=[(tip, 'Ascending')])
    bar(pg, 'reason', pg.frame('reason', bx, r2y, bw, r2h, 'Why are items voided?'), col(V, 'Void reason'), msr(V, 'Voids'), fill=MUTED, units=1)
    bar(pg, 'approval', pg.frame('approval', cx, r2y, cw, r2h, 'Who approved the voided money?'), col(V, 'Void approval'), msr(V, 'Void amount'),
        horizontal=False, series_colors={'Approved by another person': GREY, 'Self-approved': RED, 'No manager recorded': AMBER})
    return pg


def page_items():
    pg = Page('items', 'Items', description='Paid items per check, item prices, categories, party size and the most ordered items.',
              note='Item data has no store column (as in the original dashboard): the store filter does not apply here. Channel filters the per-check charts only.')
    pg.chrome(['date', 'weekday', 'channel'])
    IC, CATG, TI = 'ItemsChecks', 'ItemCategories', 'TopItems'
    kpi_column(pg, [('How many paid items does a check have on average?', msr(IC, 'Items per check'), CHECK),
                    ('What does a paid item cost on average?', msr(IC, 'Average item price'), ITEM),
                    ('How many paid items did we sell?', msr(IC, 'Paid items'), ITEM),
                    ('How much did paid items bring in?', msr(IC, 'Paid item sales'), ITEM)])
    (r1y, r1h), (r2y, r2h) = rows()
    (ax, aw), (bx, bw), (cx, cw) = cols([0.38, 0.27, 0.35])
    pic = col(IC, 'Paid items on the check')
    bar(pg, 'dist', pg.frame('dist', ax, r1y, aw, r1h, 'How many paid items do checks have?'), pic, msr(IC, 'Checks by paid items'),
        fill=CHECK, horizontal=False, sort=[(pic, 'Ascending')], units=1, cat_size=8)
    bar(pg, 'cats', pg.frame('cats', bx, r1y, bw, r1h, 'Which categories sell the most items?'), col(CATG, 'Category'), msr(CATG, 'Category items'),
        fill=ITEM, units=1)
    trend(pg, 'trend', cx, r1y, cw, r1h, 'How do items per check change over time?', msr(IC, 'Items per check'), CHECK)
    (ax, aw), (bx, bw), (cx, cw) = cols([0.38, 0.27, 0.35])
    bar(pg, 'top', pg.frame('top', ax, r2y, aw, r2h, 'Which 10 items are ordered most?'), col(TI, 'Item'), msr(TI, 'Top 10 item units'), fill=ITEM, units=1, cat_size=8)
    bar(pg, 'price', pg.frame('price', bx, r2y, bw, r2h, 'Which categories have the most expensive items?'), col(CATG, 'Category'),
        msr(CATG, 'Category average price'), fill=ITEM, prec=2)
    party = col(IC, 'Guests on the check')
    bar(pg, 'party', pg.frame('party', cx, r2y, cw, r2h, 'Do bigger parties order more items per check?'), party, msr(IC, 'Items per check'),
        fill=CHECK, sort=[(party, 'Ascending')], prec=2)
    return pg


def page_stores():
    pg = Page('stores', 'Store discount outliers', description='Which stores should be reviewed first? Outlier = discount rate above Q3 + 1.5 × IQR of all stores.',
              note='KPIs and outlier status cover the full study period; only the store filter applies on this page.')
    pg.chrome(['store'])
    K = 'StoreKPI'
    kpi_column(pg, [('How many stores are outliers?', msr(K, 'Outlier stores'), RED),
                    ('What is the median store discount rate?', msr(K, 'Median store discount rate'), INK),
                    ('Above what rate is a store an outlier?', msr(K, 'Store outlier cutoff'), RED),
                    ('How many stores are compared?', msr(K, 'Stores'), INK)])
    (r1y, r1h), (r2y, r2h) = rows()
    bar(pg, 'rate', pg.frame('rate', CX, r1y, CW, r1h, 'Which stores discount the most?'), col(K, 'Store name'), msr(K, 'Store rate'),
        horizontal=False, fx=msr(K, 'Store status colour'), cat_size=7)
    pg.visuals[-1]['visual']['objects']['labels'] = [{'properties': {'show': P(False)}}]
    pg.visuals[-1]['visual']['objects']['valueAxis'] = [{'properties': {'show': P(True), 'showAxisTitle': P(False), 'fontSize': num(8), 'gridlineColor': color(BORDER)}}]
    (ax, aw), (bx, bw) = cols([0.36, 0.64])
    scatter(pg, 'size', pg.frame('size', ax, r2y, aw, r2h, 'Do bigger stores discount more?'), col(K, 'Store name'), msr(K, 'Store sales'),
            msr(K, 'Store rate'), col(K, 'Store status'), STATUS_COL)
    table(pg, 'controls', pg.frame('controls', bx, r2y, bw, r2h, 'Which stores show weak controls?'),
          [(col(K, 'Store name'), 'Store'), (col(K, 'Store status'), 'Status'), (col(K, 'Store discount rate'), 'Discount rate'),
           (col(K, 'Store gross sales'), 'Gross sales'), (col(K, 'Approving managers'), 'Approving managers'),
           (col(K, 'Store discounts without a manager'), 'Discounts without a manager'), (col(K, 'Self-approved discounts'), 'Self-approved'),
           (col(K, 'Store voids'), 'Voids'), (col(K, 'Store card tip rate'), 'Card tip rate')],
          sort=[(col(K, 'Store discount rate'), 'Descending')], fx={f'{K}.Store status': msr(K, 'Store status colour')}, size=8)
    return pg


def page_managers():
    pg = Page('managers', 'Managers', description='Which managers approve more discounts than their peers? Rate = approved discounts / store sales on the days the manager approved.',
              note='Manager KPIs and outlier status cover the full study period (store filter only). The two lower charts follow every filter.')
    pg.chrome(DATE_BAND)
    K = 'ManagerKPI'
    kpi_column(pg, [('How many managers are outliers?', msr(K, 'Outlier managers'), RED),
                    ('What is the median manager rate?', msr(K, 'Median manager rate'), INK),
                    ('Above what rate is a manager an outlier?', msr(K, 'Manager outlier cutoff'), RED),
                    ('How many managers are compared?', msr(K, 'Eligible managers'), INK),
                    ('How many discounts had no manager recorded?', msr(DU, 'Discounts without a manager'), AMBER)])
    (r1y, r1h), (r2y, r2h) = rows()
    (ax, aw), (bx, bw) = cols([0.36, 0.64])
    scatter(pg, 'scatter', pg.frame('scatter', ax, r1y, aw, r1h, 'Do managers who approve more also approve bigger discounts?'),
            col(K, 'Manager ID'), msr(K, 'Manager approvals'), msr(K, 'Manager approved rate'), col(K, 'Manager status'), STATUS_COL)
    table(pg, 'ranked', pg.frame('ranked', bx, r1y, bw, r1h, 'Which managers approve more discounts than their peers?'),
          [(col(K, 'Manager'), 'Manager'), (col(K, 'Manager store'), 'Store'), (col(K, 'Manager status'), 'Status'), (col(K, 'Approved rate'), 'Approved rate'),
           (col(K, 'Approvals'), 'Approvals'), (col(K, 'Employees approved'), 'Employees approved'), (col(K, 'Approved amount'), 'Approved amount'),
           (col(K, 'Self-approved'), 'Self-approved')],
          sort=[(col(K, 'Approved rate'), 'Descending')], fx={f'{K}.Manager status': msr(K, 'Manager status colour')}, size=8)
    (ax, aw), (bx, bw) = cols([0.36, 0.64])
    appr = col(DU, 'Approval')
    bar(pg, 'how', pg.frame('how', ax, r2y, aw, r2h, 'How were discounts approved?'), appr, msr(DU, 'Code uses'), horizontal=False, units=1,
        series_colors={'Approved by another person': GREY, 'Self-approved': RED, 'No manager recorded': AMBER})
    line(pg, 'weekly', pg.frame('weekly', bx, r2y, bw, r2h, 'Are self-approved and unrecorded discounts changing week by week?'),
         [msr(DU, 'Self-approved or unrecorded uses')], cat=CAL_WEEK, series=appr, time_unit=False,
         colors_by={'Self-approved': RED, 'No manager recorded': AMBER}, sort=[(CAL_WEEK, 'Ascending')])
    return pg


def page_employees():
    pg = Page('employees', 'Employees', description='Which employees should audit review first? Outlier = discount rate above Q3 + 1.5 × IQR of eligible employees.',
              note='Full study period; only the store filter applies. Eligible: at least 50 checks and $2,000 in sales. An outlier is a signal to review, not proof of fraud.')
    pg.chrome(['store'])
    K = 'EmployeeKPI'
    kpi_column(pg, [('How many employees are outliers?', msr(K, 'Outlier employees'), RED),
                    ('How much did outliers discount above the median rate?', msr(K, 'Money above median rate'), RED),
                    ('What is the median employee rate?', msr(K, 'Median employee rate'), INK),
                    ('Above what rate is an employee an outlier?', msr(K, 'Employee outlier cutoff'), RED),
                    ('How many employees are compared?', msr(K, 'Eligible employees'), INK)])
    (ax, aw), (bx, bw) = cols([0.6, 0.4])
    table(pg, 'watch', pg.frame('watch', ax, Y0, aw, Y1 - Y0, 'Which outlier employees discounted the most money above the median rate?'),
          [(col(K, 'Employee'), 'Employee'), (col(K, 'Employee store'), 'Store'), (col(K, 'Employee discount rate'), 'Rate'),
           (col(K, 'Store median rate'), 'Median'), (col(K, 'Discounts per 100 checks'), 'Per 100 checks'), (col(K, 'Employee checks'), 'Checks'),
           (col(K, 'Active weeks'), 'Weeks'), (col(K, 'Employee discount amount'), 'Discounted'), (col(K, 'Employee self-approved'), 'Self-approved'),
           (col(K, 'Money above median'), 'Above median')],
          sort=[(col(K, 'Money above median'), 'Descending')], filters=[F_in(col(K, 'Employee status'), ['Outlier'])], size=8)
    (r1y, r1h), (r2y, r2h) = rows((1.25, 1))
    scatter(pg, 'scatter', pg.frame('scatter', bx, r1y, bw, r1h, 'How do outliers compare with every other employee?'),
            col(K, 'employee_id'), msr(K, 'Employee check count'), msr(K, 'Employee rate'), col(K, 'Employee status'), STATUS_COL)
    grp = col(K, 'Group')
    gcol = {'Outlier employees': RED, 'Other employees': GREY}
    for i, ((x0, w0), title, m, prec) in enumerate(zip(cols([1, 1, 1], bx, bw),
                                                       ['Do outliers discount more often?', 'Do outliers work fewer weeks?', 'Do outliers get smaller card tips?'],
                                                       ['Group discounts per 100 checks', 'Average weeks active', 'Group card tip rate'], [1, 1, 2])):
        bar(pg, f'cmp{i}', pg.frame(f'cmp{i}', x0, r2y, w0, r2h, title), grp, msr(K, m), horizontal=False, series_colors=gcol, sort_desc=False,
            prec=prec, cat_size=7)
    return pg


def page_review():
    pg = Page('review', 'Weekly review list', description='Which employees should be reviewed first this week, and why? Pick weeks in the filter to see past lists (default: latest week).',
              note='A priority means review first, not proof of fraud. 1 · High: top 5 % of the week in the Bayesian model and changing against their own history; '
                   '2 · Medium: one of the two; 3 · Watch: top 10 % or one unusual week.')
    pg.chrome(['week', 'store'])
    R = 'ReviewList'
    kpi_column(pg, [('Which week is reviewed?', msr(R, 'Week reviewed'), INK),
                    ('How many employees are high priority?', msr(R, 'High priority'), RED),
                    ('How many are medium priority?', msr(R, 'Medium priority'), AMBER),
                    ('How many are on watch?', msr(R, 'Watch priority'), MUTED),
                    ('How many employees were scored?', msr(R, 'Employees scored'), INK)])
    (r1y, r1h), (r2y, r2h) = rows((1.3, 1))
    table(pg, 'list', pg.frame('list', CX, r1y, CW, r1h, 'Who should be reviewed first, and why?'),
          [(col(R, 'Week starting'), 'Week'), (PRIORITY, 'Priority'), (col(R, 'Employee'), 'Employee'), (col(R, 'Restaurant'), 'Restaurant'),
           (col(R, 'Violation probability'), 'Violation probability'), (col(R, 'Why'), 'Why'), (col(R, 'Own history'), 'Own history'),
           (col(R, 'Checks in week'), 'Checks')],
          sort=[(PRIORITY, 'Ascending')], wrap=True, size=8, fx={f'{R}.Priority': msr(R, 'Priority text colour')},
          filters=[F_cmp(msr(R, 'In shown weeks'), 0, 1), F_in(PRIORITY, ['1 · High', '2 · Medium'])])
    (ax, aw), (bx, bw) = cols([0.5, 0.5])
    bar(pg, 'by_store', pg.frame('by_store', ax, r2y, aw, r2h, 'Which restaurants have the most employees on the list?'), col(R, 'Restaurant'),
        msr(R, 'Employees on the list'), series=PRIORITY, series_colors=PRIO_COL, stacked=True, cat_size=8)
    bar(pg, 'by_week', pg.frame('by_week', bx, r2y, bw, r2h, 'How has the list changed week by week?'), col(R, 'Week starting'),
        msr(R, 'Employees on the list (all weeks)'), series=PRIORITY, series_colors=PRIO_COL, stacked=True, horizontal=False,
        sort=[(col(R, 'Week starting'), 'Ascending')], cat_size=8)
    return pg


def page_employee():
    pg = Page('employee', 'Employee detail', description='One employee, week by week: their discount share against the store’s usual share, how unusual each week was, and why.',
              note='The list includes every employee scored by the weekly model or eligible for the full-period KPIs. Weeks run Thursday to Wednesday.')
    pg.chrome(['employee'])
    R, K = 'ReviewList', 'EmployeeKPI'
    kpi_column(pg, [('What is the highest priority this employee reached?', msr(R, 'Highest priority'), RED),
                    ('How many weeks was the employee on the list?', msr(R, 'Weeks on the list'), INK),
                    ('How many weeks were scored?', msr(R, 'Weeks scored'), INK),
                    ('What was their discount rate over the full period?', msr(K, 'Full-period discount rate'), INK),
                    ('What was the median rate of their store?', msr(K, 'Full-period store median'), MUTED),
                    ('How much did they discount above that median?', msr(K, 'Full-period money above median'), RED),
                    ('What is their latest violation probability?', msr(R, 'Latest employee probability'), RED)])
    pg.rect('who_frame', CX, Y0, CW, 40, WHITE)
    pg.text_card('who', CX + 10, Y0 + 2, CW - 20, 36, msr(R, 'Selected employee'), size=14, txt=INK)
    (r1y, r1h), (r2y, r2h) = rows((1.05, 1), y=Y0 + 48, h=Y1 - Y0 - 48)
    (ax, aw), (bx, bw), (cx, cw) = cols([0.36, 0.36, 0.28])
    wk = col(R, 'Week starting')
    line(pg, 'share', pg.frame('share', ax, r1y, aw, r1h, 'How does their discount share compare with the store’s usual share?'),
         [msr(R, 'Employee discount share'), msr(R, 'Store usual discount share')], cat=wk, time_unit=False, line_colors=[RED, GREY],
         sort=[(wk, 'Ascending')])
    pg.visuals[-1]['visual']['objects']['lineStyles'] = [{'properties': {'strokeWidth': num(2.5), 'showMarker': P(True)}}]
    line(pg, 'prob', pg.frame('prob', bx, r1y, bw, r1h, 'How likely is a policy violation each week, and how sure are we?'),
         [msr(R, 'Employee violation probability'), msr(R, 'Employee lowest scenario'), msr(R, 'Employee highest scenario')], cat=wk,
         time_unit=False, line_colors=[RED, SAND, SAND], sort=[(wk, 'Ascending')])
    bar(pg, 'pct', pg.frame('pct', cx, r1y, cw, r1h, 'How unusual was each week for the model?'), wk, msr(R, 'Employee model percentile'),
        horizontal=False, fx=msr(R, 'Priority colour'), sort=[(wk, 'Ascending')], prec=0, cat_size=8)
    (ax, aw), (bx, bw) = cols([0.62, 0.38])
    sw = col('Signals', 'Signal week')
    line(pg, 'signals', pg.frame('signals', bx, r2y, bw, r2h, 'Which signals moved against their own history?'), [msr('Signals', 'Average times usual')],
         cat=sw, series=col('Signals', 'Indicator'), time_unit=False, sort=[(sw, 'Ascending')],
         colors_by={'Discounts': RED, 'Fully comped checks': AMBER, 'Voided items': CHECK, 'Checks with a discount and a void': ITEM})
    table(pg, 'weeks', pg.frame('weeks', ax, r2y, aw, r2h, 'Which weeks were flagged, and why?'),
          [(wk, 'Week'), (PRIORITY, 'Priority'), (col(R, 'Violation probability'), 'Probability'), (col(R, 'Own history'), 'Own history'), (col(R, 'Discount share'), 'Discount share'),
           (col(R, 'Store usual share'), 'Store usual'), (col(R, 'Checks in week'), 'Checks'), (col(R, 'Why'), 'Why')],
          sort=[(wk, 'Ascending')], wrap=True, size=8, fx={f'{R}.Priority': msr(R, 'Priority text colour')},
          filters=[F_cmp(msr(R, 'Employee picked'), 0, 1)])
    return pg


# ---------------------------------------------------------------- General dashboard: chain overview and restaurant health
HEALTH_NOTE = 'Watch point: worst quarter of all restaurants on that measure. 0–1 Healthy · 2 Watch · 3+ Act now.'


def page_overview():
    pg = Page('overview', 'Chain overview', description='How is Applebee’s doing as a whole, and which restaurants need attention? Each restaurant is scored on five watch points.',
              note=HEALTH_NOTE)
    pg.chrome(DATE_BAND)
    kpi_column(pg, [('How much did we sell before discounts?', msr(S, 'Gross sales'), INK),
                    ('How did sales change in the last 4 weeks?', msr(S, 'Sales change'), INK),
                    ('What is the average check?', msr(S, 'Average check'), INK),
                    ('What % of sales is discounted?', msr(S, 'Discount rate'), RED),
                    ('What % do guests tip by card?', msr(PAY, 'Gratuity rate'), INK),
                    ('How many walkouts per 1,000 checks?', msr(S, 'Walkouts per 1,000 checks'), RED)])
    (r1y, r1h), (r2y, r2h) = rows((0.85, 1.15))
    (ax, aw), (bx, bw), (cx, cw) = cols([0.46, 0.18, 0.36])
    trend(pg, 'trend', ax, r1y, aw, r1h, 'How do sales change over time?', msr(S, 'Gross sales'), CHECK)
    x, y, w, h = pg.frame('health', bx, r1y, bw, r1h, 'How healthy are our restaurants?')
    for i, (m, c, lab) in enumerate((('Healthy stores', GREEN, 'Healthy'), ('Stores to watch', AMBER, 'Watch'), ('Stores to act on', RED, 'Act now'))):
        hh = h // 3
        pg.number(f'health{i}', x, y + i * hh, w, hh - 4, msr(S, m), size=20, value_color=c, label=True)
    bar(pg, 'change', pg.frame('change', cx, r1y, cw, r1h, 'Which restaurants grew or shrank the most?'), STORE, msr(S, 'Sales change'),
        fill=CHECK, cat_size=7, prec=1)
    H = 'Sales'
    table(pg, 'scorecard', pg.frame('scorecard', CX, r2y, CW, r2h, 'How is each restaurant doing? (red = worst quarter of the chain)'),
          [(STORE, 'Restaurant'), (msr(H, 'Store health'), 'Health'), (msr(H, 'Watch points'), 'Watch points'), (msr(H, 'Gross sales'), 'Sales'),
           (msr(H, 'Sales change'), 'Sales change'), (msr(H, 'Average check'), 'Avg check'), (msr(H, 'Discount rate'), 'Discount rate'),
           (msr(PAY, 'Gratuity rate'), 'Gratuity rate'), (msr(H, 'Voids per 1,000 checks'), 'Voids /1,000'),
           (msr(H, 'Walkouts per 1,000 checks'), 'Walkouts /1,000'), (msr('ReviewList', 'Employees on the list'), 'Employees on review list')],
          sort=[(msr(H, 'Watch points'), 'Descending')], size=8,
          fx={f'{H}.Store health': msr(H, 'Health colour'), f'{H}.Sales change': msr(H, 'Flag colour sales'),
              f'{H}.Discount rate': msr(H, 'Flag colour discount'), f'{PAY}.Gratuity rate': msr(H, 'Flag colour gratuity'),
              f'{H}.Voids per 1,000 checks': msr(H, 'Flag colour void'), f'{H}.Walkouts per 1,000 checks': msr(H, 'Flag colour walkout')})
    return pg


def page_health():
    pg = Page('health', 'Restaurant health', description='One restaurant against the whole chain: sales, check size, discounts, tips, voids and walkouts. Pick a restaurant in the Store filter.',
              note=HEALTH_NOTE)
    pg.chrome(DATE_BAND)
    kpi_column(pg, [('How did sales change in the last 4 weeks?', msr(S, 'Sales change vs chain'), INK),
                    ('What is the average check?', msr(S, 'Average check vs chain'), INK),
                    ('What % of sales is discounted?', msr(S, 'Discount rate vs chain'), RED),
                    ('What % do guests tip by card?', msr(S, 'Gratuity rate vs chain'), INK),
                    ('How many voids per 1,000 checks?', msr(S, 'Voids vs chain'), INK),
                    ('How many walkouts per 1,000 checks?', msr(S, 'Walkouts vs chain'), RED),
                    ('How many employees are on this week’s review list?', msr('ReviewList', 'Employees on review list'), RED)])
    pg.rect('who_frame', CX, Y0, CW, 40, WHITE)
    pg.text_card('who', CX + 10, Y0 + 2, CW - 20, 36, msr(S, 'Selected restaurant'), size=14, txt=INK)
    (r1y, r1h), (r2y, r2h) = rows((1, 1), y=Y0 + 48, h=Y1 - Y0 - 48)
    (ax, aw), (bx, bw) = cols([0.5, 0.5])
    trend(pg, 'trend', ax, r1y, aw, r1h, 'How do its sales change over time?', msr(S, 'Gross sales'), CHECK)
    line(pg, 'check', pg.frame('check', bx, r1y, bw, r1h, 'Is its average check above the chain’s?'), [msr(S, 'Average check'), msr(S, 'Chain average check')],
         cat=CAL_WEEK, time_unit=False, line_colors=[CHECK, GREY], sort=[(CAL_WEEK, 'Ascending')])
    (ax, aw), (bx, bw), (cx, cw) = cols([0.25, 0.4, 0.35])
    donut(pg, 'rc', pg.frame('rc', ax, r2y, aw, r2h, 'Which revenue centers bring its sales?'), RC, msr(S, 'Gross sales'), RC_COL)
    heatmap(pg, 'heat', pg.frame('heat', bx, r2y, bw, r2h, 'When does it sell the most?'), msr(S, 'Sales heat value'),
            msr(S, 'Sales heat colour'), msr(S, 'Sales heat text'))
    line(pg, 'disc', pg.frame('disc', cx, r2y, cw, r2h, 'Is its discount rate above the chain’s?'), [msr(S, 'Discount rate'), msr(S, 'Chain discount rate')],
         cat=CAL_WEEK, time_unit=False, line_colors=[RED, GREY], sort=[(CAL_WEEK, 'Ascending')])
    return pg


# ---------------------------------------------------------------- Risk dashboard: overview, restaurants, model, approvals
R = 'ReviewList'
RISK_NOTE = 'Violation probability: estimated chance of a weekly discount-policy violation. A review aid, not proof of fraud.'


def page_risk_overview():
    pg = Page('risk', 'Risk overview', description='How much discount-policy risk is there this week, where, and who should be reviewed first? Pick weeks to see past weeks.',
              note=RISK_NOTE)
    pg.chrome(['week', 'store'])
    kpi_column(pg, [('Which week is reviewed?', msr(R, 'Week reviewed'), INK),
                    ('How many employees are high priority?', msr(R, 'High priority'), RED),
                    ('How many are medium priority?', msr(R, 'Medium priority'), AMBER),
                    ('What is the average violation probability?', msr(R, 'Average violation probability'), INK),
                    ('How many employees are at 50% or more?', msr(R, 'Employees at 50% or more'), RED),
                    ('How many restaurants have a high-priority employee?', msr(R, 'Stores with high priority'), RED)])
    (r1y, r1h), (r2y, r2h) = rows((1, 1.2))
    (ax, aw), (bx, bw), (cx, cw) = cols([0.4, 0.3, 0.3])
    wk = col(R, 'Week starting')
    line(pg, 'trend', pg.frame('trend', ax, r1y, aw, r1h, 'Is risk rising or falling week by week?'), [msr(R, 'Mean violation probability')],
         cat=wk, time_unit=False, line_colors=[RED], sort=[(wk, 'Ascending')])
    bar(pg, 'p1', pg.frame('p1', bx, r1y, bw, r1h, 'How many high-priority employees each week?'), wk, msr(R, 'High priority (all weeks)'),
        fill=RED, horizontal=False, sort=[(wk, 'Ascending')], cat_size=7)
    band_ = col(R, 'Probability band')
    bar(pg, 'dist', pg.frame('dist', cx, r1y, cw, r1h, 'How are employees spread by violation probability?'), band_, msr(R, 'Employees scored'),
        fill=MUTED, horizontal=False, sort=[(band_, 'Ascending')], units=1, cat_size=8)
    (ax, aw), (bx, bw) = cols([0.62, 0.38])
    table(pg, 'top', pg.frame('top', ax, r2y, aw, r2h, 'Who has the highest violation probability?'),
          [(col(R, 'Employee'), 'Employee'), (col(R, 'Restaurant'), 'Restaurant'), (PRIORITY, 'Priority'), (col(R, 'Violation probability'), 'Probability'),
           (col(R, 'Lowest scenario'), 'Lowest scenario'), (col(R, 'Highest scenario'), 'Highest scenario'), (col(R, 'Own history'), 'Own history'),
           (col(R, 'Main driver'), 'Main driver')],
          sort=[(col(R, 'Violation probability'), 'Descending')], size=8, fx={f'{R}.Priority': msr(R, 'Priority text colour')},
          filters=[F_cmp(msr(R, 'In shown weeks'), 0, 1)])
    bar(pg, 'stores', pg.frame('stores', bx, r2y, bw, r2h, 'Which restaurants have the most employees on the list?'), STORE,
        msr(R, 'Employees on the list'), series=PRIORITY, series_colors=PRIO_COL, stacked=True, cat_size=8)
    return pg


def page_store_risk():
    pg = Page('store_risk', 'Restaurant risk', description='Which restaurants concentrate risk? Model risk of their employees, walkouts, tight approval pairs and discount outliers together.',
              note='Walkouts and approval pairs cover the full study period; review-list counts follow the review week.')
    pg.chrome(['week', 'store'])
    W, AP = 'WalkoutWatch', 'ApprovalPairs'
    kpi_column(pg, [('How many restaurants have a high-priority employee?', msr(R, 'Stores with high priority'), RED),
                    ('How many restaurants are above the chain walkout limit?', msr(W, 'Stores above walkout p90'), RED),
                    ('What is that limit (walkouts per 1,000 checks)?', msr(W, 'Chain walkout p90'), INK),
                    ('How many tight employee–manager pairs?', msr(AP, 'Tight pairs'), AMBER),
                    ('How many restaurants are discount outliers?', msr('StoreKPI', 'Outlier stores'), RED)])
    (r1y, r1h), (r2y, r2h) = rows((1, 1))
    table(pg, 'stores', pg.frame('stores', CX, r1y, CW, r1h, 'Which restaurants carry the most risk?'),
          [(STORE, 'Restaurant'), (msr(R, 'Employees scored'), 'Employees scored'), (msr(R, 'High priority'), 'High'),
           (msr(R, 'Medium priority'), 'Medium'), (msr(R, 'Average violation probability'), 'Avg probability'),
           (msr(R, 'Highest violation probability'), 'Highest probability'), (msr(W, 'Store walkouts per 1,000'), 'Walkouts /1,000'),
           (msr(W, 'Walkout weeks above p90'), 'Weeks above walkout limit'), (msr(AP, 'Tight pairs'), 'Tight pairs'),
           (msr('StoreKPI', 'Store discount status'), 'Discount status')],
          sort=[(msr(R, 'High priority'), 'Descending')], size=8,
          fx={f'{W}.Store walkouts per 1,000': msr(W, 'Walkout text colour'), 'StoreKPI.Store discount status': msr('StoreKPI', 'Store status colour')})
    (ax, aw), (bx, bw) = cols([0.62, 0.38])
    heat_matrix(pg, 'heat', pg.frame('heat', ax, r2y, aw, r2h, 'How has risk moved in each restaurant week by week?'), STORE, col(R, 'Week starting'),
                msr(R, 'Mean violation probability'), msr(R, 'Risk heat colour'), msr(R, 'Risk heat text'), size=7)
    bar(pg, 'walk', pg.frame('walk', bx, r2y, bw, r2h, 'Which restaurants have the most walkouts? (red = above the limit)'), STORE,
        msr(W, 'Store walkouts per 1,000'), fx=msr(W, 'Walkout colour'), prec=1, cat_size=7)
    return pg


def page_model():
    pg = Page('model', 'How the risk model works', description='Three layers: a Markov chain for how a violation persists, a Bayesian update with each week’s evidence, '
              'and each employee against their own history.', note=RISK_NOTE)
    pg.chrome(['week', 'store'])
    M, EW = 'ModelTransitions', 'EarlyWarning'
    kpi_column(pg, [('How likely is a violation in an employee’s first week?', msr(M, 'Starting probability'), INK),
                    ('How many weeks does a violation last on average?', msr(M, 'Weeks a violation lasts'), INK),
                    ('How many parameter scenarios were tested?', msr(M, 'Scenarios tested'), INK),
                    ('How many rising employees became high priority?', msr(EW, 'Rising that became high priority'), RED),
                    ('And everyone else?', msr(EW, 'Others that became high priority'), MUTED),
                    ('How much more often is that?', msr(EW, 'Early warning lift'), RED)])
    (r1y, r1h), (r2y, r2h) = rows((1, 1))
    (ax, aw), (bx, bw), (cx, cw) = cols([0.34, 0.33, 0.33])
    x, y, w, h = pg.frame('markov', ax, r1y, aw, r1h, '1 · Markov chain: what happens next week?')
    heat_matrix(pg, 'markov', (x, y, w, h - 60), col(M, 'This week'), col(M, 'Next week'), msr(M, 'Transition probability'),
                msr(M, 'Transition colour'), msr(M, 'Transition text'), size=12)
    pg.text('markov_txt', x, y + h - 58, w, 56, [[('A Normal week rarely turns into a Violation week, but a Violation tends to continue: '
                                                   'this week remembers last week.', {'fontSize': '8.5pt', 'color': MUTED})]], align='center')
    band_ = col(R, 'Probability band')
    bar(pg, 'dist', pg.frame('dist', bx, r1y, bw, r1h, '2 · Bayesian update: how likely is a violation this week?'), band_, msr(R, 'Employees scored'),
        fill=RED, horizontal=False, sort=[(band_, 'Ascending')], units=1, cat_size=8)
    own = col(R, 'Own history')
    bar(pg, 'own', pg.frame('own', cx, r1y, cw, r1h, '3 · Time series: how does each employee compare with their own history?'), own,
        msr(R, 'Employees scored'), fill=CHECK, units=1)
    (ax, aw), (bx, bw) = cols([0.5, 0.5])
    bar(pg, 'driver', pg.frame('driver', ax, r2y, aw, r2h, 'What drives the high and medium priorities?'), col(R, 'Main driver'),
        msr(R, 'Employees on the list'), series=PRIORITY, series_colors=PRIO_COL, stacked=True)
    x, y, w, h = pg.frame('rule', bx, r2y, bw, r2h, 'How do the three layers become a priority?')
    steps = [('1 · High', RED, 'top 5% of the week in the Bayesian model AND changing against their own history.'),
             ('2 · Medium', AMBER, 'one of the two.'),
             ('3 · Watch', MUTED, 'top 10% of the week, or one unusual week.'),
             ('Then', INK, 'a manager reviews the checks behind the flag; the AI case file summarises the evidence. Rising employees are an early warning.')]
    pg.text('rule_txt', x + 10, y + 4, w - 20, h - 8,
            [[(k + ':  ', {'fontWeight': 'bold', 'fontSize': '10pt', 'color': c}), (t, {'fontSize': '10pt', 'color': INK})] for k, c, t in steps])
    return pg


def page_approvals():
    pg = Page('approvals', 'Approvals & AI case files', description='Do employees depend on one manager for their discount approvals? And what does the AI case file say about each high-priority employee?',
              note='Tight pair: one manager gives 80%+ of an employee’s approvals, at least 2× that manager’s share of the store, with 20+ approvals. '
                   'Case files are written by ai_query in Databricks from the review-list numbers only: a review aid, not an accusation.')
    pg.chrome(['store'])
    AP, CF = 'ApprovalPairs', 'CaseFiles'
    kpi_column(pg, [('How many employee–manager approval pairs?', msr(AP, 'Approval pairs'), INK),
                    ('How many are tight pairs?', msr(AP, 'Tight pairs'), AMBER),
                    ('How many employees are in a tight pair?', msr(AP, 'Employees in tight pairs'), AMBER),
                    ('How many AI case files this week?', msr(CF, 'Case files'), RED)], units=1)
    (r1y, r1h), (r2y, r2h) = rows((1, 1.1))
    (ax, aw), (bx, bw) = cols([0.62, 0.38])
    table(pg, 'pairs', pg.frame('pairs', ax, r1y, aw, r1h, 'Which employees get almost all their approvals from one manager?'),
          [(col(AP, 'Pair employee'), 'Employee'), (col(AP, 'Pair restaurant'), 'Restaurant'), (col(AP, 'Approving manager'), 'Manager'), (col(AP, 'Approvals by this manager'), 'Approvals'),
           (col(AP, 'Employee approvals'), 'Employee total'), (col(AP, 'Share of employee approvals'), 'Share'), (col(AP, 'Lift vs store'), 'Lift')],
          sort=[(col(AP, 'Approvals by this manager'), 'Descending')], filters=[F_in(col(AP, 'Pair type'), ['Tight pair'])], size=8)
    bar(pg, 'pairs_store', pg.frame('pairs_store', bx, r1y, bw, r1h, 'Which restaurants have the most tight pairs?'), STORE,
        msr(AP, 'Tight pairs'), fill=AMBER, filters=[F_cmp(msr(AP, 'Tight pairs'), 1, 0)], cat_size=8)
    table(pg, 'cases', pg.frame('cases', CX, r2y, CW, r2h, 'What does the AI case file say about each high-priority employee?'),
          [(col(CF, 'Case employee'), 'Employee'), (col(CF, 'Case restaurant'), 'Restaurant'), (col(CF, 'Case week'), 'Week'), (col(CF, 'Case probability'), 'Probability'),
           (col(CF, 'AI case file'), 'AI case file')],
          sort=[(col(CF, 'Case probability'), 'Descending')], wrap=True, size=8)
    pg.visuals[-1]['visual']['objects']['columnWidth'] = [{'properties': {'value': num(w)}, 'selector': {'metadata': m}} for m, w in
                                                          (('CaseFiles.Case employee', 120), ('CaseFiles.Case restaurant', 100), ('CaseFiles.Case week', 80),
                                                           ('CaseFiles.Case probability', 70), ('CaseFiles.AI case file', 630))]
    return pg


# ---------------------------------------------------------------- writing
def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write('\n')


RESOURCES = ['ThemeApplebees.json', 'applebees.png', 'sun_holdings.png', 'databricks.png', 'tec.png', 'menu_ink.png']


MODEL = 'Applebees Dashboards'   # one semantic model shared by both reports (gen_model.py)
REPORTS = {
    'Applebees General Dashboard': ('SALES & RESTAURANT HEALTH', lambda: [page_overview(), page_health(), page_sales(), page_discounts(), page_codes(),
                                                                          page_gratuity(), page_items()]),
    'Applebees Risk Dashboard': ('DISCOUNT RISK MONITOR', lambda: [page_risk_overview(), page_store_risk(), page_review(), page_employee(),
                                                                   page_employees(), page_managers(), page_stores(), page_approvals(), page_model()]),
}


def generate(NAME, cover_title, page_list):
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
        'version': '4.0', 'datasetReference': {'byPath': {'path': f'../{MODEL}.SemanticModel'}}})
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
                              'items': [{'name': f, 'path': f, 'type': 'Image'} for f in RESOURCES]}],
        'publicCustomVisuals': ['sankey02300D1BE6F5427989F3DE31CCA9E0F32020'],
        'settings': {'useStylableVisualContainerHeader': True, 'exportDataMode': 'AllowSummarized', 'defaultDrillFilterOtherVisuals': True,
                     'allowChangeFilterTypes': True, 'useEnhancedTooltips': True, 'useDefaultAggregateDisplayName': True}})
    pages = [page_cover(cover_title)] + page_list
    write_json(os.path.join(d, 'pages', 'pages.json'), {'$schema': f'{SCH}/pagesMetadata/1.1.0/schema.json',
                                                        'pageOrder': [p.id for p in pages], 'activePageName': pages[0].id})
    for pg in pages:
        pj = {'$schema': f'{SCH}/page/2.1.0/schema.json', 'name': pg.id, 'displayName': pg.display, 'displayOption': 'FitToPage',
              'height': 720, 'width': 1280,
              'objects': {'background': [{'properties': {'color': color(CANVAS), 'transparency': num(0)}}],
                          'outspace': [{'properties': {'color': color('#E9E3DC')}}]}}
        if pg.filters:
            pj['filterConfig'] = {'filters': [{'name': nid(pg.key, 'pf', str(i)), 'field': f, 'type': tp, 'filter': fd, 'isHiddenInViewMode': True}
                                              for i, (f, tp, fd) in enumerate(pg.filters)]}
        write_json(os.path.join(d, 'pages', pg.id, 'page.json'), pj)
        for v in pg.visuals:
            write_json(os.path.join(d, 'pages', pg.id, 'visuals', v['name'], 'visual.json'), v)
    return pages


if __name__ == '__main__':
    import desktop_guard
    desktop_guard.check()
    for name, (title, build) in REPORTS.items():
        ps = generate(name, title, build())
        print(f'{name}: {sum(len(p.visuals) for p in ps)} visuals in {len(ps)} pages')
        for p in ps:
            charts = [v for v in p.visuals if v['visual']['visualType'] not in ('shape', 'textbox', 'image', 'actionButton', 'slicer')]
            print(f'  {p.display}: {len(charts)} data visuals')
