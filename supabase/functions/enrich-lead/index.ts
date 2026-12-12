const headers={"Access-Control-Allow-Origin":"https://prospect-ai-fbmq.netlify.app","Access-Control-Allow-Headers":"authorization,apikey,content-type","Access-Control-Allow-Methods":"POST,OPTIONS","Content-Type":"application/json","Cache-Control":"no-store"};
const out=(d:unknown,s=200)=>new Response(JSON.stringify(d),{status:s,headers});
Deno.serve(async req=>{
if(req.method==="OPTIONS")return new Response(null,{status:204,headers});
if(req.method!=="POST")return out({error:"Método inválido"},405);
const base=Deno.env.get("SUPABASE_URL"),anon=Deno.env.get("SUPABASE_ANON_KEY"),service=Deno.env.get("SUPABASE_SERVICE_ROLE_KEY"),auth=req.headers.get("Authorization");
if(!auth||!base||!anon||!service)return out({error:"Acesso indisponível"},401);
const admin={apikey:service,Authorization:"Bearer "+service,"Content-Type":"application/json",Prefer:"return=representation"};
let id:string|undefined;
try{
const ur=await fetch(base+"/auth/v1/user",{headers:{apikey:anon,Authorization:auth}});if(!ur.ok)return out({error:"Sessão inválida"},401);
const u=await ur.json();if(u.email!=="geisily@alunos.utfpr.edu.br"||!u.email_confirmed_at)return out({error:"Não autorizado"},403);
const {lead_id,provider,cnpj}=await req.json();if(typeof lead_id!=="string"||!/^[0-9a-f-]{36}$/i.test(lead_id)||!["pagespeed","brasilapi"].includes(provider))return out({error:"Dados inválidos"},400);
const lr=await fetch(base+"/rest/v1/leads?"+new URLSearchParams({id:"eq."+lead_id,owner_id:"eq."+u.id,select:"website,stage"}),{headers:admin});if(!lr.ok)return out({error:"Consulta falhou"},502);
const [l]=await lr.json();if(!l||l.stage==="opted_out")return out({error:"Lead indisponível"},404);
let target:string;let n="";let requestedUrl="";
if(provider==="pagespeed"){const key=Deno.env.get("PAGESPEED_API_KEY");if(!key)return out({error:"Chave não configurada"},503);if(!l.website)return out({error:"Site não identificado"},400);const url=new URL(l.website);if(url.protocol!=="https:"||url.username||url.password||url.port||!url.hostname.includes(".")||!/[a-z]$/i.test(url.hostname)||/\.(local|internal|localhost)$/i.test(url.hostname))return out({error:"Site HTTPS público necessário"},400);requestedUrl=url.origin+url.pathname;target="https://www.googleapis.com/pagespeedonline/v5/runPagespeed?"+new URLSearchParams({url:requestedUrl,strategy:"mobile",category:"performance",key});}
else{n=String(cnpj||"").replace(/[. /-]/g,"");if(!/^\d{14}$/.test(n)||new Set(n).size===1)return out({error:"CNPJ inválido"},400);for(const w of [[5,4,3,2,9,8,7,6,5,4,3,2],[6,5,4,3,2,9,8,7,6,5,4,3,2]]){const r=w.reduce((s,v,i)=>s+v*Number(n[i]),0)%11;if(Number(n[w.length])!==(r<2?0:11-r))return out({error:"CNPJ inválido"},400);}target="https://brasilapi.com.br/api/cnpj/v1/"+n;}
const reserve=await fetch(base+"/rest/v1/lead_enrichments",{method:"POST",headers:admin,body:JSON.stringify({owner_id:u.id,lead_id,provider})});if(!reserve.ok)return out({error:"Reserva recusada; limite ou banco indisponível"},429);id=(await reserve.json())[0].id;
const response=await fetch(target,{signal:AbortSignal.timeout(55000),redirect:"error"});if(!response.ok)throw Error("provider");const d=await response.json();let result;
if(provider==="pagespeed"){const r=d.lighthouseResult,s=r?.categories?.performance?.score;if(typeof s!=="number"||s<0||s>1)throw Error("score");result={requested_url:requestedUrl,mobile_performance:Math.round(s*100),final_url:r.finalDisplayedUrl,fetch_time:r.fetchTime,source:"Google PageSpeed Insights"};}
else{if(d.cnpj!==n)throw Error("mismatch");result={cnpj:n,legal_name:d.razao_social,trade_name:d.nome_fantasia,city:d.municipio,state:d.uf,activity:d.cnae_fiscal_descricao,registration_status:d.descricao_situacao_cadastral,match_verified:false,source:"BrasilAPI"};}
const save=await fetch(base+"/rest/v1/lead_enrichments?id=eq."+id,{method:"PATCH",headers:admin,body:JSON.stringify({state:"completed",result})});if(!save.ok)throw Error("save");return out(result);
}catch{if(id)await fetch(base+"/rest/v1/lead_enrichments?id=eq."+id,{method:"PATCH",headers:admin,body:JSON.stringify({state:"failed",result:{error:"Consulta não concluída"}})}).catch(()=>{});return out({error:"Consulta não concluída"},502);}
});