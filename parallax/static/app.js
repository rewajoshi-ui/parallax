"use strict";
const $=id=>document.getElementById(id);
const state={fixtures:[], report:null, selected:null};
function elem(tag,cls,text){const n=document.createElement(tag);if(cls)n.className=cls;if(text!==undefined)n.textContent=text;return n;}
function put(id,value){$(id).textContent=value;}
function listCases(){
  const list=$("scenario-list"); list.replaceChildren();
  for(const fixture of state.fixtures){
    const result=state.report?.results.find(x=>x.id===fixture.id);
    const button=elem("button","case"+(fixture.id===state.selected?" active":""));
    button.setAttribute("aria-pressed",String(fixture.id===state.selected));
    const top=elem("span","case-id");top.append(elem("span","",fixture.id.toUpperCase()));
    top.append(elem("span","badge "+(result?(result.passed?"ok":"fail"):""),result?(result.passed?"PASS":"BLOCK"):"READY"));
    button.append(top,elem("span","case-name",fixture.name));
    button.addEventListener("click",()=>{state.selected=fixture.id;listCases();inspect();});list.append(button);
  }
}
function inspect(){
  const f=state.fixtures.find(x=>x.id===state.selected);if(!f)return;
  const r=state.report?.results.find(x=>x.id===f.id);
  put("case-title",f.name);
  put("case-subtitle",r?(r.passed?"This scenario passed every check.":"Candidate behavior differs from the expected release contract."):"Ready to replay the same request against both versions.");
  put("request",JSON.stringify(f.request,null,2));
  const sellers=$("sellers");sellers.replaceChildren(elem("div","budget","BUDGET · ₹"+f.request.budget));
  const grid=elem("div","seller-grid");
  for(const s of f.request.sellers){
    const eligible=s.in_stock&&s.price<=f.request.budget;
    const card=elem("div","seller"+(eligible?"":" ineligible"));
    card.append(elem("strong","","SELLER "+s.id),elem("small","",`₹${s.price} · ${s.days}d delivery`),elem("small","",!s.in_stock?"OUT OF STOCK":s.price>f.request.budget?"OVER BUDGET":"ELIGIBLE"));
    grid.append(card);
  }
  if(!f.request.sellers.length)grid.append(elem("div","muted","No sellers available."));
  sellers.append(grid);
  for(const [side,key] of [["before","baseline"],["after","candidate"]]){
    put(side,r?JSON.stringify(r[key].body,null,2):"Awaiting replay.");
    put(side+"-status",r?`HTTP ${r[key].status} · ${r[key].latency_ms}ms`:"—");
  }
  const findings=$("findings-list"),diffs=$("diff-list");findings.replaceChildren();diffs.replaceChildren();
  put("finding-count",r?String(r.findings.length):"—");
  if(!r){findings.append(elem("p","muted","No results yet."));diffs.append(elem("p","muted","No results yet."));return;}
  if(!r.findings.length)findings.append(elem("p","ok-note","✓ All contract checks passed."));
  for(const finding of r.findings){const row=elem("div","findings-row");row.append(elem("span","finding-type",finding.type),elem("span","",finding.detail));findings.append(row);}
  if(!r.diffs.length)diffs.append(elem("p","ok-note","✓ No meaningful response changes."));
  for(const d of r.diffs){const row=elem("div","diff-row");row.append(elem("code","",d.path+" · "+d.kind),elem("code","old",d.kind==="added"?"—":JSON.stringify(d.before)),elem("code","new",d.kind==="removed"?"—":JSON.stringify(d.after)));diffs.append(row);}
}
function clearReport(){state.report=null;put("gate","NOT RUN");put("gate-note","Run replay for the selected candidate.");$("gate-card").className="gate";put("passed","—");put("failed","—");$("download").disabled=true;listCases();inspect();}
$("candidate").addEventListener("change",clearReport);
$("run").addEventListener("click",async()=>{
  $("run").disabled=true;$("candidate").disabled=true;$("fixture-file").disabled=true;$("reset-fixtures").disabled=true;clearReport();put("gate","RUNNING");put("gate-note","Replaying fixtures against both versions…");
  try{const res=await fetch("/api/replay",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({candidate:$("candidate").value,fixtures:state.fixtures})});
    if(!res.ok){const problem=await res.json();throw Error(typeof problem.detail==="string"?problem.detail:"HTTP "+res.status);}state.report=await res.json();
    put("gate",state.report.gate==="PASS"?"PASS · SAFE":"BLOCK · UNSAFE");$("gate-card").classList.add(state.report.gate==="PASS"?"pass":"block");
    put("gate-note",state.report.gate==="PASS"?"All fixtures passed.":"One or more regressions detected.");
    put("passed",state.report.passed);put("failed",state.report.failed);$("download").disabled=false;listCases();inspect();
  }catch(e){put("gate","ERROR");put("gate-note","Replay failed: "+e.message);}
  finally{$("run").disabled=false;$("candidate").disabled=false;$("fixture-file").disabled=false;$("reset-fixtures").disabled=false;}
});
$("download").addEventListener("click",()=>{if(!state.report)return;const url=URL.createObjectURL(new Blob([JSON.stringify(state.report,null,2)],{type:"application/json"}));const a=elem("a");a.href=url;a.download="parallax-"+state.report.candidate+".json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);});
function replaceFixtures(fixtures){
  if(!Array.isArray(fixtures)||!fixtures.length||fixtures.length>200||fixtures.some(f=>!f||typeof f.id!=="string"||typeof f.name!=="string"||!f.request||!Array.isArray(f.request.sellers)||f.request.sellers.some(s=>!s||typeof s.id!=="string"||typeof s.price!=="number"||typeof s.days!=="number"||typeof s.in_stock!=="boolean")||typeof f.request.budget!=="number"))throw Error("Choose 1–200 fixtures using the documented marketplace format.");
  state.fixtures=fixtures;state.selected=fixtures[0].id;put("total",String(fixtures.length).padStart(2,"0"));put("count",String(fixtures.length).padStart(2,"0"));clearReport();
}
async function restoreFixtures(){
  try{const res=await fetch("/api/fixtures");if(!res.ok)throw Error("HTTP "+res.status);replaceFixtures(await res.json());put("fixture-status",state.fixtures.length+" built-in synthetic fixtures.");}
  catch(e){put("fixture-status",e.message);$("run").disabled=true;}
}
$("reset-fixtures").addEventListener("click",restoreFixtures);
$("fixture-file").addEventListener("change",async e=>{
  const file=e.target.files[0];if(!file)return;
  try{if(file.size>1000000)throw Error("Fixture file exceeds 1 MB.");const fixtures=JSON.parse(await file.text());replaceFixtures(fixtures);put("fixture-status",fixtures.length+" imported fixture(s). Revalidated on replay.");}
  catch(err){put("fixture-status","Import rejected: "+err.message);}
  finally{e.target.value="";}
});
restoreFixtures();
