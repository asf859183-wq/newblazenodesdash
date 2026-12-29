let ME=null,MS=[],LOC=null,OS=null,FAM="Popular",Q="",BUSY=false,POLL=null;
const KINDN={kvm:"KVM virtual machine",lxc:"LXC container"};
const app=$("app");
async function boot(){await loadBrand("Create server");icons();
  try{ME=await api("/me")}catch(e){return fail("Cannot reach the panel.")}
  if(!ME.user)return location.replace("auth.html?next=create.html");
  $("who").textContent=ME.user.email;
  try{MS=(await api("/machines/mine")).machines}catch(e){}
  const first=ME.nodes.find(n=>n.kind==="kvm"&&!n.peer)||ME.nodes[0];LOC=first||null;fixOs();render()}
function fail(m){app.innerHTML=`<div class="card empty"><b>${esc(m)}</b></div>`}
const kind=()=>LOC?LOC.kind:"kvm";
const can=o=>!!o[kind()]&&!(o.local&&(!LOC||LOC.id!==0));
function fixOs(){const ok=ME.oses.find(o=>o.id===OS&&can(o));if(ok)return;
  const pick=ME.oses.find(o=>o.popular&&!o.win&&can(o))||ME.oses.find(can);OS=pick?pick.id:null}
const fams=()=>["Popular",...new Set(ME.oses.map(o=>o.family)),"All"];
function locCard(n){const free=n.free===null?"Available":n.free+" free",full=n.free!==null&&n.free<=0;
  return `<button type="button" class="loc ${LOC&&n.id===LOC.id?"on":""}" data-loc="${n.id}" ${full?"disabled":""}><span class="chk"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><path d="m5 12.5 4.5 4.5L19 7.5"/></svg></span>
   <b>${esc(n.name)}</b><small>${n.region?esc(n.region):(n.peer?"Linked panel":"Primary location")}</small><div class="tags"><span class="tag ${n.kind}">${n.kind.toUpperCase()}</span><span class="pill ${full?"p-bad":"p-ok"}">${full?"Full":free}</span></div></button>`}
function osCard(o){const k=kind(),av=can(o);
  return `<button type="button" class="oc ${o.id===OS?"on":""} ${av?"":"na"}" data-os="${o.id}" ${av?"":"disabled"} title="${av?"":o.local?"Only on the main host":"Not available on "+k.toUpperCase()+" servers"}"><span class="chk"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><path d="m5 12.5 4.5 4.5L19 7.5"/></svg></span>
   ${osLogo(o,38)}<span style="min-width:0"><b>${esc(o.name)}</b><small>${esc(o.desc||"")}</small><span class="tags">${o.win?'<span class="tag win">RDP</span>':""}${o.kvm?'<span class="tag kvm">KVM</span>':""}${o.lxc?'<span class="tag lxc">LXC</span>':""}</span></span></button>`}
