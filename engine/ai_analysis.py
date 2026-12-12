import json
import os
import urllib.request

MODEL = "gemini-3.1-flash-lite"
OPTIONS = {"discovery": "Entender a presença digital e as necessidades da empresa", "review": "Oferecer revisão técnica preliminar do site", "landing": "Avaliar a possibilidade de uma landing page"}

def evidence(lead):
    audit = lead.get("audit") or {}
    checks = audit.get("checks") or {}
    return {"website_known": bool(lead.get("website")), "missing_checks": [k for k in ("title","viewport","description","h1") if audit.get("status") == "audited" and checks.get(k) is False]}

def allowed(facts):
    return ["discovery", "landing"] + (["review"] if facts["missing_checks"] else [])

def validate(value, facts):
    if not isinstance(value, dict) or set(value) != {"recommendation"} or value["recommendation"] not in allowed(facts):
        raise ValueError("Unsupported recommendation")
    return value["recommendation"]

def analyze(lead, reserve):
    facts = evidence(lead)
    key = os.environ["GEMINI_API_KEY"]
    prompt = json.dumps({"instruction":"Choose one recommendation from allowed. Return JSON with only recommendation. Unknown is not absence.", "evidence":facts,"allowed":allowed(facts)})
    payload = {"contents":[{"parts":[{"text":prompt}]}],"generationConfig":{"responseMimeType":"application/json","maxOutputTokens":128,"temperature":0}}
    req = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models/"+MODEL+":generateContent",data=json.dumps(payload).encode(),headers={"x-goog-api-key":key,"Content-Type":"application/json"})
    reserve()
    with urllib.request.urlopen(req,timeout=30) as response:
        result=json.load(response)
    parts=result["candidates"][0]["content"]["parts"]
    choice=validate(json.loads("".join(p.get("text","") for p in parts if not p.get("thought"))),facts)
    return {"evidence":facts,"recommendation":OPTIONS[choice],"draft":"Olá! Trabalho com desenvolvimento de sites e landing pages. Gostaria de entender as necessidades digitais da sua empresa. Podemos conversar sem compromisso?","review_required":True,"usage":result.get("usageMetadata",{})}
