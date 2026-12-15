"""Independent client of the public dataset documented by CNPJ MCP.
No upstream AGPL code copied; only business fields, no shareholder data.
"""
from web_evidence import normalize
DATA='https://huggingface.co/datasets/leorochasf/cnpj-receita/resolve/main/empresas_por_nome.parquet'
def lookup(company,city,uf='PR'):
    import duckdb
    name=normalize(company).upper()
    if len(name)<5:return []
    with duckdb.connect() as db:
        db.execute('INSTALL httpfs; LOAD httpfs')
        rows=db.execute("SELECT cnpj,razao_social,nome_fantasia,municipio,uf,situacao FROM read_parquet(?) WHERE razao_social >= ? AND razao_social < ? AND uf=? LIMIT 20",[DATA,name,name+'~',uf]).fetchall()
    return [{'cnpj':str(r[0]),'legal_name':r[1],'trade_name':r[2],'city':r[3],'state':r[4],'status':r[5],'source_url':DATA,'verified':False} for r in rows if normalize(r[3] or '')==normalize(city)][:5]
