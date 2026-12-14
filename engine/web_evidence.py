from html.parser import HTMLParser
from urllib.parse import urlsplit, urljoin, unquote
import re, unicodedata

def normalize(s):
    return ' '.join(re.findall(r'[a-z0-9]+',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()))

class Evidence(HTMLParser):
    def __init__(self):
        super().__init__(); self.links=[]; self.text=[]; self.skip=0
    def handle_starttag(self,tag,attrs):
        if tag in ('script','style'):self.skip+=1
        if tag=='a' and len(self.links)<500:
            self.links.append(dict(attrs).get('href') or '')
    def handle_endtag(self,tag):
        if tag in ('script','style'):self.skip=max(0,self.skip-1)
    def handle_data(self,data):
        if not self.skip and len(self.text)<2000:self.text.append(data)

def extract(html,url,company=None):
    p=Evidence();p.feed(html); contacts=[];seen=set()
    name=normalize(company or '')
    matched=bool(len(name)>=8 and name in normalize(' '.join(p.text)))
    for href in p.links:
        try:
            u=urlsplit(urljoin(url,href));host=(u.hostname or '').lower()
            if u.scheme=='mailto':
                value=unquote(u.path);channel='email'
                if not re.fullmatch(r'[A-Za-z0-9._+%-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}',value):continue
            elif u.scheme=='tel':
                value=unquote(u.path);channel='phone'
                if not re.fullmatch(r'[+0-9 ()-]{7,25}',value):continue
            elif u.scheme=='https' and host in ('wa.me','api.whatsapp.com','www.instagram.com','instagram.com'):
                channel='instagram' if 'instagram' in host else 'whatsapp';value=u.geturl()[:300]
            else:continue
            if (channel,value) not in seen:
                seen.add((channel,value));contacts.append({'channel':channel,'value':value,'source_url':url,'verified':False})
        except ValueError:continue
        if len(contacts)>=20:break
    return {'name_match':matched,'contacts':contacts,'source_url':url}
