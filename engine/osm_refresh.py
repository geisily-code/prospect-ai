import re,json,urllib.parse
from prospect import fetch
from discovery import candidates

def refresh(source, company):
    m=re.fullmatch(r'https://www\.openstreetmap\.org/(node|way|relation)/(\d+)',source or '')
    if not m:return {}
    kind,ident=m.groups()
    q=f'[out:json][timeout:15];{kind}({ident});out tags;'
    raw=json.loads(fetch('https://overpass-api.de/api/interpreter',urllib.parse.urlencode({'data':q}).encode()))
    if raw.get('remark'):raise ValueError('Incomplete source')
    rows=[e for e in raw.get('elements',[]) if e.get('type')==kind and str(e.get('id'))==ident]
    if not rows:return {}
    tags=rows[0].get('tags',{})
    if tags.get('name','').strip().casefold()!=company.strip().casefold():return {'identity_mismatch':True}
    contacts=[]
    for channel,keys in [('email',('contact:email','email')),('phone',('contact:phone','phone')),('instagram',('contact:instagram','instagram')),('whatsapp',('contact:whatsapp',))]:
        for key in keys:
            value=tags.get(key)
            if isinstance(value,str) and value.strip():contacts.append({'channel':channel,'value':value[:300],'source_url':source,'verified':False})
    return {'website_candidates':candidates(company,rows,source),'contact_candidates':contacts,'address':{k:tags[k] for k in ('addr:street','addr:housenumber','addr:city','addr:postcode') if k in tags},'source_url':source}
