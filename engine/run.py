"""Local runner. No outbound commercial messages. Credentials via environment."""
import os, json, argparse, urllib.request, urllib.parse, urllib.error, ipaddress, socket, http.client, ssl
from prospect import discover, audit_html, TAGS
def audit(url, company=None):
    if not url: return {'status':'website_unknown'},None
    try:
        u=urllib.parse.urlsplit(url)
        if u.scheme!='https' or not u.hostname or u.username or u.password or u.port not in (None,443): return {'status':'unsupported_url'},None
        ips={x[4][0] for x in socket.getaddrinfo(u.hostname,443,type=socket.SOCK_STREAM)}
        if not ips or any(not ipaddress.ip_address(i).is_global for i in ips): return {'status':'blocked_address'},None
        ip=sorted(ips)[0]
        class Pinned(http.client.HTTPSConnection):
            def connect(self):
                raw=socket.create_connection((ip,443),timeout=8)
                self.sock=self._context.wrap_socket(raw,server_hostname=self.host)
        c=Pinned(u.hostname,timeout=8,context=ssl.create_default_context())
        try:
            c.request('GET',urllib.parse.quote(u.path or '/',safe="/%:@!$&'()*+,;=-._~")+('?' + urllib.parse.quote(u.query,safe="=&%+;:@/?") if u.query else ''),headers={'User-Agent':'ProspectAI/0.1','Accept':'text/html','Accept-Encoding':'identity'})
            r=c.getresponse()
            if r.status!=200 or 'text/html' not in r.getheader('Content-Type','').lower(): return {'status':'not_audited','http_status':r.status},None
            data=r.read(512001)
            if len(data)>512000:return {'status':'size_limit'},None
            html=data.decode('utf-8',errors='replace'); result=audit_html(html); result['status']='audited'
            from web_evidence import extract
            result['web_evidence']=extract(html,url,company)
            return result,result['score']
        finally:c.close()
    except (ValueError,OSError,http.client.HTTPException) as e:return {'status':'unavailable','error_type':type(e).__name__},None
def api(path,body=None,token=None):
    base='https://dnfefoghcjujyuufywif.supabase.co'
    headers={'apikey':os.environ['SUPABASE_PUBLISHABLE_KEY'],'Content-Type':'application/json'}
    if token:headers['Authorization']='Bearer '+token
    req=urllib.request.Request(base+path,data=json.dumps(body).encode() if body is not None else None,headers=headers)
    with urllib.request.urlopen(req,timeout=20) as r:return json.loads(r.read() or b'null')
def main():
    p=argparse.ArgumentParser();p.add_argument('--bbox',nargs=4,type=float,required=True);p.add_argument('--segment',choices=TAGS,required=True);p.add_argument('--write',action='store_true');a=p.parse_args()
    s,w,n,e=a.bbox
    if not(-90<=s<n<=90 and -180<=w<e<=180 and n-s<=.5 and e-w<=.5):p.error('Invalid local bbox')
    token=None
    if a.write and os.environ.get('PROSPECT_EMAIL','').lower()!='geisily@alunos.utfpr.edu.br':p.error('Use the designated CRM account')
    if a.write:token=api('/auth/v1/token?grant_type=password',{'email':os.environ['PROSPECT_EMAIL'],'password':os.environ['PROSPECT_PASSWORD']})['access_token']
    for lead in list(discover(a.bbox,a.segment))[:30]:
        if token:
            q=urllib.parse.urlencode({'source_url':'eq.'+lead['source_url'],'select':'id'})
            if api('/rest/v1/leads?'+q,token=token):continue
        suggestions=lead.pop('website_candidates',[])
        contacts=lead.pop('contact_candidates',[])
        lead['audit'],lead['score']=audit(lead['website'])
        lead['audit']['website_candidates']=suggestions
        lead['audit']['contact_candidates']=contacts
        if token:
            try:api('/rest/v1/leads',lead,token)
            except urllib.error.HTTPError as e:
                if e.code==409:continue
                if e.code==400:
                    detail=e.read(4096).decode(errors='replace')
                    if 'Limite diario de prospeccao atingido' in detail:break
                raise
        print(json.dumps(lead,ensure_ascii=False))
if __name__=='__main__':main()
