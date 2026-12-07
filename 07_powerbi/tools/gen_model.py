"""Generates the semantic model (TMDL) of "Sun Holdings Fraud Analysis" (Power BI version of products 02, 03 and 04).

Every table is one read-only SELECT from tools/queries.py, run through the Databricks connector (Databricks.Query with
native SQL, import mode) or, for local testing, read from Parquet files written by export_local.py.
Connection values are PARAMETERS with placeholders (the repository is public): set Host and HTTP path in Power BI Desktop
(Transform data > Edit parameters) before the first refresh.

Week logic (same as the HTML dashboards): one week is picked in the disconnected 'Week picker' table (Thursday to
Wednesday). Nothing picked = the latest full week (General) or the latest scored week (Risk, Expedient). Every KPI
"(week)" measure moves the filter to that week; "(last week)" to the week before; "(change)" is the text under the KPI.
Trend charts use Week[Week] on the axis and colour the picked week.

Usage: python tools/gen_model.py [--local]     (--local: 'Data source' = Local folder; default Databricks)
"""
import os, re, sys, textwrap, uuid

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from queries import TABLES  # noqa: E402

NAME = 'Sun Holdings Fraud Analysis'
PROJECT = os.path.normpath(os.path.join(AQUI, '..'))
# Placeholders only: the real workspace host and warehouse never go into this public repository.
HOST = 'your-workspace.cloud.databricks.com'
HTTP_PATH = '/sql/1.0/warehouses/your-warehouse-id'
CATALOG = 'applebees_semantic'
FINAL_SCHEMA = 'gold'
AI_TABLE = 'workspace.stark_final.ai_expedients'
LOCAL_DIR_PLACEHOLDER = 'C:\\path\\to\\07_powerbi\\_local_data'

# "Managers approving unusually" = this many of the 4 manager signals high (h >= 0.5) in the week.
# User rule of 2026-12-07 (3 of 4). The HTML dashboards still use risk >= 10 % (about 2 of 4).
UNUSUAL_MIN_SIGNALS = 3

INK, DARK, MUTED = '#2E2724', '#3A2F29', '#7A6D64'
RED, AMBER, SAND, GREY, GREEN, LIGHT = '#B23A2E', '#D48A3A', '#CDBBA7', '#C9C0B7', '#4F7A4A', '#E6DDD3'
HEAT = ['#F6EFE6', '#EBD9C4', '#D9B48E', '#BD8458', '#8E5536']


def tag(s):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, 'sunholdings-pbi/' + s))


def ind(text, n):
    return textwrap.indent(textwrap.dedent(text).strip('\n'), '\t' * n)


def q(name):
    return f"'{name}'" if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', name) else name


TMDL_TYPE = {'date': 'dateTime', 'int': 'int64', 'double': 'double', 'text': 'string', 'bool': 'boolean'}
M_TYPE = {'date': 'type date', 'int': 'Int64.Type', 'double': 'type number', 'text': 'type text', 'bool': 'type logical'}


def m_text(s):
    return '"' + s.replace('"', '""').replace('\n', '#(lf)') + '"'


def m_partition(table, spec):
    src = [c[0] for c in spec['cols']]
    ren = [(c[0], c[1]) for c in spec['cols'] if c[0] != c[1]]
    typ = [(c[1], M_TYPE[c[2]]) for c in spec['cols']]
    lines = [
        'let',
        f'    // {spec["origin"]}',
        f'    Sql = Text.Replace(Text.Replace(Text.Replace({m_text(spec["sql"])}, "{{cat}}", Catalog), "{{final}}", #"Final schema"), "{{ai}}", #"AI expedients table"),',
        '    Source = if #"Data source" = "Databricks"',
        '        then Databricks.Query(Host, #"HTTP path", [Catalog = Catalog, Database = null, EnableAutomaticProxyDiscovery = null])(Sql)',
        f'        else Parquet.Document(File.Contents(#"Local folder" & "\\{table}.parquet")),',
        '    Selected = Table.SelectColumns(Source, {' + ', '.join(f'"{c}"' for c in src) + '}),',
    ]
    if ren:
        lines.append('    Renamed = Table.RenameColumns(Selected, {' + ', '.join(f'{{"{a}", "{b}"}}' for a, b in ren) + '}),')
    else:
        lines.append('    Renamed = Selected,')
    lines.append('    Typed = Table.TransformColumnTypes(Renamed, {' + ', '.join(f'{{"{a}", {t}}}' for a, t in typ) + '})')
    if spec.get('m_extra'):
        lines[-1] += ','
        lines += [f'    Result = {spec["m_extra"]}', 'in', '    Result']
    else:
        lines += ['in', '    Typed']
    return '\n'.join(lines)


def col_tmdl(name, dtype, opt, source):
    lines = [f'\tcolumn {q(name)}', f'\t\tdataType: {dtype}']
    if opt.get('hidden'):
        lines.append('\t\tisHidden')
    if opt.get('format'):
        lines.append(f'\t\tformatString: {opt["format"]}')
    elif dtype == 'int64':
        lines.append('\t\tformatString: 0')
    lines += [f'\t\tlineageTag: {tag(source + "|" + name)}', '\t\tsummarizeBy: none', f'\t\tsourceColumn: {source}']
    if opt.get('sortBy'):
        lines.append(f'\t\tsortByColumn: {q(opt["sortBy"])}')
    lines.append('')
    return '\n'.join(lines)


def medida_tmdl(table, name, expr, fmt, folder):
    expr = textwrap.dedent(expr).strip('\n')
    body = (' =\n' + textwrap.indent(expr, '\t\t\t')) if '\n' in expr else (' = ' + expr)
    lines = [f'\tmeasure {q(name)}{body}']
    if fmt:
        lines.append(f'\t\tformatString: {fmt}')
    lines += [f'\t\tdisplayFolder: {folder}', f'\t\tlineageTag: {tag("m|" + name)}', '']
    return '\n'.join(lines)


# ---------------------------------------------------------------- DAX helpers
USD0, USD2, P0, P1, P2, N0, X2 = r'\$#,0', r'\$#,0.00', '0%', '0.0%', '0.00%', '#,0', '0.00'
SELW, SELR = '[Selected week]', '[Selected risk week]'


def wk(expr, sel=SELW, back=0):
    """Evaluates expr in the picked week (back=1: the week before)."""
    w = sel if not back else f'{sel} - {7 * back}'
    return f'''
        VAR w = {w}
        RETURN CALCULATE ( {expr}, REMOVEFILTERS ( Week ), TREATAS ( {{ w }}, Week[week_start] ) )'''


