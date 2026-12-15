"""Conservative discovery inspired by Radial Lead Scraper (MIT).
Only public business search results; no guessed emails or personal profiles.
"""
from urllib.parse import urlsplit
from web_evidence import normalize

BLOCKED=('facebook.com','instagram.com','linkedin.com','google.com','google.com.br','youtube.com','tripadvisor.com','reclameaqui.com.br','econodata.com.br','cnpj.biz','solutudo.com.br','guiamais.com.br','doctoralia.com.br','wa.me','whatsapp.com')
def host_is(host,domain):
    return host==domain or host.endswith('.'+domain)

def classify(rows,company,city):
    name=normalize(company); city=normalize(city)
    sites=[];social=[];seen=set()
    for row in rows:
        try:
            u=urlsplit(row.get('href') or row.get('url') or '')
            host=(u.hostname or '').lower()
            if u.scheme!='https' or not host or u.username or u.password or u.port not in (None,443):continue
            blob=normalize(str(row.get('title',''))+' '+str(row.get('body','')))
            if len(name)<5 or name not in blob or not city or city not in blob:continue
            url='https://'+host+u.path
            if url in seen:continue
            seen.add(url)
            if host_is(host,'linkedin.com') and u.path.startswith('/company/'):
                social.append({'channel':'linkedin','value':url,'source_url':url,'verified':False})
            elif not any(host_is(host,d) for d in BLOCKED):
                sites.append({'url':url,'source_url':url,'verified':False,'source':'radial_style_search'})
        except ValueError:continue
    return {'website_candidates':sites[:3],'contact_candidates':social[:3]}

def search(company,city):
    from ddgs import DDGS
    with DDGS(timeout=8) as client:
        rows=list(client.text(f'"{company}" "{city}" site oficial',max_results=5,backend='duckduckgo'))
        rows+=list(client.text(f'site:linkedin.com/company/ "{company}" "{city}"',max_results=3,backend='duckduckgo'))
    return classify(rows,company,city)

def corroborate(evidence,city,osm_contacts):
    if not evidence.get('name_match') or not evidence.get('city_match'):return False
    def phones(rows):
        return {''.join(c for c in x.get('value','') if c.isdigit())[-10:] for x in rows if x.get('channel')=='phone' and len(''.join(c for c in x.get('value','') if c.isdigit()))>=10}
    return bool(phones(evidence.get('contacts',[])) & phones(osm_contacts))
