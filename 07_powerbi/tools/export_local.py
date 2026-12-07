"""Exports every model table to Parquet for the 'Local folder' test mode. Read-only SELECTs through the private helper
final_presentation/analysis/dbx.py (Databricks profile + warehouse; not part of this repository). People and restaurants are
already anonymized by the SQL in queries.py. Output: 07_powerbi/_local_data/<Table>.parquet (gitignored).
Usage: python tools/export_local.py [Table ...]"""
import os, sys, time
import pyarrow as pa, pyarrow.parquet as pq

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(AQUI, '..', '..', '..', 'final_presentation', 'analysis'))
import dbx  # noqa: E402  (profile and warehouse settings)
from queries import TABLES  # noqa: E402


def sql(query):
    """Read-only query on the warehouse; reads EVERY result chunk (by manifest.total_chunk_count)."""
    import io, time as _t, urllib.request
    import pandas as pd
    from databricks.sdk import WorkspaceClient
    from databricks.sdk.service.sql import Disposition, Format, StatementState
    w = WorkspaceClient(profile=dbx.PROFILE)
    r = w.statement_execution.execute_statement(warehouse_id=dbx.WAREHOUSE_ID, statement=query, wait_timeout="50s",
                                                disposition=Disposition.EXTERNAL_LINKS, format=Format.ARROW_STREAM)
    while r.status.state in (StatementState.PENDING, StatementState.RUNNING):
        _t.sleep(2)
        r = w.statement_execution.get_statement(r.statement_id)
    if r.status.state != StatementState.SUCCEEDED:
        raise RuntimeError(r.status.error.message if r.status.error else r.status.state)
    tables = []
    for i in range(r.manifest.total_chunk_count or 0):
        chunk = w.statement_execution.get_statement_result_chunk_n(r.statement_id, i)
        for link in chunk.external_links or []:
            with urllib.request.urlopen(link.external_link) as f:
                tables.append(pa.ipc.open_stream(io.BytesIO(f.read())).read_all())
    if not tables:
        return pd.DataFrame(columns=[c.name for c in r.manifest.schema.columns])
    total = sum(t.num_rows for t in tables)
    assert total == r.manifest.total_row_count, (total, r.manifest.total_row_count)
    return pa.concat_tables(tables).to_pandas()

OUT = os.path.join(AQUI, '..', '_local_data')
PA_TYPE = {'date': pa.date32(), 'int': pa.int64(), 'double': pa.float64(), 'text': pa.string(), 'bool': pa.bool_()}


def exportar(nombre, spec):
    t0 = time.time()
    df = sql(spec['sql'].replace('{cat}', 'applebees_semantic').replace('{final}', 'gold').replace('{ai}', 'workspace.stark_final.ai_expedients'))
    for col, (prefijo, id_col) in spec.get('anonymize', {}).items():
        df[col] = prefijo + df[id_col].astype('int64').astype(str)
    campos, arrays = [], []
    for src, _, tipo, _ in spec['cols']:
        s = df[src]
        if tipo == 'date':
            import pandas as pd
            s = pd.to_datetime(s).dt.date
        elif tipo == 'int':
            s = s.astype('float64').round().astype('Int64')
        elif tipo == 'double':
            s = s.astype('float64')
        elif tipo == 'text':
            s = s.astype(object).where(s.notna(), None)
        campos.append(pa.field(src, PA_TYPE[tipo]))
        arrays.append(pa.array(s.tolist() if tipo in ('date', 'text') else s, type=PA_TYPE[tipo], from_pandas=True))
    tabla = pa.Table.from_arrays(arrays, schema=pa.schema(campos))
    os.makedirs(OUT, exist_ok=True)
    pq.write_table(tabla, os.path.join(OUT, f'{nombre}.parquet'), compression='snappy')
    print(f'{nombre}: {tabla.num_rows:,} rows, {time.time() - t0:.0f} s', flush=True)


if __name__ == '__main__':
    nombres = sys.argv[1:] or list(TABLES)
    for n in nombres:
        exportar(n, TABLES[n])