def chg(cur, prev, kind='pct'):
    if kind == 'count':
        return f'''
        VAR c = COALESCE ( [{cur}], 0 )
        VAR p = COALESCE ( [{prev}], 0 )
        RETURN IF ( c = p, "= same as last week", IF ( c > p, "▲ ", "▼ " ) & FORMAT ( ABS ( c - p ), "#,0" ) & " vs last week" )'''
    body = ('IF ( c >= p, "▲ ", "▼ " ) & FORMAT ( ABS ( DIVIDE ( c, p ) - 1 ), "0.0%" ) & " vs last week"' if kind == 'pct' else
            'IF ( c >= p, "▲ ", "▼ " ) & FORMAT ( ABS ( c - p ) * 100, "0.0" ) & " pts vs last week"')
    return f'''
        VAR c = [{cur}]
        VAR p = [{prev}]
        RETURN IF ( ISBLANK ( p ) || p = 0, "no data last week", {body} )'''


def heat(measure):
    """Background colour of a weekday x hour cell: 5 warm steps between the smallest and largest visible cell."""
    return f'''
        VAR v = [{measure}]
        VAR grid = ADDCOLUMNS ( CROSSJOIN ( ALLSELECTED ( 'Hour'[Hour] ), ALLSELECTED ( 'Calendar'[Weekday] ) ), "@v", [{measure}] )
        VAR lo = MINX ( grid, [@v] )
        VAR hi = MAXX ( grid, [@v] )
        VAR p = DIVIDE ( v - lo, hi - lo )
        RETURN
            IF ( ISBLANK ( v ), BLANK (),
                SWITCH ( TRUE (), p < 0.2, "{HEAT[0]}", p < 0.4, "{HEAT[1]}", p < 0.6, "{HEAT[2]}", p < 0.8, "{HEAT[3]}", "{HEAT[4]}" ) )'''


def heat_text(measure):
    return f'''
        VAR v = [{measure}]
        VAR grid = ADDCOLUMNS ( CROSSJOIN ( ALLSELECTED ( 'Hour'[Hour] ), ALLSELECTED ( 'Calendar'[Weekday] ) ), "@v", [{measure}] )
        VAR lo = MINX ( grid, [@v] )
        VAR hi = MAXX ( grid, [@v] )
        RETURN IF ( ISBLANK ( v ), BLANK (), IF ( DIVIDE ( v - lo, hi - lo ) >= 0.6, "#FFFFFF", "{INK}" ) )'''


def topn(measure, column, n):
    return f'''
        VAR v = [{measure}]
        VAR r = RANKX ( ALLSELECTED ( {column} ), [{measure}], , DESC )
        RETURN IF ( NOT ISBLANK ( v ) && r <= {n}, v )'''


def full_weeks(measure):
    return f'IF ( SELECTEDVALUE ( Week[Partial week] ), BLANK (), [{measure}] )'


WEEK_COLOUR = f'''
        VAR w = SELECTEDVALUE ( Week[week_start] )
        RETURN IF ( w = {{sel}}, "{{focus}}", IF ( SELECTEDVALUE ( Week[Partial week] ), "{LIGHT}", "{GREY}" ) )'''

PRIO_TEXT = 'SWITCH ( p, 1, "P1 · High", 2, "P2 · Medium", 3, "P3 · Low", BLANK () )'
PRIO_COLOUR = f'SWITCH ( p, 1, "{RED}", 2, "{AMBER}", 3, "{SAND}", "{GREY}" )'
LISTED = 'KEEPFILTERS ( NOT ISBLANK ( EmployeeWeek[Priority number] ) )'
FLAGGED = 'KEEPFILTERS ( EmployeeWeek[Priority number] IN { 1, 2 } )'
UNUSUAL = f'KEEPFILTERS ( ManagerWeek[High signals] >= {UNUSUAL_MIN_SIGNALS} )'
ALLSTORES = "ALL ( Store[location_id] )"

MEASURES = []


def M(table, name, expr, fmt=None, folder='General'):
    MEASURES.append((table, name, expr, fmt, folder))


def kpi(table, name, fmt, folder, kind='pct', sel=SELW):
    """'<name> (week)', '<name> (last week)', '<name> (change)' from the base measure <name>."""
    M(table, f'{name} (week)', wk(f'[{name}]', sel), fmt, folder)
    M(table, f'{name} (last week)', wk(f'[{name}]', sel, 1), fmt, folder)
    M(table, f'{name} (change)', chg(f'{name} (week)', f'{name} (last week)', kind), None, folder)


# ---------------------------------------------------------------- week selection
M('Week', 'Latest full week', "CALCULATE ( MAX ( Week[week_start] ), REMOVEFILTERS ( Week ), Week[Partial week] = FALSE () )", 'mmm d, yyyy', 'Week')
M('Week', 'Latest scored week', "CALCULATE ( MAX ( EmployeeWeek[week_start] ), ALL ( EmployeeWeek ), NOT ISBLANK ( EmployeeWeek[Risk] ) )", 'mmm d, yyyy', 'Week')
M('Week', 'Selected week', '''
        VAR p = SELECTEDVALUE ( 'Week picker'[Week start] )
        RETURN IF ( ISBLANK ( p ), [Latest full week], p )''', 'mmm d, yyyy', 'Week')
M('Week', 'Selected risk week', '''
        VAR p = SELECTEDVALUE ( 'Week picker'[Week start] )
        RETURN IF ( ISBLANK ( p ), [Latest scored week], p )''', 'mmm d, yyyy', 'Week')
M('Week', 'Week shown', '''"Week of " & FORMAT ( [Selected week], "mmm d" ) & " – " & FORMAT ( [Selected week] + 6, "mmm d" ) & " · changes vs the week before"''', None, 'Week')
M('Week', 'Risk week shown', '''"Review week " & FORMAT ( [Selected risk week], "mmm d" ) & " – " & FORMAT ( [Selected risk week] + 6, "mmm d" )''', None, 'Week')
M('Week', 'Week bar colour', WEEK_COLOUR.format(sel=SELW, focus=DARK), None, 'Formatting')
M('Week', 'Risk week bar colour', WEEK_COLOUR.format(sel=SELR, focus=RED), None, 'Formatting')

# ---------------------------------------------------------------- GENERAL · 1 Sales
M('Sales', 'Gross sales', "SUM ( Sales[gross_sales] )", USD0, 'General · Sales')
M('Sales', 'Checks served', "SUM ( Sales[check_count] )", N0, 'General · Sales')
M('Sales', 'Average check', "DIVIDE ( [Gross sales], [Checks served] )", USD2, 'General · Sales')
for n, f in (('Gross sales', USD0), ('Checks served', N0), ('Average check', USD2)):
    kpi('Sales', n, f, 'General · Sales')
M('Sales', 'Sales heat colour', heat('Gross sales (week)'), None, 'Formatting')
M('Sales', 'Sales heat text', heat_text('Gross sales (week)'), None, 'Formatting')

