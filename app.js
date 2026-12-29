let ME=null;
async function refresh(){try{ME=await api("/me")}catch(e){ME={user:null}}nav()}
function nav(){const u=ME.user;$("navRight").innerHTML=u?`<a class="btn btn-p" href="dashboard.html">Dashboard</a>`+(u.isAdmin?`<a class="btn" href="admin.html">Admin</a>`:""):`<a class="btn" href="auth.html?mode=signin">Sign in</a><a class="btn btn-p" href="auth.html?mode=signup">Get started</a>`;
  document.querySelectorAll("[data-start]").forEach(b=>b.onclick=()=>location.href=u?"create.html":"auth.html?mode=signup&next=create.html");
  document.querySelectorAll("[data-signin]").forEach(b=>b.onclick=()=>location.href="auth.html?mode=signin")}
document.querySelectorAll(".qa button").forEach(b=>b.onclick=()=>b.parentElement.classList.toggle("open"));
icons();loadBrand().then(b=>{$("osl").innerHTML=(b.oses||[]).map(o=>`<div class="o glass">${osLogo(o,28)}${esc(o.name)}</div>`).join("");icons();$("tag").textContent=b.tagline||$("tag").textContent;
  document.querySelectorAll(".pc").forEach(e=>e.textContent=b.specs.vcpus);document.querySelectorAll(".pr").forEach(e=>e.textContent=b.specs.ramGb+" GB");document.querySelectorAll(".pd").forEach(e=>e.textContent=b.specs.diskGb+" GB")});refresh();
