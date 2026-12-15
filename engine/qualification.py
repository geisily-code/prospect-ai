def qualify(lead):
    a=lead.get('audit') or {}
    checks=a.get('checks') or {}
    known=[checks[k] for k in ('title','viewport','description','h1') if isinstance(checks.get(k),bool)] if a.get('status')=='audited' else []
    contacts=a.get('contact_candidates') or []
    dimensions={
        'digital_need': round(30*sum(v is False for v in known)/len(known)) if known else None,
        'commercial_return': None,
        'service_fit': 20 if known and any(v is False for v in known) else None,
        'contact_availability': 15 if any(c.get('verified') is True for c in contacts if isinstance(c,dict)) else None,
        'evidence_confidence': 10 if len(known)==4 and lead.get('website') else None}
    weights={'digital_need':30,'commercial_return':25,'service_fit':20,'contact_availability':15,'evidence_confidence':10}
    coverage=sum(weights[k] for k,v in dimensions.items() if v is not None)
    return {'dimensions':dimensions,'coverage':coverage,'score':sum(v for v in dimensions.values() if v is not None) if coverage else None,'model':'evidence-v1','unknown_is_not_absence':True}