# ---------------------------------------------------------------- GENERAL · 2 Discounts
M('Sales', 'Discounts given', "SUM ( Sales[discount_amount] )", USD0, 'General · Discounts')
M('Sales', 'Discount share of sales', "DIVIDE ( [Discounts given], [Gross sales] )", P2, 'General · Discounts')
M('Sales', 'Checks with a discount', "DIVIDE ( SUM ( Sales[discounted_checks] ), [Checks served] )", P1, 'General · Discounts')
kpi('Sales', 'Discounts given', USD0, 'General · Discounts')
kpi('Sales', 'Discount share of sales', P2, 'General · Discounts', 'pts')
kpi('Sales', 'Checks with a discount', P1, 'General · Discounts', 'pts')
M('Sales', 'Discount share (full weeks)', full_weeks('Discount share of sales'), P2, 'General · Discounts')
M('Sales', 'Chain discount share (full weeks)', "CALCULATE ( [Discount share (full weeks)], REMOVEFILTERS ( Store ) )", P2, 'General · Discounts')
M('DiscountUses', 'Code amount', "SUM ( DiscountUses[positive_amount] )", USD0, 'General · Discounts')
M('DiscountUses', 'Code uses', "SUM ( DiscountUses[uses] )", N0, 'General · Discounts')
M('DiscountUses', 'Code amount (week)', wk('[Code amount]'), USD0, 'General · Discounts')
M('DiscountUses', 'Code uses (week)', wk('[Code uses]'), N0, 'General · Discounts')
M('DiscountUses', 'Top 10 code amount (week)', topn('Code amount (week)', 'Discount[Code]', 10), USD0, 'General · Discounts')
M('DiscountUses', 'Code bar colour', f'''
        VAR r = RANKX ( ALLSELECTED ( Discount[Code] ), [Code amount (week)], , DESC )
        RETURN IF ( r <= 3, "{RED}", "{GREY}" )''', None, 'Formatting')

# ---------------------------------------------------------------- GENERAL · 3 Tips & voids
M('Payments', 'Card tip rate', "DIVIDE ( SUM ( Payments[rate_tips] ), SUM ( Payments[rate_billed] ) )", P1, 'General · Tips & voids')
kpi('Payments', 'Card tip rate', P1, 'General · Tips & voids', 'pts')
M('Payments', 'Card tip rate (full weeks)', full_weeks('Card tip rate'), P1, 'General · Tips & voids')
M('Payments', 'Payments counted', "SUM ( Payments[payments] )", N0, 'General · Tips & voids')
M('Payments', 'Payments counted (week)', wk('[Payments counted]'), N0, 'General · Tips & voids')
M('Voids', 'Items voided', "SUM ( Voids[void_count] )", N0, 'General · Tips & voids')
M('Voids', 'Voided amount', "SUM ( Voids[void_amount] )", USD0, 'General · Tips & voids')
kpi('Voids', 'Items voided', N0, 'General · Tips & voids')
M('Voids', 'Voided amount (week)', wk('[Voided amount]'), USD0, 'General · Tips & voids')
M('Voids', 'Same-person voids', "COALESCE ( CALCULATE ( [Items voided], KEEPFILTERS ( Voids[Void approval] = \"Same person\" ) ), 0 )", N0, 'General · Tips & voids')
M('Voids', 'Same-person void share (week)', wk('DIVIDE ( [Same-person voids], [Items voided] )'), P0, 'General · Tips & voids')
M('Voids', 'Same-person voids (text)', wk('FORMAT ( [Same-person voids], "#,0" ) & " of " & FORMAT ( [Items voided], "#,0" ) & " voids"'), None, 'General · Tips & voids')
M('Voids', 'Top 10 void reasons (week)', topn('Items voided (week)', "Voids[Void reason]", 10), N0, 'General · Tips & voids')
M('Voids', 'Void bar colour', f'''
        VAR r = RANKX ( ALLSELECTED ( Voids[Void reason] ), [Items voided (week)], , DESC )
        RETURN IF ( r = 1, "{RED}", "{GREY}" )''', None, 'Formatting')

# ---------------------------------------------------------------- GENERAL · 4 Restaurants (focus picker, not the store filter)
DSW = '[Discount share of sales (week)]'
M('Sales', 'Chain discount share (week)', f"CALCULATE ( {DSW}, REMOVEFILTERS ( Store ) )", P2, 'General · Restaurants')
M('Sales', 'Out-of-line threshold (week)', "1.5 * [Chain discount share (week)]", P2, 'General · Restaurants')
M('Sales', 'Out-of-line threshold (text)', '"out of line = above " & FORMAT ( [Out-of-line threshold (week)], "0.00%" )', None, 'General · Restaurants')
M('Sales', 'Restaurants with sales (week)', f"COUNTROWS ( FILTER ( {ALLSTORES}, [Gross sales (week)] > 0 ) )", N0, 'General · Restaurants')
M('Sales', 'Restaurants out of line (week)', f'''
        VAR t = [Out-of-line threshold (week)]
        RETURN COALESCE ( COUNTROWS ( FILTER ( {ALLSTORES}, VAR s = {DSW} RETURN NOT ISBLANK ( s ) && s > t ) ), 0 )''', N0, 'General · Restaurants')
M('Sales', 'Restaurants out of line (text)', '''FORMAT ( [Restaurants out of line (week)], "0" ) & " of " & FORMAT ( [Restaurants with sales (week)], "0" )''', None, 'General · Restaurants')
M('Sales', 'Discounts by out-of-line restaurants (week)', f'''
        VAR t = [Out-of-line threshold (week)]
        RETURN SUMX ( FILTER ( {ALLSTORES}, {DSW} > t ), [Discounts given (week)] )''', USD0, 'General · Restaurants')
M('Sales', 'Discounts by everyone else (week)', "CALCULATE ( [Discounts given (week)], REMOVEFILTERS ( Store ) ) - COALESCE ( [Discounts by out-of-line restaurants (week)], 0 )", USD0, 'General · Restaurants')
M('Sales', 'Focus restaurant id', f'''
        VAR p = SELECTEDVALUE ( 'Focus restaurant'[location_id] )
        RETURN IF ( ISBLANK ( p ), MAXX ( TOPN ( 1, FILTER ( {ALLSTORES}, NOT ISBLANK ( {DSW} ) ), {DSW}, DESC ), Store[location_id] ), p )''', '0', 'General · Restaurants')
M('Sales', 'Focus restaurant label', "LOOKUPVALUE ( Store[Restaurant], Store[location_id], [Focus restaurant id] )", None, 'General · Restaurants')
M('Sales', 'Focus restaurant rank', f'''
        VAR f = [Focus restaurant id]
        VAR s = CALCULATE ( {DSW}, REMOVEFILTERS ( Store ), Store[location_id] = f )
        VAR r = COUNTROWS ( FILTER ( {ALLSTORES}, {DSW} > s ) ) + 1
        RETURN "#" & FORMAT ( r, "0" ) & " of " & FORMAT ( [Restaurants with sales (week)], "0" )''', None, 'General · Restaurants')
