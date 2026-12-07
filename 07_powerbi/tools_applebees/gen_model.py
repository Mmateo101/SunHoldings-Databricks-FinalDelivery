"""Generates the semantic model (TMDL) of the Applebee's Discount Dashboard.

Every table is one read-only SELECT from tools_applebees/queries.py, run through the Databricks connector (Databricks.Query with
native SQL, import mode) or, for local testing, read from the Parquet files written by export_local.py.
Pattern adapted from the user's gen_modelo.py (Tablero Egresados): parameters, M written as an indented block, measures
with display folders, calculated tables, field parameter, relationships.
Usage: python tools_applebees/gen_model.py [--local]     (--local: 'Data source' = Local folder; default Databricks)
"""
import os, re, sys, textwrap, uuid

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from queries import TABLES  # noqa: E402

NAME = 'Applebees Dashboards'
PROJECT = os.path.normpath(os.path.join(AQUI, '..'))
HOST = 'your-workspace.cloud.databricks.com'
HTTP_PATH = '/sql/1.0/warehouses/your-warehouse-id'
CATALOG = 'applebees_semantic'
LOCAL_DIR = os.path.join(PROJECT, '_local_data')

# Palette (warm neutrals, one red for risk). Same values as gen_report.py
RED, AMBER, SAND, GREY = '#B23A2E', '#D48A3A', '#CDBBA7', '#B5AAA0'
HEAT = ['#F6EFE6', '#EBD9C4', '#D9B48E', '#BD8458', '#8E5536']


def tag(s):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, 'applebees-pbi/' + s))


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
        f'    Sql = Text.Replace({m_text(spec["sql"])}, "{{cat}}", Catalog),',
        '    Source = if #"Data source" = "Databricks"',
        '        then Databricks.Query(Host, #"HTTP path", [Catalog = Catalog, Database = null, EnableAutomaticProxyDiscovery = null])(Sql)',
        f'        else Parquet.Document(File.Contents(#"Local folder" & "\\{table}.parquet")),',
        '    Selected = Table.SelectColumns(Source, {' + ', '.join(f'"{c}"' for c in src) + '}),',
        '    Renamed = Table.RenameColumns(Selected, {' + ', '.join(f'{{"{a}", "{b}"}}' for a, b in ren) + '}),',
        '    Typed = Table.TransformColumnTypes(Renamed, {' + ', '.join(f'{{"{a}", {t}}}' for a, t in typ) + '})',
    ]
    if table == 'Employee':  # label for the slicer: name and ID (the local copy already says "Employee <id>")
        spec = dict(spec, m_extra='Table.AddColumn(Typed, "Employee", each if Text.StartsWith([Employee name], "Employee ") then [Employee name] '
                                  'else [Employee name] & " · " & Text.From([Employee ID]), type text)')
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


# ---------------------------------------------------------------- measures
USD0, USD2, P2, P1, N0, D2 = r'\$#,0', r'\$#,0.00', '0.00%', '0.0%', '#,0', '#,0.00'


