let ME=null,MS=[],view="servers",pollT=null,KIND="kvm",OS="ubuntu22",NODE=null;
const modal=(h,w)=>{$("mbody").classList.toggle("wide",!!w);$("mbody").innerHTML=`<button class="x" onclick="closeM()">×</button>`+h;$("modal").classList.remove("hidden");icons($("mbody"))};
const closeM=()=>$("modal").classList.add("hidden");$("modal").onclick=e=>{if(e.target.id==="modal")closeM()};
$("out").onclick=async()=>{await api("/logout","POST");location.href="index.html"};
document.querySelectorAll("[data-v]").forEach(b=>b.onclick=()=>{if(b.dataset.v==="terminal")return window.open("terminal.html","_blank");view=b.dataset.v;$("crumb").textContent=view==="account"?"Account":"My servers";
  document.querySelectorAll("[data-v]").forEach(x=>x.classList.toggle("on",x===b));render()});
async function boot(){await loadBrand("Dashboard");try{ME=await api("/me")}catch(e){}
  if(!ME||!ME.user)return location.href="auth.html?next=dashboard.html";$("me").textContent=ME.user.email;$("avn").textContent=ME.user.email.split("@")[0];$("avi").textContent=ME.user.email[0].toUpperCase();$("adm").classList.toggle("hidden",!ME.user.isAdmin);icons();await load()}
const EVENTS=[],PREV={};
function ev(t,cls){EVENTS.unshift({t:Date.now()/1000,m:t,c:cls||""});EVENTS.length=Math.min(EVENTS.length,30)}
function track(){MS.forEach(m=>{const p=PREV[m.id],n=(m.prog&&m.prog.steps)||[];
  if(!p)ev(`${m.publicId} · ${m.status==="provisioning"?"provisioning started on "+(m.node||"the primary host"):"loaded"}`,m.status==="provisioning"?"live":"");
  else{if(m.status==="provisioning"&&n.length>p.n){n.slice(p.n).forEach(s=>ev(`${m.publicId} · ${s.m}`,"live"))}
   if(p.status==="provisioning"&&m.status==="ready")ev(`${m.publicId} is online`,"ok");
   if(p.status!=="error"&&m.status==="error")ev(`${m.publicId} failed: ${m.error||"error"}`,"bad");
   if(p.power!==m.power&&m.status==="ready")ev(`${m.publicId} power: ${m.power||"on"}`,"")}
  PREV[m.id]={status:m.status,power:m.power,n:n.length}});
  Object.keys(PREV).forEach(k=>{if(!MS.find(m=>String(m.id)===k))delete PREV[k]})}
function drawFeed(){const f=$("feed");if(!f)return;f.innerHTML=EVENTS.length?EVENTS.slice(0,10).map(e=>`<div class="fe ${e.c}"><time>${clk(e.t)}</time><span>${esc(e.m)}</span></div>`).join(""):'<div class="fe"><time>--:--:--</time><span>Waiting for activity…</span></div>'}
if(!EVENTS.length)ev("Connected to the platform");
async function load(){clearTimeout(pollT);try{MS=(await api("/machines/mine")).machines}catch(e){MS=[]}
  MS.forEach(m=>m.powerError&&toast(m.powerError));track();
  const sig=MS.map(m=>m.id+"|"+m.status+"|"+(m.power||"")+"|"+(m.node||"")).join(",");
  const busy=MS.some(m=>m.status==="provisioning"||m.power==="starting"||m.power==="stopping");
  if(window._sig===sig&&view==="servers"&&document.querySelector(".live")){MS.forEach(m=>{const el=document.querySelector(`.live[data-id="${m.id}"]`);if(el&&m.status==="provisioning")patchLive(el,m)});drawFeed();if(busy)pollT=setTimeout(load,1200);return}
  window._sig=sig;
  const f=document.activeElement,keep=f&&f.id==="sq"?[f.selectionStart,f.selectionEnd]:null;
  render();if(keep){const s=$("sq");if(s){s.focus();try{s.setSelectionRange(...keep)}catch(e){}}}drawFeed();
  if(busy)pollT=setTimeout(load,1200)}
