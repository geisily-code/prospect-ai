const origin="https://prospect-ai-fbmq.netlify.app";
const model="gemini-3.1-flash-lite";
const headers={"Access-Control-Allow-Origin":origin,"Access-Control-Allow-Headers":"authorization, apikey, content-type","Access-Control-Allow-Methods":"POST, OPTIONS","Content-Type":"application/json","Cache-Control":"no-store"};
const out=(data:unknown,status=200)=>new Response(JSON.stringify(data),{status,headers});
Deno.serve(async req=>{
 if(req.method==="OPTIONS")return new Response(null,{status:204,headers});
 if(req.method!=="POST")return out({error:"Método inválido"},405);
 const url=Deno.env.get("SUPABASE_URL"), anon=Deno.env.get("SUPABASE_ANON_KEY"), service=Deno.env.get("SUPABASE_SERVICE_ROLE_KEY"), key=Deno.env.get("GEMINI_API_KEY");
 const auth=req.headers.get("Authorization");
 if(!auth?.startsWith("Bearer "))return out({error:"Login necessário"},401);
 if(!url||!anon||!service)return out({error:"Backend não configurado"},503);
 let reserved:string|undefined;
 const admin={apikey:service,Authorization:"Bearer "+service,"Content-Type":"application/json",Prefer:"return=representation"};
 try{
 const userRes=await fetch(url+"/auth/v1/user",{headers:{apikey:anon,Authorization:auth}});
 if(!userRes.ok)return out({error:"Sessão inválida"},401);
 const user=await userRes.json();
 if(user.email!=="geisily@alunos.utfpr.edu.br"||!user.email_confirmed_at)return out({error:"Conta não autorizada"},403);
 if(!key)return out({error:"Gemini ainda não configurado"},503);
 const {lead_id}=await req.json();
 if(typeof lead_id!=="string"||!/^[0-9a-f-]{36}$/i.test(lead_id))return out({error:"Lead inválido"},400);
 const q=new URLSearchParams({id:"eq."+lead_id,owner_id:"eq."+user.id,select:"id,website,audit,stage,segment"});
 const leadRes=await fetch(url+"/rest/v1/leads?"+q,{headers:admin});
 if(!leadRes.ok)return out({error:"Consulta falhou"},502);
 const [lead]=await leadRes.json();
 if(!lead||lead.stage==="opted_out")return out({error:"Lead indisponível"},404);
 const facts={website_known:!!lead.website,missing_checks:["title","viewport","description","h1"].filter(k=>lead.audit?.status==="audited"&&lead.audit?.checks?.[k]===false)};
 const er=await fetch(url+"/rest/v1/lead_enrichments?"+new URLSearchParams({lead_id:"eq."+lead_id,owner_id:"eq."+user.id,provider:"eq.pagespeed",state:"eq.completed",select:"result,created_at",order:"created_at.desc",limit:"1"}),{headers:admin});const es=er.ok?await er.json():[];let currentUrl="";try{const w=new URL(lead.website);currentUrl=w.origin+w.pathname}catch{} const evidenceRow=es[0];const age=Date.now()-Date.parse(evidenceRow?.created_at||"");const performance=currentUrl&&evidenceRow?.result?.requested_url===currentUrl&&age>=0&&age<30*86400000?evidenceRow.result.mobile_performance:null;const score=typeof performance==="number"&&performance>=0&&performance<=100?performance:null;const options=["discovery","landing",...(facts.missing_checks.length||score!==null&&score<50?["review"]:[])];
 const reservation=await fetch(url+"/rest/v1/ai_analyses",{method:"POST",headers:admin,body:JSON.stringify({owner_id:user.id,lead_id,model})});
 if(!reservation.ok)return out({error:"Reserva recusada: cota ou banco indisponível"},429);
 reserved=(await reservation.json())[0].id;
 const ai=await fetch("https://generativelanguage.googleapis.com/v1beta/models/"+model+":generateContent",{method:"POST",headers:{"x-goog-api-key":key,"Content-Type":"application/json"},signal:AbortSignal.timeout(25000),body:JSON.stringify({contents:[{parts:[{text:JSON.stringify({instruction:"Return JSON with only recommendation from allowed. Unknown is not absence.",evidence:{...facts,mobile_performance:score},allowed:options})}]}],generationConfig:{responseMimeType:"application/json",maxOutputTokens:128,temperature:0}})});
 if(!ai.ok)throw Error("provider");
 const data=await ai.json();const choice=JSON.parse(data.candidates[0].content.parts.filter((p:any)=>!p.thought).map((p:any)=>p.text||"").join(""));
 if(Object.keys(choice).length!==1||!options.includes(choice.recommendation))throw Error("validation");
 const labels:Record<string,string>={discovery:"Entender necessidades digitais",landing:"Avaliar landing page",review:"Oferecer revisão técnica preliminar"};
 const approach=choice.recommendation==="review"?(score!==null&&score<50?"Uma auditoria preliminar de desempenho mobile indicou "+score+"/100. Podemos conversar sobre possíveis melhorias?":"Uma revisão preliminar identificou pontos técnicos que podemos avaliar juntos."):choice.recommendation==="landing"?"Gostaria de entender se uma página dedicada ajudaria na divulgação dos seus serviços.":"Gostaria de entender como vocês utilizam seus canais digitais para atrair clientes.";const result={evidence:{...facts,mobile_performance:score},recommendation:labels[choice.recommendation],draft:"Olá! Trabalho com desenvolvimento de sites e landing pages. "+approach+" Podemos marcar uma conversa sem compromisso?",review_required:true,usage:data.usageMetadata||{}};
 const save=await fetch(url+"/rest/v1/ai_analyses?id=eq."+reserved+"&owner_id=eq."+user.id,{method:"PATCH",headers:admin,body:JSON.stringify({state:"completed",result})});
 if(!save.ok)throw Error("save");
 return out(result);
 }catch{
 if(reserved)await fetch(url+"/rest/v1/ai_analyses?id=eq."+reserved,{method:"PATCH",headers:admin,body:JSON.stringify({state:"failed",result:{error:"Análise não concluída"}})}).catch(()=>{});
 return out({error:"Análise não concluída; nenhuma nova tentativa automática"},502);
 }
});