def heat(measure):
    """Background colour of a weekday x hour matrix cell: 5 warm steps between the smallest and largest visible cell."""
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
        RETURN IF ( ISBLANK ( v ), BLANK (), IF ( DIVIDE ( v - lo, hi - lo ) >= 0.6, "#FFFFFF", "#2E2724" ) )'''


# Weeks shown on the review list: the weeks picked in 'Review weeks', or the latest week when nothing is picked
WEEKS = '''VAR lw = [Latest review week]
        VAR picked = ISFILTERED ( 'Review weeks'[Review week] )
        VAR wk = FILTER ( ALL ( 'Review weeks'[Review week] ), IF ( picked, 'Review weeks'[Review week] IN VALUES ( 'Review weeks'[Review week] ), 'Review weeks'[Review week] = lw ) )'''


def on_list(cond, zero=True):
    calc = f"CALCULATE ( COUNTROWS ( ReviewList ), KEEPFILTERS ( TREATAS ( wk, ReviewList[Week starting] ) ){cond} )"
    return f'''
        {WEEKS}
        RETURN {"COALESCE ( " + calc + ", 0 )" if zero else calc}'''


PICK = 'HASONEVALUE ( Employee[Employee ID] )'
D1 = '#,0.0'
GREEN = '#6B8F5E'
INK = '#2E2724'


def on_list_avg(expr):
    """An aggregate of ReviewList over the shown weeks (picked weeks, or the latest week)."""
    return f'''
        {WEEKS}
        RETURN CALCULATE ( {expr}, KEEPFILTERS ( TREATAS ( wk, ReviewList[Week starting] ) ) )'''


# Last business date in the selected period (the two 4-week windows of the sales-change measure end there)
LAST = "VAR last = CALCULATE ( MAX ( 'Calendar'[Date] ), ALLSELECTED ( 'Calendar' ) )"


def vs_chain(m, chain, fmt):
    """Text for a KPI card: the selected restaurants' value, then the whole chain's value."""
    return f'IF ( ISBLANK ( [{m}] ), BLANK (), FORMAT ( [{m}], "{fmt}" ) & "  ·  chain " & FORMAT ( [{chain}], "{fmt}" ) )'


def flag(m, high_is_bad=True):
    """Watch point of one restaurant: 1 when it is in the worst quarter of all restaurants (date, weekday and channel filters apply)."""
    pct, op = ('0.75', '>') if high_is_bad else ('0.25', '<')
    return f'''
        VAR v = [{m}]
        VAR t = PERCENTILEX.INC ( FILTER ( ALL ( Store ), NOT ISBLANK ( [{m}] ) ), [{m}], {pct} )
        RETURN IF ( ISBLANK ( v ) || NOT HASONEVALUE ( Store[Store] ), BLANK (), IF ( v {op} t, 1, 0 ) )'''


def flag_colour(f):
    return f'IF ( [{f}] = 1, "{RED}" )'

MEASURES = [
    # table, name, expression, format, folder
    ('Sales', 'Gross sales', "SUM ( Sales[gross_sales] )", USD0, 'Sales'),
    ('Sales', 'Checks', "SUM ( Sales[check_count] )", N0, 'Sales'),
    ('Sales', 'Average check', "DIVIDE ( [Gross sales], [Checks] )", USD2, 'Sales'),
    ('Sales', 'Off-premise share', "DIVIDE ( CALCULATE ( [Gross sales], KEEPFILTERS ( Channel[Revenue center] <> \"In-Store\" ) ), [Gross sales] )", P2, 'Sales'),
    ('Sales', 'Sales heat value', "[Gross sales]", USD0, 'Formatting'),
    ('Sales', 'Sales heat colour', heat('Gross sales'), None, 'Formatting'),
    ('Sales', 'Sales heat text', heat_text('Gross sales'), None, 'Formatting'),
    ('Sales', 'Discount rate', "DIVIDE ( SUM ( Sales[rate_discount] ), SUM ( Sales[rate_gross] ) )", P2, 'Discounts'),
    ('Sales', 'Money discounted', "SUM ( Sales[discount_amount] )", USD0, 'Discounts'),
    ('Sales', 'Discounts applied', "SUM ( Sales[discount_uses] )", N0, 'Discounts'),
    ('Sales', 'Money-off share', "DIVIDE ( SUM ( Sales[discount_uses_money_off] ), SUM ( Sales[discount_uses] ) )", P2, 'Discounts'),
    ('Sales', 'Check-level discount money', "SUM ( Sales[check_discount_amount] )", USD0, 'Discounts'),
    ('Sales', 'Check-level discount uses', "SUM ( Sales[check_discount_uses] )", N0, 'Discounts'),
    ('Sales', 'Item-level discount money', "SUM ( Sales[item_discount_amount] )", USD0, 'Discounts'),
    ('Sales', 'Item-level discount uses', "SUM ( Sales[item_discount_uses] )", N0, 'Discounts'),
    ('Sales', 'Share of checks with a discount', "DIVIDE ( SUM ( Sales[discounted_checks] ), SUM ( Sales[discount_complete_checks] ) )", P2, 'Discounts'),
    ('Sales', 'Discount heat colour', heat('Discount rate'), None, 'Formatting'),
    ('Sales', 'Discount heat text', heat_text('Discount rate'), None, 'Formatting'),

    ('Payments', 'Gratuity rate', "DIVIDE ( SUM ( Payments[rate_tips] ), SUM ( Payments[rate_billed] ) )", P2, 'Gratuity'),
    ('Payments', 'Tips recorded', "SUM ( Payments[tips] )", USD0, 'Gratuity'),
    ('Payments', 'Cash check share', "DIVIDE ( SUM ( Payments[checks_with_cash] ), SUM ( Payments[checks] ) )", P2, 'Gratuity'),
    ('Payments', 'Checks by tip outcome', "SUM ( Payments[checks] )", N0, 'Gratuity'),
    ('TipDistribution', 'Share of checks', "DIVIDE ( SUM ( TipDistribution[checks] ), CALCULATE ( SUM ( TipDistribution[checks] ), REMOVEFILTERS ( TipDistribution[Tip as % of the check] ) ) )", P1, 'Gratuity'),
    ('MoneyFlow', 'Flow amount', "SUM ( MoneyFlow[amount] )", USD0, 'Sales'),

    ('Voids', 'Voids', "SUM ( Voids[void_count] )", N0, 'Voids'),
    ('Voids', 'Void amount', "SUM ( Voids[void_amount] )", USD0, 'Voids'),
    ('Voids', 'Self-approved voids', "COALESCE ( CALCULATE ( [Voids], Voids[Void approval] = \"Self-approved\" ), 0 )", N0, 'Voids'),

    ('DiscountUses', 'Code uses', "SUM ( DiscountUses[uses] )", N0, 'Discount codes'),
    ('DiscountUses', 'Code amount', "SUM ( DiscountUses[discount_amount] )", USD0, 'Discount codes'),
    ('DiscountUses', 'Discounts without a manager', "COALESCE ( CALCULATE ( [Code uses], DiscountUses[Approval] = \"No manager recorded\" ), 0 )", N0, 'Discount codes'),
    ('DiscountUses', 'Self-approved or unrecorded uses', "CALCULATE ( [Code uses], KEEPFILTERS ( DiscountUses[Approval] <> \"Approved by another person\" ) )", N0, 'Discount codes'),
    ('DiscountUses', 'Top 12 code amount', '''
        VAR amt = [Code amount]
        VAR r = RANKX ( ALLSELECTED ( Discount[Code] ), CALCULATE ( [Code amount], REMOVEFILTERS ( Discount[Meaning confidence] ) ), , DESC )
        RETURN IF ( NOT ISBLANK ( amt ) && r <= 12, amt )''', USD0, 'Discount codes'),
    ('DiscountUses', 'Top 10 check-level amount', '''
        VAR amt = CALCULATE ( [Code amount], KEEPFILTERS ( Discount[Level] = "check" ) )
        VAR r = RANKX ( ALLSELECTED ( Discount[Code] ), CALCULATE ( [Code amount], Discount[Level] = "check" ), , DESC )
        RETURN IF ( NOT ISBLANK ( amt ) && r <= 10, amt )''', USD0, 'Discount codes'),
    ('DiscountUses', 'Top 10 item-level amount', '''
        VAR amt = CALCULATE ( [Code amount], KEEPFILTERS ( Discount[Level] = "item" ) )
        VAR r = RANKX ( ALLSELECTED ( Discount[Code] ), CALCULATE ( [Code amount], Discount[Level] = "item" ), , DESC )
        RETURN IF ( NOT ISBLANK ( amt ) && r <= 10, amt )''', USD0, 'Discount codes'),
    ('DiscountUses', 'Codes used', "DISTINCTCOUNT ( DiscountUses[discount_id] )", N0, 'Discount codes'),
    ('DiscountUses', 'Codes without a public definition', "COALESCE ( CALCULATE ( COUNTROWS ( Discount ), Discount[Meaning confidence] = \"Not found online\" ), 0 )", N0, 'Discount codes'),
    ('DiscountUses', 'Money on unconfirmed codes', "CALCULATE ( [Code amount], Discount[Meaning confidence] = \"Not found online\" )", USD0, 'Discount codes'),
    ('DiscountUses', 'Unconfirmed share of code money', "DIVIDE ( [Money on unconfirmed codes], [Code amount] )", P2, 'Discount codes'),

    ('ItemsChecks', 'Items per check', "DIVIDE ( SUM ( ItemsChecks[items] ), SUM ( ItemsChecks[checks] ) )", D2, 'Items'),
    ('ItemsChecks', 'Average item price', "DIVIDE ( SUM ( ItemsChecks[items_sales] ), SUM ( ItemsChecks[items] ) )", USD2, 'Items'),
    ('ItemsChecks', 'Paid items', "SUM ( ItemsChecks[items] )", N0, 'Items'),
    ('ItemsChecks', 'Paid item sales', "SUM ( ItemsChecks[items_sales] )", USD0, 'Items'),
    ('ItemsChecks', 'Checks by paid items', "SUM ( ItemsChecks[checks] )", N0, 'Items'),
    ('ItemCategories', 'Category items', "SUM ( ItemCategories[items] )", N0, 'Items'),
    ('ItemCategories', 'Category average price', "DIVIDE ( SUM ( ItemCategories[items_sales] ), SUM ( ItemCategories[items] ) )", USD2, 'Items'),
    ('TopItems', 'Top 10 item units', '''
        VAR u = SUM ( TopItems[units] )
        VAR r = RANKX ( ALLSELECTED ( TopItems[Item] ), CALCULATE ( SUM ( TopItems[units] ) ), , DESC )
        RETURN IF ( NOT ISBLANK ( u ) && r <= 10, u )''', N0, 'Items'),

    ('StoreKPI', 'Stores', "COUNTROWS ( StoreKPI )", N0, 'Stores'),
    ('StoreKPI', 'Outlier stores', "COALESCE ( CALCULATE ( COUNTROWS ( StoreKPI ), StoreKPI[Store status] = \"Outlier\" ), 0 )", N0, 'Stores'),
    ('StoreKPI', 'Median store discount rate', "MAX ( StoreKPI[peer_median_rate] )", P2, 'Stores'),
    ('StoreKPI', 'Store outlier cutoff', "MAX ( StoreKPI[outlier_threshold] )", P2, 'Stores'),
    ('StoreKPI', 'Store rate', "MAX ( StoreKPI[Store discount rate] )", P2, 'Stores'),
    ('StoreKPI', 'Store sales', "SUM ( StoreKPI[Store gross sales] )", USD0, 'Stores'),
    ('StoreKPI', 'Store status colour', f"IF ( SELECTEDVALUE ( StoreKPI[Store status] ) = \"Outlier\", \"{RED}\", \"{GREY}\" )", None, 'Formatting'),

    ('ManagerKPI', 'Eligible managers', "COUNTROWS ( ManagerKPI )", N0, 'Managers'),
    ('ManagerKPI', 'Outlier managers', "COALESCE ( CALCULATE ( COUNTROWS ( ManagerKPI ), ManagerKPI[Manager status] = \"Outlier\" ), 0 )", N0, 'Managers'),
    ('ManagerKPI', 'Median manager rate', "MAX ( ManagerKPI[peer_median_rate] )", P2, 'Managers'),
    ('ManagerKPI', 'Manager outlier cutoff', "MAX ( ManagerKPI[outlier_threshold] )", P2, 'Managers'),
    ('ManagerKPI', 'Manager approvals', "SUM ( ManagerKPI[Approvals] )", N0, 'Managers'),
    ('ManagerKPI', 'Manager approved rate', "MAX ( ManagerKPI[Approved rate] )", P2, 'Managers'),
    ('ManagerKPI', 'Manager status colour', f"IF ( SELECTEDVALUE ( ManagerKPI[Manager status] ) = \"Outlier\", \"{RED}\", BLANK () )", None, 'Formatting'),

    ('EmployeeKPI', 'Eligible employees', "COUNTROWS ( EmployeeKPI )", N0, 'Employees'),
    ('EmployeeKPI', 'Outlier employees', "COALESCE ( CALCULATE ( COUNTROWS ( EmployeeKPI ), EmployeeKPI[Employee status] = \"Outlier\" ), 0 )", N0, 'Employees'),
    ('EmployeeKPI', 'Money above median rate', "CALCULATE ( SUM ( EmployeeKPI[Money above median] ), EmployeeKPI[Employee status] = \"Outlier\" )", USD0, 'Employees'),
    ('EmployeeKPI', 'Median employee rate', "MAX ( EmployeeKPI[Store median rate] )", P2, 'Employees'),
    ('EmployeeKPI', 'Employee outlier cutoff', "MAX ( EmployeeKPI[outlier_threshold] )", P2, 'Employees'),
    ('EmployeeKPI', 'Group discounts per 100 checks', "DIVIDE ( SUM ( EmployeeKPI[discount_uses] ) * 100, SUM ( EmployeeKPI[Employee checks] ) )", '#,0.0', 'Employees'),
    ('EmployeeKPI', 'Average weeks active', "AVERAGE ( EmployeeKPI[Active weeks] )", '#,0.0', 'Employees'),
    ('EmployeeKPI', 'Group card tip rate', "DIVIDE ( SUM ( EmployeeKPI[card_tips] ), SUM ( EmployeeKPI[card_billed] ) )", P2, 'Employees'),
    ('EmployeeKPI', 'Employee check count', "SUM ( EmployeeKPI[Employee checks] )", N0, 'Employees'),
    ('EmployeeKPI', 'Employee rate', "MAX ( EmployeeKPI[Employee discount rate] )", P2, 'Employees'),

    ('ReviewList', 'Latest review week', "CALCULATE ( MAX ( ReviewList[Week starting] ), REMOVEFILTERS () )", 'mmm d, yyyy', 'Review list'),
    ('ReviewList', 'Week reviewed', f'''
        {WEEKS}
        VAR n = COUNTROWS ( wk )
        RETURN IF ( n = 1, "Week of " & FORMAT ( MAXX ( wk, 'Review weeks'[Review week] ), "ddd mmm d, yyyy" ), FORMAT ( n, "0" ) & " weeks selected" )''', None, 'Review list'),
    ('ReviewList', 'High priority', on_list(', ReviewList[priority_order] = 1'), N0, 'Review list'),
    ('ReviewList', 'Medium priority', on_list(', ReviewList[priority_order] = 2'), N0, 'Review list'),
    ('ReviewList', 'Watch priority', on_list(', ReviewList[priority_order] = 3'), N0, 'Review list'),
    ('ReviewList', 'Employees on the list', on_list(', ReviewList[priority_order] < 9', zero=False), N0, 'Review list'),
    ('ReviewList', 'Employees scored', on_list(''), N0, 'Review list'),
    ('ReviewList', 'In shown weeks', f'''
        {WEEKS}
        RETURN IF ( MAX ( ReviewList[Week starting] ) IN wk, 1, 0 )''', '0', 'Review list'),
    ('ReviewList', 'Employees on the list (all weeks)', "CALCULATE ( COUNTROWS ( ReviewList ), ReviewList[priority_order] < 9 )", N0, 'Review list'),

    ('ReviewList', 'Employee picked', f"IF ( {PICK}, 1, 0 )", '0', 'Employee detail'),
    ('ReviewList', 'Selected employee', f'''
        IF ( {PICK},
            SELECTEDVALUE ( Employee[Employee] ) & "  ·  " & CONCATENATEX ( VALUES ( ReviewList[Restaurant] ), ReviewList[Restaurant], ", " ),
            "Pick an employee in the filter above" )''', None, 'Employee detail'),
    ('ReviewList', 'Weeks on the list', f"IF ( {PICK}, COALESCE ( CALCULATE ( COUNTROWS ( ReviewList ), ReviewList[priority_order] < 9 ), 0 ) )", N0, 'Employee detail'),
    ('ReviewList', 'Weeks scored', f"IF ( {PICK}, COUNTROWS ( ReviewList ) )", N0, 'Employee detail'),
    ('ReviewList', 'Highest priority', f'''
        IF ( {PICK},
            SWITCH ( CALCULATE ( MIN ( ReviewList[priority_order] ) ), 1, "1 · High", 2, "2 · Medium", 3, "3 · Watch", "Not on the list" ) )''', None, 'Employee detail'),
    ('ReviewList', 'Employee discount share', f"IF ( {PICK}, DIVIDE ( SUM ( ReviewList[Discounted checks] ), SUM ( ReviewList[Checks in week] ) ) )", P1, 'Employee detail'),
    ('ReviewList', 'Store usual discount share', f"IF ( {PICK}, AVERAGE ( ReviewList[Store usual share] ) )", P1, 'Employee detail'),
    ('ReviewList', 'Employee model percentile', f"IF ( {PICK}, MAX ( ReviewList[Model percentile] ) )", P1, 'Employee detail'),
    ('ReviewList', 'Priority colour', f'''
        IF ( {PICK},
            SWITCH ( CALCULATE ( MIN ( ReviewList[priority_order] ) ), 1, "{RED}", 2, "{AMBER}", 3, "{SAND}", "{GREY}" ) )''', None, 'Formatting'),
    ('ReviewList', 'Priority text colour', f'''
        SWITCH ( MIN ( ReviewList[priority_order] ), 1, "{RED}", 2, "{AMBER}", BLANK () )''', None, 'Formatting'),
    ('EmployeeKPI', 'Full-period discount rate', f"IF ( {PICK}, MAX ( EmployeeKPI[Employee discount rate] ) )", P2, 'Employee detail'),
    ('EmployeeKPI', 'Full-period store median', f"IF ( {PICK}, MAX ( EmployeeKPI[Store median rate] ) )", P2, 'Employee detail'),
    ('EmployeeKPI', 'Full-period discounts per 100 checks', f"IF ( {PICK}, MAX ( EmployeeKPI[Discounts per 100 checks] ) )", '#,0.0', 'Employee detail'),
    ('EmployeeKPI', 'Full-period money above median', f"IF ( {PICK}, SUM ( EmployeeKPI[Money above median] ) )", USD0, 'Employee detail'),
    ('EmployeeKPI', 'Full-period status', f'''
        IF ( {PICK}, COALESCE ( SELECTEDVALUE ( EmployeeKPI[Employee status] ), "Not eligible" ) )''', None, 'Employee detail'),

    # ---- General dashboard: restaurant health (one store against the chain, and every store scored on five watch points)
    ('DiscountUses', 'Walkouts', "COALESCE ( CALCULATE ( [Code uses], Discount[Code] = \"WALKOUT\" ), 0 )", N0, 'Restaurant health'),
    ('Sales', 'Walkouts per 1,000 checks', "DIVIDE ( [Walkouts] * 1000, [Checks] )", D1, 'Restaurant health'),
    ('Sales', 'Voids per 1,000 checks', "DIVIDE ( [Voids] * 1000, [Checks] )", D1, 'Restaurant health'),
    ('Sales', 'Sales last 4 weeks', f'''
        {LAST}
        RETURN CALCULATE ( [Gross sales], 'Calendar'[Date] > last - 28 && 'Calendar'[Date] <= last )''', USD0, 'Restaurant health'),
    ('Sales', 'Sales previous 4 weeks', f'''
        {LAST}
        RETURN CALCULATE ( [Gross sales], 'Calendar'[Date] > last - 56 && 'Calendar'[Date] <= last - 28 )''', USD0, 'Restaurant health'),
    ('Sales', 'Sales change', "DIVIDE ( [Sales last 4 weeks] - [Sales previous 4 weeks], [Sales previous 4 weeks] )", '+0.0%;-0.0%;0.0%', 'Restaurant health'),
    ('Sales', 'Chain sales change', "CALCULATE ( [Sales change], REMOVEFILTERS ( Store ) )", '+0.0%;-0.0%;0.0%', 'Restaurant health'),
    ('Sales', 'Chain average check', "CALCULATE ( [Average check], REMOVEFILTERS ( Store ) )", USD2, 'Restaurant health'),
    ('Sales', 'Chain discount rate', "CALCULATE ( [Discount rate], REMOVEFILTERS ( Store ) )", P2, 'Restaurant health'),
    ('Sales', 'Chain gratuity rate', "CALCULATE ( [Gratuity rate], REMOVEFILTERS ( Store ) )", P2, 'Restaurant health'),
    ('Sales', 'Chain walkouts per 1,000 checks', "CALCULATE ( [Walkouts per 1,000 checks], REMOVEFILTERS ( Store ) )", D1, 'Restaurant health'),
    ('Sales', 'Chain voids per 1,000 checks', "CALCULATE ( [Voids per 1,000 checks], REMOVEFILTERS ( Store ) )", D1, 'Restaurant health'),
    ('Sales', 'Chain sales per store', "DIVIDE ( CALCULATE ( [Gross sales], REMOVEFILTERS ( Store ) ), CALCULATE ( DISTINCTCOUNT ( Sales[location_id] ), REMOVEFILTERS ( Store ) ) )", USD0, 'Restaurant health'),
    ('Sales', 'Sales vs chain store', "DIVIDE ( [Gross sales] - [Chain sales per store] * DISTINCTCOUNT ( Sales[location_id] ), [Chain sales per store] * DISTINCTCOUNT ( Sales[location_id] ) )", '+0.0%;-0.0%;0.0%', 'Restaurant health'),
    ('Sales', 'Average check vs chain', vs_chain('Average check', 'Chain average check', '$#,0.00'), None, 'Restaurant health'),
    ('Sales', 'Discount rate vs chain', vs_chain('Discount rate', 'Chain discount rate', '0.00%'), None, 'Restaurant health'),
    ('Sales', 'Gratuity rate vs chain', vs_chain('Gratuity rate', 'Chain gratuity rate', '0.00%'), None, 'Restaurant health'),
    ('Sales', 'Walkouts vs chain', vs_chain('Walkouts per 1,000 checks', 'Chain walkouts per 1,000 checks', '#,0.0'), None, 'Restaurant health'),
    ('Sales', 'Voids vs chain', vs_chain('Voids per 1,000 checks', 'Chain voids per 1,000 checks', '#,0.0'), None, 'Restaurant health'),
    ('Sales', 'Sales change vs chain', vs_chain('Sales change', 'Chain sales change', '+0.0%;-0.0%;0.0%'), None, 'Restaurant health'),
    ('Sales', 'Sales drop flag', flag('Sales change', high_is_bad=False), '0', 'Restaurant health'),
    ('Sales', 'Discount flag', flag('Discount rate'), '0', 'Restaurant health'),
    ('Sales', 'Walkout flag', flag('Walkouts per 1,000 checks'), '0', 'Restaurant health'),
    ('Sales', 'Void flag', flag('Voids per 1,000 checks'), '0', 'Restaurant health'),
    ('Sales', 'Gratuity flag', flag('Gratuity rate', high_is_bad=False), '0', 'Restaurant health'),
    ('Sales', 'Watch points', "IF ( HASONEVALUE ( Store[Store] ), [Sales drop flag] + [Discount flag] + [Walkout flag] + [Void flag] + [Gratuity flag] )", '0', 'Restaurant health'),
    ('Sales', 'Store health', '''
        VAR w = [Watch points]
        RETURN IF ( ISBLANK ( w ), BLANK (), SWITCH ( TRUE (), w >= 3, "Act now", w = 2, "Watch", "Healthy" ) )''', None, 'Restaurant health'),
    ('Sales', 'Health colour', f'''
        VAR w = [Watch points]
        RETURN IF ( ISBLANK ( w ), BLANK (), SWITCH ( TRUE (), w >= 3, "{RED}", w = 2, "{AMBER}", "{GREEN}" ) )''', None, 'Formatting'),
    ('Sales', 'Flag colour sales', flag_colour('Sales drop flag'), None, 'Formatting'),
    ('Sales', 'Flag colour discount', flag_colour('Discount flag'), None, 'Formatting'),
    ('Sales', 'Flag colour walkout', flag_colour('Walkout flag'), None, 'Formatting'),
    ('Sales', 'Flag colour void', flag_colour('Void flag'), None, 'Formatting'),
    ('Sales', 'Flag colour gratuity', flag_colour('Gratuity flag'), None, 'Formatting'),
    ('Sales', 'Stores to act on', "COALESCE ( SUMX ( VALUES ( Store[location_id] ), IF ( [Watch points] >= 3, 1 ) ), 0 )", N0, 'Restaurant health'),
    ('Sales', 'Stores to watch', "COALESCE ( SUMX ( VALUES ( Store[location_id] ), IF ( [Watch points] = 2, 1 ) ), 0 )", N0, 'Restaurant health'),
    ('Sales', 'Healthy stores', "COALESCE ( SUMX ( VALUES ( Store[location_id] ), IF ( [Watch points] <= 1, 1 ) ), 0 )", N0, 'Restaurant health'),
    ('Sales', 'Selected restaurant', '''
        IF ( HASONEVALUE ( Store[Store] ), SELECTEDVALUE ( Store[Store] ) & "  ·  " & [Store health] & " (" & FORMAT ( [Watch points], "0" ) & " of 5 watch points)",
            FORMAT ( COUNTROWS ( VALUES ( Store[Store] ) ), "0" ) & " restaurants selected: pick one restaurant in the Store filter" )''', None, 'Restaurant health'),

    # ---- Risk dashboard: weekly violation probability (Bayesian update of the Normal / Violation Markov chain)
    ('ReviewList', 'Average violation probability', on_list_avg('AVERAGE ( ReviewList[Violation probability] )'), P1, 'Risk model'),
    ('ReviewList', 'Highest violation probability', on_list_avg('MAX ( ReviewList[Violation probability] )'), P1, 'Risk model'),
    ('ReviewList', 'Employees at 50% or more', on_list(', ReviewList[Violation probability] >= 0.5'), N0, 'Risk model'),
    ('ReviewList', 'Employees on review list', "COALESCE ( [Employees on the list], 0 )", N0, 'Review list'),
    ('ReviewList', 'Mean violation probability', "AVERAGE ( ReviewList[Violation probability] )", P1, 'Risk model'),
    ('ReviewList', 'High priority (all weeks)', "COALESCE ( CALCULATE ( COUNTROWS ( ReviewList ), ReviewList[priority_order] = 1 ), 0 )", N0, 'Risk model'),
    ('ReviewList', 'Stores with high priority', "COALESCE ( SUMX ( VALUES ( Store[location_id] ), IF ( [High priority] > 0, 1 ) ), 0 )", N0, 'Risk model'),
    ('ReviewList', 'Risk heat colour', f'''
        VAR v = [Mean violation probability]
        RETURN IF ( ISBLANK ( v ), BLANK (), SWITCH ( TRUE (), v < 0.03, "{HEAT[0]}", v < 0.06, "{HEAT[1]}", v < 0.12, "{HEAT[2]}", v < 0.25, "{HEAT[3]}", "{HEAT[4]}" ) )''', None, 'Formatting'),
    ('ReviewList', 'Risk heat text', '''
        VAR v = [Mean violation probability]
        RETURN IF ( ISBLANK ( v ), BLANK (), IF ( v >= 0.12, "#FFFFFF", "#2E2724" ) )''', None, 'Formatting'),
    ('ReviewList', 'Week violation probability', "IF ( NOT ISEMPTY ( ReviewList ), MAX ( ReviewList[Violation probability] ) )", P1, 'Risk model'),
    ('ReviewList', 'Employee violation probability', f"IF ( {PICK}, AVERAGE ( ReviewList[Violation probability] ) )", P1, 'Employee detail'),
    ('ReviewList', 'Employee lowest scenario', f"IF ( {PICK}, AVERAGE ( ReviewList[Lowest scenario] ) )", P1, 'Employee detail'),
    ('ReviewList', 'Employee highest scenario', f"IF ( {PICK}, AVERAGE ( ReviewList[Highest scenario] ) )", P1, 'Employee detail'),
    ('ReviewList', 'Latest employee probability', f'''
        IF ( {PICK},
            VAR w = CALCULATE ( MAX ( ReviewList[Week starting] ) )
            RETURN CALCULATE ( AVERAGE ( ReviewList[Violation probability] ), ReviewList[Week starting] = w ) )''', P1, 'Employee detail'),
    ('StoreKPI', 'Store discount status', "SELECTEDVALUE ( StoreKPI[Store status] )", None, 'Risk model'),

    ('WalkoutWatch', 'Store walkouts per 1,000', "DIVIDE ( SUM ( WalkoutWatch[ww_walkouts] ) * 1000, SUM ( WalkoutWatch[ww_checks] ) )", D1, 'Walkouts'),
    ('WalkoutWatch', 'Chain walkout p90', "CALCULATE ( MAX ( WalkoutWatch[chain_p90] ), REMOVEFILTERS () )", D1, 'Walkouts'),
    ('WalkoutWatch', 'Walkout weeks above p90', "COALESCE ( CALCULATE ( COUNTROWS ( WalkoutWatch ), WalkoutWatch[Above chain p90] = TRUE () ), 0 )", N0, 'Walkouts'),
    ('WalkoutWatch', 'Stores above walkout p90', "COALESCE ( SUMX ( VALUES ( Store[location_id] ), IF ( [Store walkouts per 1,000] > [Chain walkout p90], 1 ) ), 0 )", N0, 'Walkouts'),
    ('WalkoutWatch', 'Walkout text colour', f"IF ( [Store walkouts per 1,000] > [Chain walkout p90], \"{RED}\", \"{INK}\" )", None, 'Formatting'),
    ('WalkoutWatch', 'Walkout colour', f"IF ( [Store walkouts per 1,000] > [Chain walkout p90], \"{RED}\", \"{GREY}\" )", None, 'Formatting'),

    ('EarlyWarning', 'Rising that became high priority', "DIVIDE ( SUM ( EarlyWarning[rising_then_p1] ), SUM ( EarlyWarning[rising] ) )", P1, 'Risk model'),
    ('EarlyWarning', 'Others that became high priority', "DIVIDE ( SUM ( EarlyWarning[others_then_p1] ), SUM ( EarlyWarning[others] ) )", P1, 'Risk model'),
    ('EarlyWarning', 'Early warning lift', "DIVIDE ( [Rising that became high priority], [Others that became high priority] )", '#,0.0"x"', 'Risk model'),

    ('ModelTransitions', 'Transition probability', "MAX ( ModelTransitions[probability] )", P1, 'Risk model'),
    ('ModelTransitions', 'Transition colour', f'IF ( [Transition probability] >= 0.5, IF ( SELECTEDVALUE ( ModelTransitions[Next week] ) = "Violation", "{RED}", "#8E5536" ), "#F6EFE6" )', None, 'Formatting'),
    ('ModelTransitions', 'Transition text', 'IF ( [Transition probability] >= 0.5, "#FFFFFF", "#2E2724" )', None, 'Formatting'),
    ('ModelTransitions', 'Starting probability', "MAX ( ModelTransitions[initial_probability] )", P1, 'Risk model'),
    ('ModelTransitions', 'Scenarios tested', "MAX ( ModelTransitions[scenarios] )", N0, 'Risk model'),
    ('ModelTransitions', 'Weeks a violation lasts', "DIVIDE ( 1, CALCULATE ( MAX ( ModelTransitions[probability] ), ModelTransitions[This week] = \"Violation\", ModelTransitions[Next week] = \"Normal\" ) )", '#,0.0', 'Risk model'),

    ('Signals', 'Average times usual', f"IF ( {PICK}, AVERAGE ( Signals[Times usual] ) )", '#,0.0"x"', 'Employee detail'),

    ('ApprovalPairs', 'Approval pairs', "COUNTROWS ( ApprovalPairs )", N0, 'Approvals'),
    ('ApprovalPairs', 'Tight pairs', "COALESCE ( CALCULATE ( COUNTROWS ( ApprovalPairs ), ApprovalPairs[Pair type] = \"Tight pair\" ), 0 )", N0, 'Approvals'),
    ('ApprovalPairs', 'Employees in tight pairs', "COALESCE ( CALCULATE ( DISTINCTCOUNT ( ApprovalPairs[employee_id] ), ApprovalPairs[Pair type] = \"Tight pair\" ), 0 )", N0, 'Approvals'),
    ('CaseFiles', 'Case files', "COUNTROWS ( CaseFiles )", N0, 'Approvals'),

    ('Calendar', 'Study period', '''
        FORMAT ( CALCULATE ( MIN ( 'Calendar'[Date] ), REMOVEFILTERS () ), "mmm d, yyyy" ) & " – " & FORMAT ( CALCULATE ( MAX ( 'Calendar'[Date] ), REMOVEFILTERS () ), "mmm d, yyyy" )''', None, 'Report'),
    ('Calendar', 'Cover subtitle', '''
        FORMAT ( CALCULATE ( COUNTROWS ( Store ), REMOVEFILTERS () ), "0" ) & " Sun Holdings restaurants  ·  " & [Study period]''', None, 'Report'),
    ('Calendar', 'Footer', '''
        "Source: Databricks Unity Catalog, applebees_semantic  ·  Data " & [Study period] & "  ·  Refreshed " & FORMAT ( MAX ( 'Refresh info'[Refreshed at] ), "mmm d, yyyy h:mm AM/PM" )''', None, 'Report'),
]

# Calculated tables
CALC = {
    'Hour': ('''
        SELECTCOLUMNS (
            GENERATESERIES ( 0, 23, 1 ),
            "hour_number", [Value],
            "Hour", FORMAT ( [Value], "00" ) & ":00",
            "Hour order", MOD ( [Value] + 14, 24 ),
            "In service", IF ( [Value] >= 10 || [Value] <= 1, "Yes", "No" )
        )''', [('hour_number', 'int64', {'hidden': True}), ('Hour', 'string', {'sortBy': 'Hour order'}), ('Hour order', 'int64', {'hidden': True}),
               ('In service', 'string', {'hidden': True})]),
    'Review weeks': ('''
        DISTINCT ( SELECTCOLUMNS ( ReviewList, "Review week", ReviewList[Week starting] ) )''',
                     [('Review week', 'dateTime', {'format': 'ddd mmm d, yyyy'})]),
}
# Field parameter: time unit of the trend charts (Day / Week / Month)
PARAM = ('Time unit', [('Day', "'Calendar'[Date]"), ('Week', "'Calendar'[Week]"), ('Month', "'Calendar'[Month]")])

RELATIONSHIPS = []
for t in ('Sales', 'Payments', 'DiscountUses', 'Voids', 'ItemCategories', 'StoreKPI', 'ManagerKPI', 'EmployeeKPI', 'ReviewList'):
    RELATIONSHIPS.append((t, 'location_id', 'Store', 'location_id'))
for t in ('Sales', 'Payments', 'MoneyFlow', 'DiscountUses', 'Voids', 'TipDistribution', 'ItemsChecks', 'ItemCategories', 'TopItems'):
    RELATIONSHIPS.append((t, 'business_date', 'Calendar', 'Date'))
for t in ('Sales', 'Payments', 'MoneyFlow', 'DiscountUses', 'Voids', 'ItemsChecks'):
    RELATIONSHIPS.append((t, 'revenue_center_id', 'Channel', 'revenue_center_id'))
for t in ('Sales', 'Payments', 'ItemsChecks'):
    RELATIONSHIPS.append((t, 'hour', 'Hour', 'hour_number'))
RELATIONSHIPS += [('DiscountUses', 'discount_id', 'Discount', 'discount_id'),
                  ('EmployeeKPI', 'employee_id', 'Employee', 'Employee ID'),
                  ('ReviewList', 'employee_id', 'Employee', 'Employee ID'),
                  ('Signals', 'employee_id', 'Employee', 'Employee ID'),
                  ('WalkoutWatch', 'location_id', 'Store', 'location_id'),
                  ('ApprovalPairs', 'location_id', 'Store', 'location_id'),
                  ('ApprovalPairs', 'employee_id', 'Employee', 'Employee ID'),
                  ('CaseFiles', 'location_id', 'Store', 'location_id'),
                  ('CaseFiles', 'employee_id', 'Employee', 'Employee ID')]


def escribir(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text.rstrip('\n') + '\n')


def all_columns():
    cols = {}
    for t, spec in TABLES.items():
        cols[t] = [c[1] for c in spec['cols']] + [c[0] for c in spec.get('extra_cols', [])] + (['Employee'] if t == 'Employee' else [])
    for t, (_, cs) in CALC.items():
        cols[t] = [c[0] for c in cs]
    cols['Refresh info'] = ['Refreshed at']
    cols[PARAM[0]] = [PARAM[0], PARAM[0] + ' fields', PARAM[0] + ' order']
    return cols


def check_names():
    cols = all_columns()
    names = [m[1] for m in MEASURES]
    dup = {n for n in names if names.count(n) > 1}
    assert not dup, f'duplicated measures: {dup}'
    every_col = {c for cs in cols.values() for c in cs}
    clash = set(names) & every_col
    assert not clash, f'measure names equal to column names: {clash}'
    for t, cs in cols.items():
        same = {m[1].lower() for m in MEASURES if m[0] == t} & {c.lower() for c in cs}
        assert not same, f'measure and column of {t} differ only by case: {same}'
    low = [n.lower() for n in names]
    assert len(set(low)) == len(low), 'measure names differ only by case'
    for t, cs in cols.items():
        assert len({c.lower() for c in cs}) == len(cs), f'columns of {t} differ only by case'
    for t, c, tt, tc in RELATIONSHIPS:
        assert c in cols[t] and tc in cols[tt], (t, c, tt, tc)
    for t, _, expr, _, _ in MEASURES:
        assert t in cols, t
        for tab, col in re.findall(r"'?([A-Za-z][A-Za-z ]*?)'?\[([^\]]+)\]", expr):
            tab = tab.strip()
            if tab in cols:
                assert col in cols[tab], f'{tab}[{col}] in measure of {t}'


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
    tablas = list(TABLES) + list(CALC) + [PARAM[0], 'Refresh info']
    params = ['Host', 'HTTP path', 'Catalog', 'Data source', 'Local folder']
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
    escribir(os.path.join(d, 'expressions.tmdl'), '\n'.join(
        parametro('Host', HOST, 'Databricks workspace host name.')
        + parametro('HTTP path', HTTP_PATH, 'HTTP path of the Databricks SQL warehouse.')
        + parametro('Catalog', CATALOG, 'Unity Catalog catalog with the schemas silver, gold, semantic, reference and stark_model_a00841967 (the final layer is read from workspace.stark_final).')
        + parametro('Data source', 'Local folder' if local else 'Databricks', 'Databricks (delivery) or Local folder (Parquet files from tools_applebees/export_local.py, for testing).',
                    ['Databricks', 'Local folder'])
        + parametro('Local folder', LOCAL_DIR, 'Folder with the Parquet files (only when Data source = Local folder).')))

    for t, spec in TABLES.items():
        partes = [f'table {q(t)}', f'\tlineageTag: {tag(t)}', '']
        for src, name, tipo, opt in spec['cols']:
            partes.append(col_tmdl(name, TMDL_TYPE[tipo], opt, name))
        for name, tipo, opt in spec.get('extra_cols', []):
            partes.append(col_tmdl(name, TMDL_TYPE[tipo], opt, name))
        if t == 'Employee':
            partes.append(col_tmdl('Employee', 'string', {}, 'Employee'))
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
        partes += [f'\tpartition {q(t)} = calculated', '\t\tmode: import', '\t\tsource =', ind(expr, 4), '']
        escribir(os.path.join(d, 'tables', f'{t}.tmdl'), '\n'.join(partes))

    # Refresh time (one row, computed at every refresh)
    escribir(os.path.join(d, 'tables', 'Refresh info.tmdl'), '\n'.join([
        "table 'Refresh info'", f'\tlineageTag: {tag("Refresh info")}', '\tisHidden', '',
        "\tcolumn 'Refreshed at'", '\t\tdataType: dateTime', '\t\tformatString: General Date', f'\t\tlineageTag: {tag("Refreshed at")}',
        '\t\tsummarizeBy: none', "\t\tsourceColumn: Refreshed at", '',
        "\tpartition 'Refresh info' = m", '\t\tmode: import', '\t\tsource =',
        '\t\t\t\tlet', '\t\t\t\t    Source = #table(type table [#"Refreshed at" = datetime], {{DateTime.LocalNow()}})', '\t\t\t\tin', '\t\t\t\t    Source', '',
        '\tannotation PBI_ResultType = Table', '']))

    t, opciones = PARAM
    filas = ',\n'.join(f'("{n}", NAMEOF ( {c} ), {i})' for i, (n, c) in enumerate(opciones))
    escribir(os.path.join(d, 'tables', f'{t}.tmdl'), '\n'.join([
        f'table {q(t)}', f'\tlineageTag: {tag(t)}', '',
        f'\tcolumn {q(t)}', '\t\tdataType: string', f'\t\tlineageTag: {tag(t + "c1")}', '\t\tsummarizeBy: none',
        '\t\tsourceColumn: [Value1]', f'\t\tsortByColumn: {q(t + " order")}', '', '\t\trelatedColumnDetails',
        f'\t\t\tgroupByColumn: {q(t + " fields")}', '',
        f'\tcolumn {q(t + " fields")}', '\t\tdataType: string', '\t\tisHidden', f'\t\tlineageTag: {tag(t + "c2")}',
        '\t\tsummarizeBy: none', '\t\tsourceColumn: [Value2]', f'\t\tsortByColumn: {q(t + " order")}', '',
        '\t\textendedProperty ParameterMetadata =', '\t\t\t\t{', '\t\t\t\t  "version": 3,', '\t\t\t\t  "kind": 2', '\t\t\t\t}', '',
        f'\tcolumn {q(t + " order")}', '\t\tdataType: int64', '\t\tisHidden', '\t\tformatString: 0', f'\t\tlineageTag: {tag(t + "c3")}',
        '\t\tsummarizeBy: none', '\t\tsourceColumn: [Value3]', '',
        f'\tpartition {q(t)} = calculated', '\t\tmode: import', '\t\tsource =', '\t\t\t\t{', textwrap.indent(filas, '\t\t\t\t\t'), '\t\t\t\t}', '']))

    rel = []
    for ft, fc, tt, tc in RELATIONSHIPS:
        rel += [f'relationship {tag("rel" + ft + fc)}', f'\tfromColumn: {q(ft)}.{q(fc)}', f'\ttoColumn: {q(tt)}.{q(tc)}', '']
    escribir(os.path.join(d, 'relationships.tmdl'), '\n'.join(rel))


if __name__ == '__main__':
    import desktop_guard
    desktop_guard.check()
    generar(local='--local' in sys.argv)
    print('model generated:', len(TABLES) + len(CALC) + 2, 'tables,', len(MEASURES), 'measures,', len(RELATIONSHIPS), 'relationships')