const kindName=m=>m.virt==="lxc"?"LXC container":m.virt==="manual"?"Dedicated":"KVM virtual machine";
const hms=t=>new Date(t*1000).toLocaleTimeString([], {hour12:false});
const pwPill=m=>{const p=m.power||"on";return p==="off"?'<span class="pill p-bad">Stopped</span>':p==="starting"?'<span class="pill p-warn">Starting…</span>':p==="stopping"?'<span class="pill p-warn">Stopping…</span>':'<span class="pill p-ok">Online</span>'};
const canPower=m=>m.kind==="kvm"||m.kind==="node"||m.kind==="peer";
function pwBtns(m){if(!canPower(m))return"";const p=m.power||"on";
  if(p==="off")return `<button class="btn btn-sm btn-p" data-pwr="${m.id}|start">⏻ Power on</button>`;
  if(p==="on")return `<button class="btn btn-sm" data-pwr="${m.id}|restart">↻ Restart</button><button class="btn btn-sm btn-d" data-pwr="${m.id}|stop">⏻ Shut down</button>`;
  return `<button class="btn btn-sm" disabled>${p==="starting"?"Starting…":"Stopping…"}</button>`}
function card(m){
  const sp=`<div class="specs"><div><small><span data-icon="cpu"></span>CPU</small><b>${m.vcpus} vCPU</b></div><div><small><span data-icon="ram"></span>RAM</small><b>${fmtRam(m.ramMb)}</b></div><div><small><span data-icon="disk"></span>Disk</small><b>${m.diskGb} GB</b></div></div>`;
  const st=m.status==="provisioning"?'<span class="pill p-warn">Provisioning</span>':m.status==="error"?'<span class="pill p-bad">Failed</span>':pwPill(m);
  const head=`<div class="srv-h"><div class="srv-os">${osLogo(m,40)}<div><div class="srv-n">${esc(m.name)}</div><div class="srv-i">${esc(m.publicId||"")} · ${esc(m.osName)}</div></div></div><div style="text-align:right;display:grid;gap:6px;justify-items:end">${st}<span class="pill np">${kindName(m)}</span>${m.node?`<span class="sub" style="font-size:11px">${esc(m.node)}</span>`:""}</div></div>`;
  if(m.status==="provisioning")return `<div class="card srv">${head}${sp}${liveConsole(m,{title:"Deploying "+m.osName+(m.node?" on "+m.node:"")})}</div>`
  if(m.status==="error")return `<div class="card srv">${head}<div class="err" style="margin:0">${esc(m.error||"Provisioning failed.")}</div><div class="acts"><button class="btn btn-sm btn-d" data-del="${m.id}">Remove</button></div></div>`;
  if(m.windows){const on2=(m.power||"on")==="on";return `<div class="card srv">${head}${sp}
   <div class="term-mini"><span class="g">RDP</span> ${esc(m.ip)}:${m.port}<br><span class="g">USER</span> ${esc(m.user||"Administrator")} &nbsp; <span class="g">PASS</span> <span data-pw="${m.id}">••••••••••••</span></div>
   <div class="acts"><button class="btn btn-p btn-sm" data-rdp="${m.id}" ${on2?"":"disabled"}><span data-icon="dl"></span>Download .rdp</button><button class="btn btn-sm" data-show="${m.id}"><span data-icon="eye"></span>Show</button><button class="btn btn-sm" data-cp="${m.id}"><span data-icon="copy"></span>Copy login</button></div>
   <div class="acts">${pwBtns(m)}<button class="btn btn-sm btn-d" data-del="${m.id}">Destroy</button></div><div class="rdp-note">Windows can take several minutes to finish first boot. Connect with any Remote Desktop client.</div></div>`}
  const ssh=m.ssh?`ssh ${m.port&&m.port!==22?"-p "+m.port+" ":""}${m.user}@${m.ip}`:null,on=(m.power||"on")==="on";
  return `<div class="card srv">${head}${sp}
   <div class="term-mini"><span class="g">ID</span> ${esc(m.publicId)} &nbsp; <span class="g">PASS</span> <span data-pw="${m.id}">••••••••••••</span>${ssh?`<br><span class="g">$</span> ${esc(ssh)}`:""}</div>
   <div class="acts"><button class="btn btn-p btn-sm" data-term="${m.publicId}" ${on?"":"disabled"}><span data-icon="term"></span>Open terminal</button><button class="btn btn-sm" data-ext="${m.id}"><span data-icon="term"></span>My terminal</button><button class="btn btn-sm" data-show="${m.id}"><span data-icon="eye"></span>Show</button>
   <button class="btn btn-sm" data-cp="${m.id}"><span data-icon="copy"></span>Copy login</button></div>
   <div class="acts">${pwBtns(m)}${m.kind!=="manual"?`<button class="btn btn-sm btn-d" data-del="${m.id}">Destroy</button>`:""}</div></div>`}
