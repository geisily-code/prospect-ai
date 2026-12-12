import argparse, json, urllib.request, urllib.parse, ipaddress, socket, re, time, urllib.error
from html.parser import HTMLParser
from discovery import candidates

TAGS={'clinicas':'amenity~"clinic|doctors|dentist"','eventos':'amenity~"events_venue|conference_centre"','estetica':'shop~"beauty|hairdresser"','imobiliarias':'office="estate_agent"','servicos':'office~"company|consulting"','academias':'leisure="fitness_centre"','restaurantes':'amenity="restaurant"'}
def fetch(url, data=None):
    req=urllib.request.Request(url,data=data,headers={'User-Agent':'ProspectAI/0.1 research prototype'})
    with urllib.request.urlopen(req,timeout=45) as r:
        return r.read(1000000)
def discover(bbox,segment):
    tags=TAGS[segment]
    q='[out:json][timeout:25];nwr['+tags+']["name"]('+','.join(map(str,bbox))+');out tags 60;'
    raw=None
    for attempt in range(2):
        try:
            raw=json.loads(fetch('https://overpass-api.de/api/interpreter',urllib.parse.urlencode({'data':q}).encode()))
            if 'remark' in raw: raise ValueError('Overpass returned incomplete data')
            break
        except (OSError, ValueError) as exc:
            if isinstance(exc, urllib.error.HTTPError) and exc.code not in (429,502,503,504): raise
            if attempt==1: raise RuntimeError('Overpass unavailable after two attempts') from exc
            time.sleep(15)
    if raw is None: raise RuntimeError('No source response')
    seen=set()
    for e in raw.get('elements',[]):
        t=e.get('tags',{}); name=t.get('name','').strip()
        if not name or name.casefold() in seen: continue
        seen.add(name.casefold())
        source='https://www.openstreetmap.org/'+e['type']+'/'+str(e['id'])
        yield {'company':name,'segment':segment,'website':None,'source_url':source,'website_candidates':candidates(name,[e],source),'contact_candidates':[{ 'channel':channel,'value':t[k][:300],'source_url':source,'verified':False} for channel,keys in [('email',('contact:email','email')),('phone',('contact:phone','phone')),('instagram',('contact:instagram','instagram')),('whatsapp',('contact:whatsapp',))] for k in keys if isinstance(t.get(k),str) and t[k].strip()]}
class Page(HTMLParser):
    def __init__(self):
        super().__init__(); self.title=False; self.viewport=False; self.description=False; self.h1=False
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='title': self.title=True
        if tag=='h1': self.h1=True
        if tag=='meta' and a.get('name','').lower()=='viewport': self.viewport=True
        if tag=='meta' and a.get('name','').lower()=='description' and a.get('content'): self.description=True
def audit_html(html):
    p=Page();p.feed(html)
    checks={k:getattr(p,k) for k in ('title','viewport','description','h1')}
    return {'checks':checks,'score':min(85,20+15*sum(not v for v in checks.values()))}
def main():
    p=argparse.ArgumentParser();p.add_argument('--bbox',nargs=4,type=float,required=True);p.add_argument('--segment',choices=TAGS,required=True);p.add_argument('--limit',type=int,default=30);a=p.parse_args()
    s,w,n,e=a.bbox
    if not (-90<=s<n<=90 and -180<=w<e<=180 and n-s<=0.5 and e-w<=0.5):p.error('Use uma area local de ate 0.5 grau por lado')
    leads=list(discover(a.bbox,a.segment))[:max(0,min(30,a.limit))]
    print(json.dumps({'source':'OpenStreetMap contributors','license':'ODbL','leads':leads},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