function render(){
  const n=MS.length,lim=ME.limit,atLimit=n>=lim,auto=ME.autoProvision,locs=ME.nodes;
  if(!auto){const can=ME.available>0&&!atLimit;
    app.innerHTML=`<div class="pg-h"><h1>Get a server</h1><p>Servers are handed out from a ready-made pool.</p></div><div class="deploy card">${atLimit?`<div class="warn">You already use ${n} of ${lim} server slots.</div>`:ME.available>0?`<p>${ME.available} server${ME.available>1?"s are":" is"} ready to claim.</p>`:`<div class="warn">No servers are available right now. Please check back soon.</div>`}
     <button class="btn btn-p full" id="claim" style="margin-top:14px" ${can?"":"disabled"}>Claim a server</button></div>`;
    $("claim").onclick=()=>go({});return}
  if(!locs.length){app.innerHTML=`<div class="pg-h"><h1>Create a server</h1></div><div class="card empty"><b>No capacity right now</b>Every location is offline or full. Please try again shortly.</div>`;return}
  const q=Q.toLowerCase(),list=ME.oses.filter(o=>(FAM==="All"||(FAM==="Popular"?o.popular:o.family===FAM))&&(!q||(o.name+" "+o.family).toLowerCase().includes(q)));
  const groups=[["Primary",locs.filter(x=>!x.peer&&x.id===0)],["Nodes",locs.filter(x=>!x.peer&&x.id!==0)],["Linked panels",locs.filter(x=>x.peer)]].filter(g=>g[1].length);
  const o=ME.oses.find(x=>x.id===OS),sp=ME.specs;
  app.innerHTML=`<div class="pg-h fade"><h1>Create a server</h1><p>Choose where it runs and which operating system to install. Ready in about a minute.</p></div>
  <div class="wiz"><div>
   <section class="step fade"><div class="step-h"><span class="step-n">1</span><div><h2>Location</h2><p>The node or panel that will host your server.</p></div></div>
    ${groups.map(g=>`<div class="grp">${g[0]}</div><div class="locs">${g[1].map(locCard).join("")}</div>`).join("")}</section>
   <section class="step fade"><div class="step-h"><span class="step-n">2</span><div><h2>Operating system</h2><p>${ME.oses.length} distributions. Some are only available on ${kind()==="kvm"?"LXC":"KVM"} servers and appear dimmed.</p></div></div>
    <div class="osbar"><input id="osq" type="search" placeholder="Search distributions…" value="${esc(Q)}"><div class="fams">${fams().map(f=>`<button type="button" class="fam ${f===FAM?"on":""}" data-fam="${esc(f)}">${esc(f)}</button>`).join("")}</div></div>
    ${list.length?`<div class="osc">${list.map(osCard).join("")}</div>`:`<div class="nores">No distributions match your search.</div>`}</section>
  </div>
  <aside class="sum fade"><div class="card"><h3>Summary</h3>
    <div class="sum-sp"><div><b>${sp.vcpus}</b><small>vCPU</small></div><div><b>${sp.ramGb}</b><small>GB RAM</small></div><div><b>${sp.diskGb}</b><small>GB disk</small></div></div>
    <div class="sum-r"><span>Location</span><b>${LOC?esc(LOC.name):"—"}</b></div><div class="sum-r"><span>Type</span><b>${KINDN[kind()]}</b></div>
    <div class="sum-r"><span>System</span><b>${o?esc(o.name):"Choose one"}</b></div>${o&&o.win?'<div class="warn" style="margin:10px 0 0">Windows uses Remote Desktop and needs a licensed image installed on the main host.</div>':""}<div class="sum-r"><span>Servers</span><b>${n} of ${lim} used</b></div><div class="sum-r"><span>Price</span><b>Free</b></div>
    ${atLimit?`<div class="warn" style="margin:14px 0 0">You have reached your limit of ${lim} server${lim>1?"s":""}. Delete one to create another.</div>`:""}
    <button class="btn btn-p full" id="mk" style="margin-top:14px;padding:12px" ${atLimit||!o||!LOC||BUSY?"disabled":""}>${BUSY?'<span class="spin"></span> Creating…':"Create server"}</button></div>
   <div class="card"><h3>What you get</h3><p class="sub">Full root access, a persistent web terminal and power controls. Your login is shown as soon as the server is ready.</p></div></aside></div>`;
  icons(app);
  app.querySelectorAll("[data-loc]").forEach(b=>b.onclick=()=>{LOC=locs.find(x=>String(x.id)===b.dataset.loc);const prev=OS;fixOs();if(prev&&prev!==OS)toast("Switched to "+(ME.oses.find(x=>x.id===OS)||{}).name+" for this server type");render()});
  app.querySelectorAll("[data-os]").forEach(b=>b.onclick=()=>{OS=b.dataset.os;render()});
  app.querySelectorAll("[data-fam]").forEach(b=>b.onclick=()=>{FAM=b.dataset.fam;render()});
  const s=$("osq");s.oninput=e=>{Q=e.target.value;const p=e.target.selectionStart;render();const n2=$("osq");n2.focus();n2.setSelectionRange(p,p)};
  $("mk").onclick=()=>go({os:OS,nodeId:LOC.id,kind:LOC.kind})}
async function go(body){if(BUSY)return;BUSY=true;if(ME.autoProvision)render();
  try{const r=await api("/claim","POST",body);deploy(r.machine.id)}catch(e){BUSY=false;toast(e.message);if(ME.autoProvision)render()}}
function deploy(id){clearInterval(POLL);
  const draw=m=>{const pr=m.prog||{pct:0,steps:[]},n=pr.steps.length;
    if(m.status==="ready"){clearInterval(POLL);app.innerHTML=`<div class="deploy card fade"><span class="pill p-ok">Ready</span><h1 style="margin:12px 0 4px;font-size:28px;letter-spacing:-.03em">${osLogo(m,30)} Your server is online</h1><p class="sub">Save these details. Use them to sign in to the web terminal.</p>
      <div style="margin:16px 0"><div class="cred"><span>Server ID</span><b>${esc(m.publicId)}</b></div><div class="cred"><span>Password</span><b>${esc(m.password)}</b></div><div class="cred"><span>System</span><b>${esc(m.osName)}</b></div><div class="cred"><span>Location</span><b>${esc(m.node||"Primary")}</b></div></div>
      <div class="acts"><button class="btn btn-p" id="ot">Open terminal</button><button class="btn" id="cc">Copy login</button><a class="btn" href="dashboard.html">Go to dashboard</a></div></div>`;
      $("ot").onclick=()=>window.open("terminal.html?id="+m.publicId,"_blank");$("cc").onclick=()=>copy(`Server ID: ${m.publicId}\nPassword: ${m.password}`,"Login copied");return}
    if(m.status==="error"){clearInterval(POLL);app.innerHTML=`<div class="deploy card"><span class="pill p-bad">Failed</span><h2 style="margin:12px 0 6px">The server could not be created</h2><div class="err">${esc(m.error||"Provisioning failed.")}</div><div class="acts"><a class="btn btn-p" href="create.html">Try again</a><a class="btn" href="dashboard.html">Dashboard</a></div></div>`;return}
    if(app.querySelector(".live")){patchLive(app.querySelector(".live"),m);return}
    app.innerHTML=`<div class="deploy card"><span class="pill p-warn">Provisioning</span><p class="sub" style="margin-top:10px">${osLogo(m,22)} Deploying ${esc(m.osName)} on ${esc(m.node||"the primary host")}. You can leave this page; it keeps running.</p>${liveConsole(m,{title:"Deploying "+m.osName})}<div class="acts" style="margin-top:14px"><a class="btn" href="dashboard.html">Go to dashboard</a></div></div>`};
  const tick=async()=>{try{const m=(await api("/machines/mine")).machines.find(x=>x.id===id);if(m)draw(m)}catch(e){}};tick();POLL=setInterval(tick,1200)}
boot();
