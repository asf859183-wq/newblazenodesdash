/* BlazeNodes shared client helpers */
async function api(path,method="GET",data){
  const r=await fetch("/api"+path,{method,headers:data?{"Content-Type":"application/json"}:{},body:data?JSON.stringify(data):undefined,credentials:"same-origin"});
  let j={};try{j=await r.json()}catch(e){}
  if(!r.ok)throw new Error(j.error||"Something went wrong.");return j}
function toast(m){let t=document.getElementById("toast");if(!t){t=document.createElement("div");t.id="toast";t.className="toast";document.body.appendChild(t)}
  t.textContent=m;t.classList.add("show");clearTimeout(window._tt);window._tt=setTimeout(()=>t.classList.remove("show"),2800)}
const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const $=id=>document.getElementById(id);
const I=(p)=>`<svg viewBox="0 0 24 24">${p}</svg>`;
const ICON={cpu:I('<rect x="5" y="5" width="14" height="14" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M9 2v3M15 2v3M9 19v3M15 19v3M2 9h3M2 15h3M19 9h3M19 15h3"/>'),
 ram:I('<rect x="2" y="7" width="20" height="9" rx="1.5"/><path d="M6 16v3M10 16v3M14 16v3M18 16v3"/>'),disk:I('<path d="M22 12H2"/><path d="M5.5 5h13l3.5 7v6a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2v-6z"/>'),
 server:I('<rect x="3" y="3" width="18" height="7" rx="2"/><rect x="3" y="14" width="18" height="7" rx="2"/><path d="M7 6.5h.01M7 17.5h.01"/>'),term:I('<path d="m4 17 6-6-6-6M12 19h8"/>'),
 check:I('<path d="m5 12.5 4.5 4.5L19 7.5"/>'),bolt:I('<path d="M13 2 3 14h7l-1 8 10-12h-7z"/>'),shield:I('<path d="M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6z"/>'),
 user:I('<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 4-6 8-6s8 2 8 6"/>'),users:I('<circle cx="9" cy="8" r="3.5"/><path d="M2 20c0-3.5 3-5.5 7-5.5s7 2 7 5.5M17 4.5a3.5 3.5 0 0 1 0 7M22 20c0-2.5-1.5-4-4-5"/>'),
 node:I('<rect x="9" y="3" width="6" height="5" rx="1"/><rect x="2" y="16" width="6" height="5" rx="1"/><rect x="16" y="16" width="6" height="5" rx="1"/><path d="M12 8v4M5 16v-4h14v4"/>'),
 cog:I('<circle cx="12" cy="12" r="3"/><path d="M19 12a7 7 0 0 0-.1-1.2l2-1.6-2-3.4-2.4 1a7 7 0 0 0-2-1.2L14 3h-4l-.4 2.6a7 7 0 0 0-2 1.2l-2.4-1-2 3.4 2 1.6A7 7 0 0 0 5 12c0 .4 0 .8.1 1.2l-2 1.6 2 3.4 2.4-1c.6.5 1.3.9 2 1.2L10 21h4l.4-2.6c.7-.3 1.4-.7 2-1.2l2.4 1 2-3.4-2-1.6c.1-.4.2-.8.2-1.2z"/>'),
 plus:I('<path d="M12 5v14M5 12h14"/>'),grid:I('<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>'),
 out:I('<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4M16 17l5-5-5-5M21 12H9"/>'),dl:I('<path d="M12 3v12m0 0-4-4m4 4 4-4M4 21h16"/>'),copy:I('<rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15V5a2 2 0 0 1 2-2h10"/>'),
 chev:I('<path d="m6 9 6 6 6-6"/>'),eye:I('<path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>')};
const icons=(r=document)=>r.querySelectorAll("[data-icon]").forEach(e=>e.innerHTML=ICON[e.dataset.icon]||"");
const copy=(t,m="Copied")=>navigator.clipboard.writeText(t).then(()=>toast(m),()=>toast("Copy failed"));
const ago=t=>{if(!t)return"never";const s=Math.floor(Date.now()/1000-t);return s<60?s+"s ago":s<3600?Math.floor(s/60)+"m ago":s<86400?Math.floor(s/3600)+"h ago":Math.floor(s/86400)+"d ago"};
const fmtRam=mb=>mb>=1024?(mb/1024).toFixed(mb%1024?1:0)+" GB":mb+" MB";
let BRAND={company:"BlazeNodes VPS",logo:""};
async function loadBrand(page){
  try{BRAND=await api("/branding")}catch(e){}
  document.querySelectorAll(".brand-name").forEach(e=>e.textContent=BRAND.company);
  document.querySelectorAll(".brand-mark").forEach(e=>e.innerHTML=BRAND.logo?`<img alt="" src="${BRAND.logo}">`:esc(BRAND.company.trim()[0]||"B"));
  document.title=(page?page+" — ":"")+BRAND.company;
  if(BRAND.logo){let l=document.querySelector("link[rel=icon]")||document.head.appendChild(Object.assign(document.createElement("link"),{rel:"icon"}));l.href=BRAND.logo}
  return BRAND}
const brandHTML=()=>`<a class="brand" href="index.html"><span class="brand-mark"></span><span class="brand-name"></span></a>`;