M('Sales', 'Focus restaurant (text)', f'''
        VAR f = [Focus restaurant id]
        VAR s = CALCULATE ( {DSW}, REMOVEFILTERS ( Store ), Store[location_id] = f )
        RETURN [Focus restaurant label] & " · " & FORMAT ( s, "0.00%" ) & " of its sales in discounts"''', None, 'General · Restaurants')
M('Sales', 'Restaurant discount rank (week)', f'''
        VAR s = {DSW}
        RETURN IF ( ISBLANK ( s ), BLANK (), RANKX ( FILTER ( {ALLSTORES}, NOT ISBLANK ( {DSW} ) ), {DSW}, s, DESC ) )''', '0', 'General · Restaurants')
M('Sales', 'Restaurant bar colour', f'''
        VAR sid = SELECTEDVALUE ( Store[location_id] )
        RETURN SWITCH ( TRUE (), sid = [Focus restaurant id], "{DARK}", {DSW} > [Out-of-line threshold (week)], "{RED}", "{GREY}" )''', None, 'Formatting')
M('Sales', 'Focus discount share (full weeks)', '''
        VAR f = [Focus restaurant id]
        RETURN CALCULATE ( [Discount share (full weeks)], REMOVEFILTERS ( Store ), Store[location_id] = f )''', P2, 'General · Restaurants')
M('Sales', 'Out-of-line line (full weeks)', "1.5 * [Chain discount share (full weeks)]", P2, 'General · Restaurants')

# ---------------------------------------------------------------- RISK · 1 This week
M('EmployeeWeek', 'Employees scored', "COALESCE ( CALCULATE ( COUNTROWS ( EmployeeWeek ), KEEPFILTERS ( NOT ISBLANK ( EmployeeWeek[Risk] ) ) ), 0 )", N0, 'Risk · Employees')
for p, lab in ((1, 'P1'), (2, 'P2'), (3, 'P3')):
    M('EmployeeWeek', f'{lab} employees', f"CALCULATE ( COUNTROWS ( EmployeeWeek ), KEEPFILTERS ( EmployeeWeek[Priority number] = {p} ) )", N0, 'Risk · Employees')
kpi('EmployeeWeek', 'P1 employees', N0, 'Risk · Employees', 'count', SELR)
kpi('EmployeeWeek', 'P2 employees', N0, 'Risk · Employees', 'count', SELR)
M('EmployeeWeek', 'Employees scored (week)', wk('[Employees scored]', SELR), N0, 'Risk · Employees')
M('EmployeeWeek', 'Flagged employees', f"CALCULATE ( COUNTROWS ( EmployeeWeek ), {FLAGGED} )", N0, 'Risk · Employees')
M('EmployeeWeek', 'Flagged employees (week)', wk('[Flagged employees]', SELR), N0, 'Risk · Employees')
M('EmployeeWeek', 'P1 employees per week', "IF ( [Employees scored] > 0, COALESCE ( [P1 employees], 0 ) )", N0, 'Risk · Employees')
M('ManagerWeek', 'Unusual managers', f"COALESCE ( CALCULATE ( COUNTROWS ( ManagerWeek ), {UNUSUAL} ), 0 )", N0, 'Risk · Managers')
kpi('ManagerWeek', 'Unusual managers', N0, 'Risk · Managers', 'count', SELR)
M('ManagerWeek', 'Unusual managers (rule)', f'"{UNUSUAL_MIN_SIGNALS}+ of 4 signals high · " & [Unusual managers (change)]', None, 'Risk · Managers')

# ---------------------------------------------------------------- RISK · 2 Employees
M('EmployeeWeek', 'Employees on the list', f"COALESCE ( CALCULATE ( COUNTROWS ( EmployeeWeek ), {LISTED} ), 0 )", N0, 'Risk · Employees')
M('EmployeeWeek', 'Employees on the list (week)', wk('[Employees on the list]', SELR), N0, 'Risk · Employees')
M('EmployeeWeek', 'Scored this week (text)', '"of " & FORMAT ( [Employees scored (week)], "#,0" ) & " scored this week"', None, 'Risk · Employees')
M('EmployeeWeek', 'Median discount share of the listed (week)',
  wk('MEDIANX ( FILTER ( EmployeeWeek, NOT ISBLANK ( EmployeeWeek[Priority number] ) ), EmployeeWeek[Discount share] )', SELR), P0, 'Risk · Employees')
M('EmployeeWeek', 'Their restaurants (text)',
  wk('"their restaurants: " & FORMAT ( MEDIANX ( FILTER ( EmployeeWeek, NOT ISBLANK ( EmployeeWeek[Priority number] ) ), EmployeeWeek[Store usual] ), "0%" )', SELR), None, 'Risk · Employees')
M('EmployeeWeek', 'New on the list (week)', f'''
        VAR w = {SELR}
        VAR cur = CALCULATETABLE ( VALUES ( EmployeeWeek[employee_id] ), REMOVEFILTERS ( Week ), TREATAS ( {{ w }}, Week[week_start] ), {LISTED} )
        VAR prev = CALCULATETABLE ( VALUES ( EmployeeWeek[employee_id] ), REMOVEFILTERS ( Week ), TREATAS ( {{ w - 7 }}, Week[week_start] ),
            REMOVEFILTERS ( Store ), REMOVEFILTERS ( EmployeeWeek[Priority] ), NOT ISBLANK ( EmployeeWeek[Priority number] ) )
        RETURN COALESCE ( COUNTROWS ( EXCEPT ( cur, prev ) ), 0 )''', N0, 'Risk · Employees')
M('EmployeeWeek', 'Also listed last week (week)', "[Employees on the list (week)] - [New on the list (week)]", N0, 'Risk · Employees')
M('Signals', 'Listed employees with the signal (week)', f'''
        VAR w = {SELR}
        VAR emps = CALCULATETABLE ( VALUES ( EmployeeWeek[employee_id] ), REMOVEFILTERS ( Week ), TREATAS ( {{ w }}, Week[week_start] ), {LISTED} )
        RETURN COALESCE ( CALCULATE ( DISTINCTCOUNT ( Signals[employee_id] ), REMOVEFILTERS ( Week ), TREATAS ( {{ w }}, Week[week_start] ),
            KEEPFILTERS ( Signals[times_usual] >= 2 ), TREATAS ( emps, Signals[employee_id] ) ), 0 )''', N0, 'Risk · Employees')
M('Signals', 'Most common signal', '''
        VAR t = ADDCOLUMNS ( ALL ( Signals[Signal] ), "@n", [Listed employees with the signal (week)] )
        VAR best = TOPN ( 1, t, [@n], DESC )
        RETURN MAXX ( best, [@n] )''', N0, 'Risk · Employees')
