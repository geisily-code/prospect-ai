import json
import re
import urllib.request
import urllib.parse

def valid_cnpj(value):
    n=re.sub(r"[. /-]","",value)
    if not re.fullmatch(r"[0-9]{14}",n) or len(set(n))==1:
        return False
    for size,weights in [(12,[5,4,3,2,9,8,7,6,5,4,3,2]),(13,[6,5,4,3,2,9,8,7,6,5,4,3,2])]:
        rem=sum(int(a)*b for a,b in zip(n[:size],weights))%11
        if int(n[size])!=(0 if rem<2 else 11-rem):
            return False
    return True

def get_json(url):
    req=urllib.request.Request(url,headers={"Accept":"application/json","User-Agent":"ProspectAI/1.0"})
    with urllib.request.urlopen(req,timeout=25) as response:
        data=response.read(1024*1024+1)
        if len(data)>1024*1024:
            raise ValueError("Response too large")
        return json.loads(data)

def company(cnpj):
    if not valid_cnpj(cnpj):
        raise ValueError("Invalid CNPJ")
    n=re.sub(r"[^0-9]","",cnpj)
    url="https://brasilapi.com.br/api/cnpj/v1/"+n
    data=get_json(url)
    if data.get("cnpj")!=n:
        raise ValueError("CNPJ mismatch")
    return {"source":url,"cnpj":n,"legal_name":data.get("razao_social"),"trade_name":data.get("nome_fantasia"),"city":data.get("municipio"),"state":data.get("uf"),"activity":data.get("cnae_fiscal_descricao"),"registration_status":data.get("descricao_situacao_cadastral"),"match_verified":False}

def pagespeed(website,key=None):
    u=urllib.parse.urlsplit(website)
    if u.scheme!="https" or not u.hostname or u.username or u.password:
        raise ValueError("HTTPS public website required")
    if not key:
        raise ValueError("PageSpeed key not configured")
    query=urllib.parse.urlencode({"url":website,"strategy":"mobile","category":"performance","key":key})
    data=get_json("https://www.googleapis.com/pagespeedonline/v5/runPagespeed?"+query)
    result=data.get("lighthouseResult",{})
    score=result.get("categories",{}).get("performance",{}).get("score")
    if not isinstance(score,(int,float)) or not 0<=score<=1:
        raise ValueError("No valid performance score")
    return {"source":"Google PageSpeed Insights","requested_url":website,"final_url":result.get("finalDisplayedUrl"),"mobile_performance":round(score*100),"fetch_time":result.get("fetchTime")}
