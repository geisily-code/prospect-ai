import os, json, urllib.parse, urllib.error, time
from run import api, audit
from osm_refresh import refresh
from qualification import qualify
from multisource import search, corroborate
from registry_search import lookup

def update_lead(lid, body, token):
    import urllib.request
    url='https://dnfefoghcjujyuufywif.supabase.co/rest/v1/leads?'+urllib.parse.urlencode({'id':'eq.'+lid,'stage':'in.(new,qualified,drafted)'})
    req=urllib.request.Request(url,data=json.dumps(body).encode(),method='PATCH',headers={'apikey':os.environ['SUPABASE_PUBLISHABLE_KEY'],'Authorization':'Bearer '+token,'Content-Type':'application/json','Prefer':'return=minimal'})
    with urllib.request.urlopen(req,timeout=20): pass

def main():
    if os.environ.get('PROSPECT_EMAIL','').lower()!='geisily@alunos.utfpr.edu.br':raise SystemExit('Use designated CRM account')
    token=api('/auth/v1/token?grant_type=password',{'email':os.environ['PROSPECT_EMAIL'],'password':os.environ['PROSPECT_PASSWORD']})['access_token']
    start=time.monotonic()
    for _ in range(12):
        if time.monotonic()-start>100: break
        jobs=api('/rest/v1/rpc/claim_own_investigation',{},token)
        if not jobs: break
        j=jobs[0]; lid=j['lead_id']; step=j['step']
        state='completed'; result={}
        try:
            leads=api('/rest/v1/leads?'+urllib.parse.urlencode({'id':'eq.'+lid,'select':'id,company,source_url,website,audit,stage,segment,archived_at'}),token=token)
            if not leads or leads[0].get('archived_at') or leads[0]['stage'] not in ('new','qualified','drafted'):
                state='blocked';result={'reason':'lead_ineligible'}
            else:
                l=leads[0]; a=l.get('audit') or {}
                if step=='discovery':
                    fresh=refresh(l.get('source_url'),l['company'])
                    if fresh and not fresh.get('identity_mismatch'):
                        a={**a,**fresh};update_lead(lid,{'audit':a},token)
                    if os.environ.get('ENABLE_PUBLIC_SEARCH')=='1':
                        city=(a.get('address') or {}).get('addr:city') or 'Londrina'
                        found=search(l['company'],city)
                        for key in ('website_candidates','contact_candidates'):
                            a[key]=(a.get(key,[])+found.get(key,[]))[:20]
                        update_lead(lid,{'audit':a},token)
                    result={'website':l.get('website'),'candidates':a.get('website_candidates',[]),'contacts':a.get('contact_candidates',[]),'identity_mismatch':fresh.get('identity_mismatch',False)}
                    if not result['website'] and not result['candidates']:state='blocked'
                elif step=='crawl':
                    if l.get('website'):
                        result,score=audit(l['website'],l['company'])
                        if result.get('status')=='audited':
                            update_lead(lid,{'audit':{**a,**result},'score':score},token)
                        else:state='blocked'
                    else:state='blocked';result={'reason':'no_confirmed_website'}
                elif step=='registry':
                    if os.environ.get('ENABLE_REGISTRY_SEARCH')=='1':
                        city=(a.get('address') or {}).get('addr:city') or 'Londrina'
                        matches=lookup(l['company'],city)
                        update_lead(lid,{'audit':{**a,'registry_candidates':matches}},token)
                        result={'candidates':matches}
                        if not matches:state='blocked'
                    else:state='blocked';result={'reason':'registry_search_disabled'}
                elif step=='diagnostic':
                    if l.get('website'):result=api('/functions/v1/enrich-lead',{'lead_id':lid,'provider':'pagespeed'},token)
                    else:state='blocked';result={'reason':'no_confirmed_website'}
                elif step=='qualification':
                    result=api('/functions/v1/analyze-lead',{'lead_id':lid},token)
                    assessment=qualify(l)
                    update_lead(lid,{'audit':{**a,'qualification':assessment}},token)
                    result={'analysis':result,'qualification':assessment}
                elif step=='draft':
                    rows=api('/rest/v1/ai_analyses?'+urllib.parse.urlencode({'lead_id':'eq.'+lid,'state':'eq.completed','select':'result','order':'created_at.desc','limit':1}),token=token)
                    body=rows[0]['result'].get('draft') if rows else None
                    if body:
                        existing=api('/rest/v1/outreach_drafts?'+urllib.parse.urlencode({'lead_id':'eq.'+lid,'select':'id','limit':1}),token=token)
                        if not existing:api('/rest/v1/outreach_drafts',{'lead_id':lid,'channel':'email','body':body},token)
                        result={'draft_available':True}
                    else:state='blocked';result={'reason':'no_analysis'}
        except (OSError,ValueError,KeyError) as e:
            state='pending';result={'reason':type(e).__name__}
        ok=api('/rest/v1/rpc/finish_own_investigation',{'job_id':j['id'],'expected_attempt':j['attempts'],'outcome':state,'payload':result},token)
        print(step,state,'recorded' if ok else 'lease_expired')
if __name__=='__main__':main()