M('Signals', 'Most common signal (text)', '''
        VAR t = ADDCOLUMNS ( ALL ( Signals[Signal] ), "@n", [Listed employees with the signal (week)] )
        VAR best = TOPN ( 1, t, [@n], DESC )
        RETURN LOWER ( MAXX ( best, Signals[Signal] ) ) & " ≥ 2× usual"''', None, 'Risk · Employees')
M('Signals', 'Signal bar colour', f'''
        VAR r = RANKX ( ALLSELECTED ( Signals[Signal] ), [Listed employees with the signal (week)], , DESC )
        RETURN IF ( r = 1, "{RED}", "{GREY}" )''', None, 'Formatting')
# one row per employee in the review tables
M('EmployeeWeek', 'Listed (week)', wk(f'IF ( CALCULATE ( COUNTROWS ( EmployeeWeek ), {LISTED} ) > 0, 1 )', SELR), '0', 'Risk · Employees')
M('EmployeeWeek', 'Flagged (week)', wk(f'IF ( CALCULATE ( COUNTROWS ( EmployeeWeek ), {FLAGGED} ) > 0, 1 )', SELR), '0', 'Risk · Employees')
M('EmployeeWeek', 'Priority (week)', wk(f'VAR p = MIN ( EmployeeWeek[Priority number] ) RETURN {PRIO_TEXT}', SELR), None, 'Risk · Employees')
M('EmployeeWeek', 'Priority colour (week)', wk(f'VAR p = MIN ( EmployeeWeek[Priority number] ) RETURN {PRIO_COLOUR}', SELR), None, 'Formatting')
M('EmployeeWeek', 'Risk (week)', wk('MAX ( EmployeeWeek[Risk] )', SELR), P0, 'Risk · Employees')
M('EmployeeWeek', 'Discount share (week)', wk('AVERAGE ( EmployeeWeek[Discount share] )', SELR), P1, 'Risk · Employees')
M('EmployeeWeek', 'Store usual (week)', wk('AVERAGE ( EmployeeWeek[Store usual] )', SELR), P1, 'Risk · Employees')
M('EmployeeWeek', 'Trend (week)', wk('MAX ( EmployeeWeek[Trend] )', SELR), None, 'Risk · Employees')
M('EmployeeWeek', 'Why (week)', wk('MAX ( EmployeeWeek[Why] )', SELR), None, 'Risk · Employees')

# ---------------------------------------------------------------- RISK · 3 Managers
M('ManagerWeek', 'Managers scored', "COALESCE ( CALCULATE ( COUNTROWS ( ManagerWeek ), KEEPFILTERS ( NOT ISBLANK ( ManagerWeek[Manager risk] ) ) ), 0 )", N0, 'Risk · Managers')
M('ManagerWeek', 'Managers scored (week)', wk('[Managers scored]', SELR), N0, 'Risk · Managers')
M('ManagerWeek', 'Manager approvals', "CALCULATE ( SUM ( ManagerWeek[Approvals] ), KEEPFILTERS ( NOT ISBLANK ( ManagerWeek[Manager risk] ) ) )", N0, 'Risk · Managers')
M('ManagerWeek', 'Manager approved amount', "CALCULATE ( SUM ( ManagerWeek[Approved amount] ), KEEPFILTERS ( NOT ISBLANK ( ManagerWeek[Manager risk] ) ) )", USD0, 'Risk · Managers')
M('ManagerWeek', 'Approvals by unusual managers (week)', wk(f'CALCULATE ( [Manager approvals], {UNUSUAL} )', SELR), N0, 'Risk · Managers')
M('ManagerWeek', 'Approvals by everyone else (week)', wk('[Manager approvals]', SELR) + ' - COALESCE ( [Approvals by unusual managers (week)], 0 )', N0, 'Risk · Managers')
M('ManagerWeek', 'Discounts approved (week)', wk('[Manager approved amount]', SELR), USD0, 'Risk · Managers')
M('ManagerWeek', 'Approvals (text)', wk('FORMAT ( [Manager approvals], "#,0" ) & " approvals"', SELR), None, 'Risk · Managers')
M('ManagerWeek', 'Manager risk (week)', wk('MAX ( ManagerWeek[Manager risk] )', SELR), P0, 'Risk · Managers')
M('ManagerWeek', 'Top 10 manager risk (week)', topn('Manager risk (week)', 'Manager[Manager]', 10), P0, 'Risk · Managers')
M('ManagerWeek', 'High signals (week)', wk('MAX ( ManagerWeek[High signals] )', SELR), '0', 'Risk · Managers')
M('ManagerWeek', 'Approvals of the manager (week)', wk('SUM ( ManagerWeek[Approvals] )', SELR), N0, 'Risk · Managers')
M('ManagerWeek', 'Share to one employee (week)', wk('MAX ( ManagerWeek[Share to one employee] )', SELR), P0, 'Risk · Managers')
M('ManagerWeek', 'Own approvals share (week)', wk('MAX ( ManagerWeek[Own approvals share] )', SELR), P0, 'Risk · Managers')
M('ManagerWeek', 'Manager bar colour', f'IF ( [High signals (week)] >= {UNUSUAL_MIN_SIGNALS}, "{RED}", "{GREY}" )', None, 'Formatting')
M('ManagerWeek', 'Unusual managers with the signal (week)', wk(f'''COUNTROWS ( FILTER ( ManagerWeek, ManagerWeek[High signals] >= {UNUSUAL_MIN_SIGNALS}
            && SWITCH ( k, 1, ManagerWeek[h_approvals], 2, ManagerWeek[h_self_approval], 3, ManagerWeek[h_concentration], 4, ManagerWeek[h_voids] ) >= 0.5 ) ) + 0''', SELR)
  .replace('VAR w =', "VAR k = SELECTEDVALUE ( 'Manager signal'[Signal key] )\n        VAR w ="), N0, 'Risk · Managers')