const WIN_SVG='<svg viewBox="0 0 24 24" style="width:60%;height:60%"><path fill="#4cc2ff" d="M0 3.4 9.8 2v9.4H0zM11 1.8 24 0v11.4H11zM0 12.6h9.8V22L0 20.6zM11 12.6h13V24L11 22.2z"/></svg>';
const brandCol=h=>{h=(h||"888888").replace("#","");let r=parseInt(h.slice(0,2),16),g=parseInt(h.slice(2,4),16),b=parseInt(h.slice(4,6),16);const L=(.299*r+.587*g+.114*b)/255;if(L<.5){const k=(.62-L)/(1-L);r=Math.round(r+(255-r)*k);g=Math.round(g+(255-g)*k);b=Math.round(b+(255-b)*k)}return[r,g,b].map(x=>x.toString(16).padStart(2,"0")).join("")};
window.__lf=function(i){if(i.dataset.t==="1"){i.replaceWith(document.createTextNode(i.dataset.l));return}i.dataset.t="1";i.src="https://cdn.jsdelivr.net/npm/simple-icons@latest/icons/"+i.dataset.s+".svg";i.style.filter="invert(1)"};
const osLogo=(o,sz=28)=>{const slug=o.osSlug||o.slug,col=o.osColor||o.color,nm=(o.osName||o.name||"?");
  if(slug==="windows")return `<span class="osl real" style="--c:#${col};width:${sz}px;height:${sz}px">${WIN_SVG}</span>`;
  return `<span class="osl real" style="--c:#${col};width:${sz}px;height:${sz}px"><img alt="" loading="lazy" data-s="${slug}" data-l="${esc(nm[0])}" src="https://cdn.simpleicons.org/${slug}/${brandCol(col)}" onerror="__lf(this)"></span>`};

ICON.link=I('<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/>');
ICON.pin=I('<path d="M12 21s7-6.2 7-11.5A7 7 0 0 0 5 9.5C5 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>');
ICON.back=I('<path d="m15 6-6 6 6 6"/>');
const fmtGb=g=>g>=1024?(g/1024).toFixed(1)+" TB":(+g).toFixed(g%1?1:0)+" GB";
const pct=(a,b)=>b?Math.min(100,Math.round(a/b*100)):0;
const poolRow=(l,used,tot,fmt)=>`<div class="pl-row"><small><span>${l}</span><b>${fmt(used)} / ${fmt(tot)}</b></small><div class="pl-bar"><i class="${pct(used,tot)>85?"hot":""}" style="width:${pct(used,tot)}%"></i></div></div>`;
const safeNext=n=>/^[a-z0-9_-]+\.html(\?[\w=&.-]*)?$/i.test(n||"")?n:"dashboard.html";

/* ---- live provisioning console (shared by dashboard, create page and landing demo) ---- */
const STAGES=[["Queued",0],["Image",5],["Disk",50],["Boot",60],["Setup",90],["Ready",100]];
const T0={};
const stageOf=p=>{let c=0;STAGES.forEach((s,i)=>{if(p>=s[1])c=i});return c};
const clk=t=>new Date(t*1000).toLocaleTimeString([],{hour12:false});
const mmss=s=>{s=Math.max(0,Math.floor(s));return String(Math.floor(s/60)).padStart(2,"0")+":"+String(s%60).padStart(2,"0")};
function lvLines(steps,done){return steps.map((s,i)=>{const last=i===steps.length-1&&!done;return `<div class="ln ${last?"now":"ok"}"><time>${clk(s.t)}</time><b>${last?"›":"✓"}</b><span>${esc(s.m)}</span></div>`}).join("")}
function liveConsole(m,o){o=o||{};const pr=m.prog||{pct:0,steps:[]},pct=Math.min(100,pr.pct||0),cur=stageOf(pct);if(!T0[m.id])T0[m.id]=Date.now()/1000;
  const since=m.claimedAt&&Date.now()/1000-m.claimedAt<3600&&m.claimedAt<=Date.now()/1000+5?m.claimedAt:T0[m.id];
  return `<div class="live" data-id="${m.id}" data-since="${since}" data-n="${pr.steps.length}">
  <div class="lv-top"><span class="lv-dot"></span><b>LIVE</b><span class="lv-t">${esc(o.title||"Provisioning")}</span><span class="lv-el" data-el>00:00</span><span class="lv-pct" data-pct>${pct}%</span></div>
  <div class="lv-stages">${STAGES.map((s,i)=>`<div class="st ${i<cur||pct>=100?"done":i===cur?"act":""}"><i>${i<cur||pct>=100?"✓":i+1}</i><span>${s[0]}</span></div>`).join("")}</div>
  <div class="lv-bar"><i data-bar style="width:${Math.max(3,pct)}%"></i></div>
  <div class="lv-log" data-log>${pr.steps.length?lvLines(pr.steps):`<div class="ln now"><time>${clk(Date.now()/1000)}</time><b>›</b><span>Waiting for the host to pick this up…</span></div>`}</div></div>`}
function patchLive(el,m){const pr=m.prog||{pct:0,steps:[]},pct=Math.min(100,pr.pct||0),cur=stageOf(pct);
  el.querySelector("[data-pct]").textContent=pct+"%";el.querySelector("[data-bar]").style.width=Math.max(3,pct)+"%";
  el.querySelectorAll(".st").forEach((s,i)=>{const d=i<cur||pct>=100;s.className="st "+(d?"done":i===cur?"act":"");s.querySelector("i").textContent=d?"✓":i+1});
  const n=pr.steps.length;if(+el.dataset.n!==n||n===0){const lg=el.querySelector("[data-log]");const had=+el.dataset.n;
    if(!had||n<had){lg.innerHTML=n?lvLines(pr.steps):lg.innerHTML}
    else{lg.querySelectorAll(".ln.now").forEach(x=>{x.className="ln ok";x.querySelector("b").textContent="✓"});pr.steps.slice(had).forEach((s,k)=>{const d=document.createElement("div");d.className="ln now";d.innerHTML=`<time>${clk(s.t)}</time><b>›</b><span>${esc(s.m)}</span>`;lg.appendChild(d)})}
    el.dataset.n=n;lg.scrollTop=lg.scrollHeight}}