function render(){const v=$("view");const lim=ME.limit,n=MS.length;
  if(view==="account"){v.innerHTML=`<div class="top"><div><h1>Account</h1><p class="sub">Your profile and plan.</p></div></div><div class="card" style="max-width:520px"><div class="cred"><span>Email</span><b>${esc(ME.user.email)}</b></div><div class="cred"><span>Server limit</span><b>${lim}</b></div><div class="cred"><span>Servers in use</span><b>${n}</b></div><div class="cred"><span>Free plan</span><b>${ME.specs.vcpus} vCPU · ${ME.specs.ramGb} GB · ${ME.specs.diskGb} GB</b></div></div>`;return}
  const ready=MS.filter(m=>m.status==="ready"&&(m.power||"on")==="on").length,cpu=MS.reduce((a,m)=>a+m.vcpus,0),ram=MS.reduce((a,m)=>a+m.ramMb,0),dk=MS.reduce((a,m)=>a+m.diskGb,0);
  const q=(window.Q||"").toLowerCase(),F=window.FILTER||"all",L=window.LAYOUT||"cards";
  const hr=new Date().getHours(),greet=hr<12?"Good morning":hr<18?"Good afternoon":"Good evening",nm=ME.user.email.split("@")[0];
  const canNew=!(n>=lim||(!ME.autoProvision&&!ME.available));
  v.innerHTML=`<section class="hero-d fade"><div class="orb"><i></i><i></i><i></i></div><div><span class="pill np" style="background:rgba(155,246,80,.12);color:var(--lime);border-color:#2c5a2f">${ME.demo?"Demo mode":"All systems operational"}</span>
    <h2>${greet}, ${esc(nm)}</h2><p>Spin up a server, pick your OS and node, and jump straight into a persistent terminal.</p>
    <div class="acts" style="margin-top:18px"><button class="btn btn-p" id="newBtn" ${canNew?"":"disabled"}><span data-icon="plus"></span>${ME.autoProvision?"Create server":"Claim a server"}</button><button class="btn" style="background:#1f2938;color:#fff;border-color:#2c3a50" id="openT"><span data-icon="term"></span>Open terminal</button></div></div>
    <div class="plan-chip"><small>FREE PLAN</small><div class="specs2"><div><b>${ME.specs.vcpus}</b><span>vCPU</span></div><div><b>${ME.specs.ramGb}</b><span>GB RAM</span></div><div><b>${ME.specs.diskGb}</b><span>GB disk</span></div></div></div></section>
   <div class="stats fade">
    <div class="stat"><i class="si" data-icon="server"></i><span>Servers online</span><b>${ready}<em>/${n}</em></b><div class="meter"><i style="width:${lim?Math.min(100,n/lim*100):0}%"></i></div><small>${n} of ${lim} slots used</small></div>
    <div class="stat"><i class="si" data-icon="cpu"></i><span>Total vCPU</span><b>${cpu}</b><small>cores allocated</small></div>
    <div class="stat"><i class="si" data-icon="ram"></i><span>Total RAM</span><b>${fmtRam(ram)}</b><small>memory allocated</small></div>
    <div class="stat"><i class="si" data-icon="disk"></i><span>Total disk</span><b>${dk}<em> GB</em></b><small>storage allocated</small></div></div>
   <div class="layout2"><div><div class="toolbar"><input id="sq" placeholder="Search servers by name, ID or OS…" value="${esc(window.Q||"")}">
     <div class="chips">${[["all","All"],["ready","Online"],["provisioning","Provisioning"],["error","Failed"]].map(([k,t])=>`<button class="chip ${F===k?"on":""}" data-f="${k}">${t}</button>`).join("")}</div>
     <div class="seg"><button class="${L==="cards"?"on":""}" data-l="cards" title="Cards"><span data-icon="grid"></span></button><button class="${L==="table"?"on":""}" data-l="table" title="Table"><span data-icon="server"></span></button></div></div>
     <div id="list"></div></div>
    <aside class="side2"><div class="card fade"><h3>Live activity<span class="lv-dot"></span></h3><div class="feed" id="feed"></div></div><div class="card fade"><h3>Getting started</h3><p class="sub" style="margin-bottom:10px">Three steps to your first deploy.</p>
      <div class="ck ${n?"done":""}"><i></i><div><b>Create a server</b><small>Pick an OS and a node.</small></div></div>
      <div class="ck ${ready?"done":""}"><i></i><div><b>Wait until it is online</b><small>Usually 1–2 minutes.</small></div></div>
      <div class="ck"><i></i><div><b>Open the terminal</b><small>Use your server ID and password.</small></div></div></div>
     <div class="card fade"><h3>Platform capacity</h3><p class="sub" style="margin-bottom:12px">Combined from ${ME.pool.panels} panel${ME.pool.panels>1?"s":""} and ${ME.pool.nodes} node${ME.pool.nodes===1?"":"s"}.</p><div class="pool">${poolRow("RAM",ME.pool.ramUsedMb/1024,ME.pool.ramMb/1024,v=>fmtGb(v))}${poolRow("Disk",ME.pool.diskUsedGb,ME.pool.diskGb,fmtGb)}</div>
      <div class="cred"><span>CPU cores</span><b>${ME.pool.cpus}</b></div><div class="cred"><span>Locations</span><b>${ME.nodes.length}</b></div><div class="cred"><span>Operating systems</span><b>${ME.oses.length}</b></div></div>
     <div class="card fade"><h3>Use your own terminal</h3><p class="sub">Connect from any terminal app with <span class="mono">bnterm.py</span>. Open any server's “My terminal” button for the command.</p></div></aside></div>`;
  const drawList=()=>{const qq=(window.Q||"").toLowerCase(),ff=window.FILTER||"all",ll=window.LAYOUT||"cards";
    const items=MS.filter(m=>(ff==="all"||m.status===ff)&&(!qq||[m.name,m.publicId,m.osName,m.node||""].join(" ").toLowerCase().includes(qq)));
    $("list").innerHTML=!items.length?`<div class="card empty"><b>${n?"No servers match":"No servers yet"}</b>${n?"Try a different search or filter.":"Create your first free server in one click."}</div>`
     :ll==="table"?`<div class="tw"><table><thead><tr><th>Server</th><th>OS</th><th>Specs</th><th>Node</th><th>Status</th><th></th></tr></thead><tbody>${items.map(m=>`<tr><td><b>${esc(m.name)}</b><small class="mono">${esc(m.publicId)}</small></td><td><div style="display:flex;gap:8px;align-items:center">${osLogo(m,22)}${esc(m.osName)}</div></td><td>${m.vcpus}c · ${fmtRam(m.ramMb)} · ${m.diskGb}G</td><td>${esc(m.node||"Main host")}</td><td>${m.status==="ready"?pwPill(m):m.status==="error"?'<span class="pill p-bad">Failed</span>':'<span class="pill p-warn">Provisioning</span>'}</td>
       <td><div class="acts">${m.status==="ready"?`<button class="btn btn-sm btn-p" data-term="${m.publicId}" ${(m.power||"on")==="on"?"":"disabled"}>Terminal</button>${canPower(m)?pwBtns(m):""}<button class="btn btn-sm" data-ext="${m.id}">My terminal</button>`:""}${m.kind!=="manual"&&m.status!=="provisioning"?`<button class="btn btn-sm btn-d" data-del="${m.id}">Delete</button>`:""}</div></td></tr>`).join("")}</tbody></table></div>`
     :`<div class="grid g1">${items.map(card).join("")}</div>`;icons($("list"));bindList()};
  const bindList=()=>{const v=$("list");
  v.querySelectorAll("[data-term]").forEach(b=>b.onclick=()=>window.open("terminal.html?id="+b.dataset.term,"_blank"));
  v.querySelectorAll("[data-ext]").forEach(b=>b.onclick=()=>{const m=MS.find(x=>String(x.id)===b.dataset.ext),P=location.origin;
    modal(`<h3>Open in your own terminal</h3><p>Use any terminal app on Linux, macOS or WSL. The session stays alive 24/7 — if you disconnect, just reconnect and carry on where you left off.</p>
    <div class="lbl">1 · Download once</div><div class="ext"><i>$</i> curl -O ${esc(P)}/bnterm.py</div>
    <div class="lbl">2 · Connect</div><div class="ext"><i>$</i> python3 bnterm.py ${esc(P)} ${esc(m.publicId)}</div>
    <p class="sub" style="margin-top:10px">Password: <b class="mono">${esc(m.password)}</b> · press Ctrl+\\ to detach.</p>
    ${m.ssh?`<div class="lbl">Or plain SSH</div><div class="ext"><i>$</i> ssh ${m.port&&m.port!==22?"-p "+m.port+" ":""}${esc(m.user)}@${esc(m.ip)}</div>`:""}
    <button class="btn btn-p full" style="margin-top:14px" id="cx">Copy connect command</button>`,1);
    $("cx").onclick=()=>copy(`curl -O ${P}/bnterm.py && python3 bnterm.py ${P} ${m.publicId}`,"Command copied")});
  v.querySelectorAll("[data-rdp]").forEach(b=>b.onclick=()=>{const m=MS.find(x=>String(x.id)===b.dataset.rdp);const t=`full address:s:${m.ip}:${m.port}\r\nusername:s:${m.user||"Administrator"}\r\nprompt for credentials:i:1\r\nscreen mode id:i:2\r\nauthentication level:i:0\r\n`;const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([t],{type:"application/x-rdp"}));a.download=m.publicId+".rdp";a.click();toast("RDP file downloaded. Password: use Show / Copy login")});
  v.querySelectorAll("[data-show]").forEach(b=>b.onclick=()=>{const m=MS.find(x=>String(x.id)===b.dataset.show),e=v.querySelector(`[data-pw="${m.id}"]`);e.textContent=e.textContent.includes("•")?m.password:"••••••••••••"});
  v.querySelectorAll("[data-cp]").forEach(b=>b.onclick=()=>{const m=MS.find(x=>String(x.id)===b.dataset.cp);copy(`Server ID: ${m.publicId}\nPassword: ${m.password}`+(m.windows?`\nRDP: ${m.ip}:${m.port}\nUser: ${m.user}`:"")+(m.ssh?`\nSSH: ssh ${m.port&&m.port!==22?"-p "+m.port+" ":""}${m.user}@${m.ip}`:""),"Login copied")});
  v.querySelectorAll("[data-pwr]").forEach(b=>b.onclick=async()=>{const[i,a]=b.dataset.pwr.split("|");if(a==="stop"&&!confirm("Shut this server down? Running programs will be stopped."))return;
    b.disabled=true;try{await api(`/machines/${i}/power`,"POST",{action:a});toast(a==="stop"?"Shutting down…":a==="start"?"Powering on…":"Restarting…");load()}catch(e){toast(e.message);b.disabled=false}});
  v.querySelectorAll("[data-del]").forEach(b=>b.onclick=async()=>{if(!confirm("Destroy this server? All its data will be deleted."))return;try{await api("/machines/"+b.dataset.del,"DELETE");toast("Server destroyed");load()}catch(e){toast(e.message)}})};
  if(window._rd)v.classList.add("nofade");window._rd=true;icons(v);$("newBtn").onclick=openCreate;$("openT").onclick=()=>window.open("terminal.html","_blank");
  $("sq").oninput=e=>{window.Q=e.target.value;drawList()};
  v.querySelectorAll("[data-f]").forEach(b=>b.onclick=()=>{window.FILTER=b.dataset.f;render()});v.querySelectorAll("[data-l]").forEach(b=>b.onclick=()=>{window.LAYOUT=b.dataset.l;render()});drawList()}

function openCreate(){if(!ME.autoProvision)return doClaim();location.href="create.html"}
async function doClaim(body){const b=$("go");if(b)b.disabled=true;try{const r=await api("/claim","POST",body||{});closeM();ME=await api("/me");await load();
  if(r.machine.status==="ready")showCred(r.machine);else toast("Provisioning your server…")}catch(e){toast(e.message);if(b)b.disabled=false}}
function showCred(m){modal(`<h3>${osLogo(m,28)} Your server is ready</h3><p>Use these details to sign in to the web terminal.</p><div class="cred"><span>Server ID</span><b>${esc(m.publicId)}</b></div><div class="cred"><span>Password</span><b>${esc(m.password)}</b></div><br><button class="btn btn-p full" id="cc">Copy login</button>`);
  $("cc").onclick=()=>copy(`Server ID: ${m.publicId}\nPassword: ${m.password}`)}
boot();