# ---------------------------------------------------------------- RISK · 4 Restaurants (focus picker)
M('EmployeeWeek', 'P1 employees (any)', "COALESCE ( [P1 employees (week)], 0 )", N0, 'Risk · Restaurants')
M('EmployeeWeek', 'P2 employees (any)', "COALESCE ( [P2 employees (week)], 0 )", N0, 'Risk · Restaurants')
M('EmployeeWeek', 'Flag score (week)', "3 * [P1 employees (any)] + [P2 employees (any)]", N0, 'Risk · Restaurants')
M('EmployeeWeek', 'Restaurants with P1 (week)', f"COALESCE ( COUNTROWS ( FILTER ( {ALLSTORES}, [P1 employees (any)] > 0 ) ), 0 )", N0, 'Risk · Restaurants')
M('EmployeeWeek', 'Restaurants with P1 or P2 (week)', f"COALESCE ( COUNTROWS ( FILTER ( {ALLSTORES}, [Flag score (week)] > 0 ) ), 0 )", N0, 'Risk · Restaurants')
M('EmployeeWeek', 'Restaurants (text)', f'"of " & FORMAT ( COUNTROWS ( ALL ( Store ) ), "0" ) & " restaurants"', None, 'Risk · Restaurants')
M('EmployeeWeek', 'Flag rank (week)', f'''
        VAR s = [Flag score (week)]
        RETURN IF ( s > 0, RANKX ( FILTER ( {ALLSTORES}, [Flag score (week)] > 0 ), [Flag score (week)], s, DESC, Dense ) )''', '0', 'Risk · Restaurants')
M('EmployeeWeek', 'Focus risk restaurant id', f'''
        VAR p = SELECTEDVALUE ( 'Focus restaurant'[location_id] )
        RETURN IF ( ISBLANK ( p ), MAXX ( TOPN ( 1, {ALLSTORES}, [Flag score (week)], DESC ), Store[location_id] ), p )''', '0', 'Risk · Restaurants')
M('EmployeeWeek', 'Focus risk restaurant', "LOOKUPVALUE ( Store[Restaurant], Store[location_id], [Focus risk restaurant id] )", None, 'Risk · Restaurants')
M('EmployeeWeek', 'Focus P1 · P2 (text)', '''
        VAR f = [Focus risk restaurant id]
        RETURN CALCULATE ( FORMAT ( [P1 employees (any)], "0" ) & " P1 · " & FORMAT ( [P2 employees (any)], "0" ) & " P2", REMOVEFILTERS ( Store ), Store[location_id] = f )''', None, 'Risk · Restaurants')
M('EmployeeWeek', 'Focus flagged change', f'''
        VAR f = [Focus risk restaurant id]
        VAR c = CALCULATE ( COALESCE ( [Flagged employees (week)], 0 ), REMOVEFILTERS ( Store ), Store[location_id] = f )
        VAR p = CALCULATE ( COALESCE ( {wk('[Flagged employees]', SELR, 1).strip()}, 0 ), REMOVEFILTERS ( Store ), Store[location_id] = f )
        RETURN [Focus risk restaurant] & " · " & IF ( c = p, "same as last week", IF ( c > p, "▲ ", "▼ " ) & FORMAT ( ABS ( c - p ), "0" ) & " vs last week" )''', None, 'Risk · Restaurants')
M('ManagerWeek', 'Unusual managers at focus (week)', '''
        VAR f = [Focus risk restaurant id]
        RETURN CALCULATE ( [Unusual managers (week)], REMOVEFILTERS ( Store ), Store[location_id] = f )''', N0, 'Risk · Restaurants')
M('ManagerWeek', 'Unusual managers at focus (text)', f'"at " & [Focus risk restaurant] & " · {UNUSUAL_MIN_SIGNALS}+ of 4 signals high"', None, 'Risk · Restaurants')
M('EmployeeWeek', 'Flagged at focus (week)', '''
        VAR f = [Focus risk restaurant id]
        RETURN CALCULATE ( [Flagged (week)], KEEPFILTERS ( Store[location_id] = f ) )''', '0', 'Risk · Restaurants')

# ---------------------------------------------------------------- EXPEDIENT (Employee slicer + week picker)
M('EmployeeWeek', 'Expedient risk (text)', wk(f'''VAR r = MAX ( EmployeeWeek[Risk] )
        VAR p = MIN ( EmployeeWeek[Priority number] )
        RETURN IF ( ISBLANK ( r ), "not scored", FORMAT ( r, "0%" ) & " · " & COALESCE ( {PRIO_TEXT}, "not listed" ) )''', SELR), None, 'Expedient')
M('EmployeeWeek', 'Expedient risk colour', wk(f'VAR p = MIN ( EmployeeWeek[Priority number] ) RETURN SWITCH ( p, 1, "{RED}", 2, "{AMBER}", "#FFFFFF" )', SELR), None, 'Formatting')
M('EmployeeWeek', 'Expedient percentile (text)', wk('''VAR pc = MAX ( EmployeeWeek[Risk percentile] )
        RETURN IF ( ISBLANK ( pc ), "fewer than 30 checks this week", "top " & FORMAT ( MAX ( 1, ROUND ( ( 1 - pc ) * 100, 0 ) ), "0" ) & "% of employees this week" )''', SELR), None, 'Expedient')
M('EmployeeWeek', 'Works at', wk('VAR loc = MAX ( EmployeeWeek[location_id] ) RETURN COALESCE ( LOOKUPVALUE ( Store[Restaurant], Store[location_id], loc ), "—" )', SELR), None, 'Expedient')
M('EmployeeWeek', 'Works at (text)', wk('FORMAT ( SUM ( EmployeeWeek[Checks] ), "#,0" ) & " checks · " & FORMAT ( SUM ( EmployeeWeek[Sales] ), "$#,0" ) & " this week"', SELR), None, 'Expedient')
M('ManagerHistory', 'Approvals by manager', "SUM ( ManagerHistory[approvals] )", N0, 'Expedient')
M('ManagerHistory', 'Current manager', '''
        VAR t = TOPN ( 1, ManagerHistory, ManagerHistory[approvals_recent], DESC, ManagerHistory[To], DESC )
        VAR m = MAXX ( t, ManagerHistory[manager_id] )
        RETURN IF ( ISBLANK ( m ), "—", LOOKUPVALUE ( Manager[Manager], Manager[manager_id], m ) )''', None, 'Expedient')
M('ManagerHistory', 'Current manager (text)', '''
        VAR t = TOPN ( 1, ManagerHistory, ManagerHistory[approvals_recent], DESC, ManagerHistory[To], DESC )
        VAR best = MAXX ( t, ManagerHistory[approvals_recent] )
        VAR total = SUM ( ManagerHistory[approvals_recent] )
        RETURN IF ( ISBLANK ( best ), "no approvals on record", FORMAT ( DIVIDE ( best, total ), "0%" ) & " of approvals, last 4 weeks" )''', None, 'Expedient')
M('EmployeeWeek', 'Own history (week)', wk('COALESCE ( MAX ( EmployeeWeek[Trend] ), "n/a" )', SELR), None, 'Expedient')
M('EmployeeWeek', 'Weeks at P1 or P2 (text)', f'''
        VAR w = {SELR}
        VAR l = CALCULATE ( COUNTROWS ( EmployeeWeek ), REMOVEFILTERS ( Week ), EmployeeWeek[week_start] <= w, EmployeeWeek[Priority number] IN {{ 1, 2 }} )
        VAR s = CALCULATE ( COUNTROWS ( EmployeeWeek ), REMOVEFILTERS ( Week ), EmployeeWeek[week_start] <= w, NOT ISBLANK ( EmployeeWeek[Risk] ) )
        RETURN FORMAT ( COALESCE ( l, 0 ), "0" ) & " of " & FORMAT ( COALESCE ( s, 0 ), "0" )''', None, 'Expedient')
TYPICAL = 'REMOVEFILTERS ( Employee ), REMOVEFILTERS ( Store )'
for name, colname, fmt in (('Employee sales', 'Sales', USD0), ('Employee discount share', 'Discount share', P0),
                           ('Employee cash ratio', 'Cash or no tip ratio', X2), ('Employee risk', 'Risk', P0)):
    M('EmployeeWeek', name, f"AVERAGE ( EmployeeWeek[{colname}] )", fmt, 'Expedient')
    if name != 'Employee risk':
        M('EmployeeWeek', name.replace('Employee', 'Typical'), f"CALCULATE ( MEDIAN ( EmployeeWeek[{colname}] ), {TYPICAL} )", fmt, 'Expedient')
M('EmployeeWeek', 'Their store usual share', "AVERAGE ( EmployeeWeek[Store usual] )", P0, 'Expedient')
M('EmployeeWeek', 'Employee risk colour', f'VAR p = MIN ( EmployeeWeek[Priority number] ) RETURN {PRIO_COLOUR}', None, 'Formatting')
M('Signals', 'Times usual (week)', wk('MAX ( Signals[times_usual] )', SELR), '0.00"×"', 'Expedient')
M('Signals', 'Observed (week)', wk('MAX ( Signals[Observed] )', SELR), N0, 'Expedient')
M('Signals', 'Expected (week)', wk('MAX ( Signals[Expected] )', SELR), X2, 'Expedient')
M('Signals', 'Signal colour (week)', f'IF ( [Times usual (week)] >= 2, "{RED}", "{GREY}" )', None, 'Formatting')
M('EmployeeWeek', 'Why the model flagged them', wk('VAR t = MAX ( EmployeeWeek[Why] ) RETURN IF ( ISBLANK ( t ), "Not on the review list this week.", t )', SELR), None, 'Expedient')
M('AIExpedient', 'AI summary (week)', wk('VAR t = MAX ( AIExpedient[AI summary] ) RETURN IF ( ISBLANK ( t ), "The AI summary is written for the top employees of each week.", t )', SELR), None, 'Expedient')
M('Employee', 'Selected employee', '''IF ( HASONEVALUE ( Employee[Employee] ), VALUES ( Employee[Employee] ) & " · risk in the week of " & FORMAT ( [Selected risk week], "mmm d" ), "Pick one employee" )''', None, 'Expedient')

# ---------------------------------------------------------------- calculated tables
CALC = {
    'Hour': ('''
        SELECTCOLUMNS (
            GENERATESERIES ( 0, 23, 1 ),
            "hour_number", [Value],
            "Hour", FORMAT ( MOD ( [Value] + 11, 12 ) + 1, "0" ) & IF ( [Value] < 12, "am", "pm" ),
            "Hour order", MOD ( [Value] + 14, 24 ),
            "In service", IF ( [Value] >= 10 || [Value] <= 1, "Yes", "No" )
        )''', [('hour_number', 'int64', {'hidden': True}), ('Hour', 'string', {'sortBy': 'Hour order'}), ('Hour order', 'int64', {'hidden': True}),
               ('In service', 'string', {'hidden': True})]),
    'Week picker': ('''
        SELECTCOLUMNS ( Week,
            "Week start", Week[week_start],
            "Week", Week[Week (Thu–Wed)] & IF ( Week[Partial week], " (partial)", "" ),
            "Week order", - INT ( Week[week_start] ) )''',
                    [('Week start', 'dateTime', {'format': 'mmm d, yyyy', 'hidden': True}), ('Week', 'string', {'sortBy': 'Week order'}),
                     ('Week order', 'int64', {'hidden': True})]),
    'Focus restaurant': ('''
        SELECTCOLUMNS ( Store, "location_id", Store[location_id], "Focus restaurant name", Store[Restaurant] )''',
                         [('location_id', 'int64', {'hidden': True}), ('Focus restaurant name', 'string', {})]),
    'Manager signal': ('''
        DATATABLE ( "Signal", STRING, "Signal key", INTEGER,
            { { "Approves many discounts", 1 }, { "Approves their own", 2 }, { "Approves for one employee", 3 }, { "Approves many voids", 4 } } )''',
                       [('Signal', 'string', {'sortBy': 'Signal key'}), ('Signal key', 'int64', {'hidden': True})]),
}

RELATIONSHIPS = [('Calendar', 'week_start', 'Week', 'week_start')]
for t in ('Sales', 'Payments', 'DiscountUses', 'Voids'):
    RELATIONSHIPS.append((t, 'business_date', 'Calendar', 'Date'))
for t in ('Sales', 'Payments', 'DiscountUses', 'Voids', 'EmployeeWeek', 'ManagerWeek', 'ManagerHistory'):
    RELATIONSHIPS.append((t, 'location_id', 'Store', 'location_id'))
for t in ('EmployeeWeek', 'ManagerWeek', 'Signals', 'AIExpedient'):
    RELATIONSHIPS.append((t, 'week_start', 'Week', 'week_start'))
for t in ('EmployeeWeek', 'Signals', 'ManagerHistory', 'AIExpedient'):
    RELATIONSHIPS.append((t, 'employee_id', 'Employee', 'employee_id'))
RELATIONSHIPS += [('Sales', 'revenue_center_id', 'Channel', 'revenue_center_id'), ('Sales', 'hour', 'Hour', 'hour_number'),
                  ('DiscountUses', 'discount_id', 'Discount', 'discount_id'),
                  ('ManagerWeek', 'manager_id', 'Manager', 'manager_id'), ('ManagerHistory', 'manager_id', 'Manager', 'manager_id')]


def escribir(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text.rstrip('\n') + '\n')


def all_columns():
    cols = {}
    for t, spec in TABLES.items():
        cols[t] = [c[1] for c in spec['cols']] + [c[0] for c in spec.get('extra_cols', [])]
    for t, (_, cs) in CALC.items():
        cols[t] = [c[0] for c in cs]
    cols['Refresh info'] = ['Refreshed at']
    return cols


def check_names():
    cols = all_columns()
    names = [m[1] for m in MEASURES]
    dup = {n for n in names if names.count(n) > 1}
    assert not dup, f'duplicated measures: {dup}'
    every_col = {c for cs in cols.values() for c in cs}
    clash = set(names) & every_col
    assert not clash, f'measure names equal to column names: {clash}'
    for t, c, tt, tc in RELATIONSHIPS:
        assert c in cols[t] and tc in cols[tt], (t, c, tt, tc)
    for t, name, expr, _, _ in MEASURES:
        assert t in cols, t
        for tab, col in re.findall(r"'?([A-Za-z][A-Za-z ]*?)'?\[([^\]]+)\]", expr):
            tab = tab.strip()
            if tab in cols:
                assert col in cols[tab], f'{tab}[{col}] in measure {name}'
        for ref in re.findall(r"(?<![A-Za-z'\]])\[([^\]]+)\]", expr):
            assert ref in names or ref.startswith('@'), f'unknown measure [{ref}] in {name}'


def generar(local=False):
    check_names()
    sm = os.path.join(PROJECT, f'{NAME}.SemanticModel')
    d = os.path.join(sm, 'definition')
    escribir(os.path.join(sm, 'definition.pbism'),
             '{\n  "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",\n  "version": "4.2",\n  "settings": {}\n}')
    escribir(os.path.join(d, 'database.tmdl'), 'database\n\tcompatibilityLevel: 1601\n')
    if os.path.isdir(os.path.join(d, 'tables')):
        for f in os.listdir(os.path.join(d, 'tables')):
            if f.endswith('.tmdl'):
                os.remove(os.path.join(d, 'tables', f))
    tablas = list(TABLES) + list(CALC) + ['Refresh info']
    params = ['Host', 'HTTP path', 'Catalog', 'Final schema', 'AI expedients table', 'Data source', 'Local folder']
    escribir(os.path.join(d, 'model.tmdl'), '\n'.join([
        'model Model', '\tculture: en-US', '\tdefaultPowerBIDataSourceVersion: powerBI_V3', '\tdiscourageImplicitMeasures',
        '\tsourceQueryCulture: en-US', '\tdataAccessOptions', '\t\tlegacyRedirects', '\t\treturnErrorValuesAsNull', '',
        'queryGroup Parameters', '',
        'annotation PBI_QueryOrder = [' + ','.join(f'"{n}"' for n in params + list(TABLES) + ['Refresh info']) + ']', '',
    ] + [f'ref table {q(t)}' for t in tablas]))

    def parametro(nombre, valor, doc, lista=None):
        lst = ('List={' + ', '.join(f'"{v}"' for v in lista) + f'}}, DefaultValue="{valor}", ') if lista else ''
        meta = f'meta [IsParameterQuery=true, {lst}Type="Text", IsParameterQueryRequired=true]'
        v = valor.replace('"', '""')
        return [f'/// {doc}', f'expression {q(nombre)} = "{v}" {meta}', f'\tlineageTag: {tag(nombre)}', '\tqueryGroup: Parameters', '',
                '\tannotation PBI_ResultType = Text', '']
    local_dir = os.path.join(PROJECT, '_local_data') if local else LOCAL_DIR_PLACEHOLDER
    escribir(os.path.join(d, 'expressions.tmdl'), '\n'.join(
        parametro('Host', HOST, 'Databricks workspace host name (placeholder: replace with your workspace).')
        + parametro('HTTP path', HTTP_PATH, 'HTTP path of the Databricks SQL warehouse (placeholder: replace with your warehouse).')
        + parametro('Catalog', CATALOG, 'Unity Catalog catalog with the schemas silver, gold and semantic.')
        + parametro('Final schema', FINAL_SCHEMA, 'Schema of the final tables employee_risk_week and manager_risk_week.')
        + parametro('AI expedients table', AI_TABLE, 'Full name (catalog.schema.table) of the AI expedients table.')
        + parametro('Data source', 'Local folder' if local else 'Databricks', 'Databricks (delivery) or Local folder (Parquet files from tools/export_local.py, for testing).',
                    ['Databricks', 'Local folder'])
        + parametro('Local folder', local_dir, 'Folder with the Parquet files (only when Data source = Local folder).')))

    for t, spec in TABLES.items():
        partes = [f'table {q(t)}', f'\tlineageTag: {tag(t)}', '']
        for src, name, tipo, opt in spec['cols']:
            partes.append(col_tmdl(name, TMDL_TYPE[tipo], opt, name))
        for name, tipo, opt in spec.get('extra_cols', []):
            partes.append(col_tmdl(name, TMDL_TYPE[tipo], opt, name))
        for mt, name, expr, fmt, folder in MEASURES:
            if mt == t:
                partes.append(medida_tmdl(t, name, expr, fmt, folder))
        partes += [f'\tpartition {q(t)} = m', '\t\tmode: import', '\t\tsource =', ind(m_partition(t, spec), 4), '',
                   '\tannotation PBI_ResultType = Table', '']
        escribir(os.path.join(d, 'tables', f'{t}.tmdl'), '\n'.join(partes))

    for t, (expr, cols) in CALC.items():
        partes = [f'table {q(t)}', f'\tlineageTag: {tag(t)}', '']
        for name, dtype, opt in cols:
            partes.append(col_tmdl(name, dtype, opt, f'[{name}]'))
        for mt, name, mexpr, fmt, folder in MEASURES:
            if mt == t:
                partes.append(medida_tmdl(t, name, mexpr, fmt, folder))
        partes += [f'\tpartition {q(t)} = calculated', '\t\tmode: import', '\t\tsource =', ind(expr, 4), '']
        escribir(os.path.join(d, 'tables', f'{t}.tmdl'), '\n'.join(partes))

    escribir(os.path.join(d, 'tables', 'Refresh info.tmdl'), '\n'.join([
        "table 'Refresh info'", f'\tlineageTag: {tag("Refresh info")}', '\tisHidden', '',
        "\tcolumn 'Refreshed at'", '\t\tdataType: dateTime', '\t\tformatString: General Date', f'\t\tlineageTag: {tag("Refreshed at")}',
        '\t\tsummarizeBy: none', "\t\tsourceColumn: Refreshed at", '',
        "\tpartition 'Refresh info' = m", '\t\tmode: import', '\t\tsource =',
        '\t\t\t\tlet', '\t\t\t\t    Source = #table(type table [#"Refreshed at" = datetime], {{DateTime.LocalNow()}})', '\t\t\t\tin', '\t\t\t\t    Source', '',
        '\tannotation PBI_ResultType = Table', '']))

    rel = []
    for ft, fc, tt, tc in RELATIONSHIPS:
        rel += [f'relationship {tag("rel" + ft + fc + tt)}', f'\tfromColumn: {q(ft)}.{q(fc)}', f'\ttoColumn: {q(tt)}.{q(tc)}', '']
    escribir(os.path.join(d, 'relationships.tmdl'), '\n'.join(rel))


if __name__ == '__main__':
    import desktop_guard
    desktop_guard.check()
    generar(local='--local' in sys.argv)
    print('model generated:', len(TABLES) + len(CALC) + 1, 'tables,', len(MEASURES), 'measures,', len(RELATIONSHIPS), 'relationships')
