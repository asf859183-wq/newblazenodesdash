let mode=new URLSearchParams(location.search).get("mode")==="signup"?"signup":"signin";
const NEXT=safeNext(new URLSearchParams(location.search).get("next"));
const EM=/^[^@\s]+@[^@\s]+\.[^@\s]+$/;
function score(p){let s=0;if(p.length>=8)s++;if(p.length>=12)s++;if(/[A-Z]/.test(p)&&/[a-z]/.test(p))s++;if(/\d/.test(p)&&/[^A-Za-z0-9]/.test(p))s++;return p?Math.max(1,s):0}
function setMode(m){mode=m;const up=m==="signup";
  $("tIn").classList.toggle("on",!up);$("tUp").classList.toggle("on",up);
  $("ttl").textContent=up?"Create your account":"Welcome back";$("sb").textContent=up?"Get the keys to your own server in under a minute.":"Sign in to manage your servers.";
  $("go").textContent=up?"Create account":"Sign in";$("pw").autocomplete=up?"new-password":"current-password";
  $("cfW").classList.toggle("hidden",!up);$("str").classList.toggle("hidden",!up);$("er").classList.add("hidden");
  ["emH","pwH","cfH"].forEach(i=>{$(i).textContent="";$(i).className="hint"});[$("em"),$("pw"),$("cf")].forEach(x=>x.classList.remove("bad"));
  if(up)$("pwH").textContent=PWHINT;
  history.replaceState(null,"","auth.html?mode="+m+(NEXT!=="dashboard.html"?"&next="+encodeURIComponent(NEXT):""))}
function bad(id,hid,msg){$(id).classList.add("bad");$(hid).textContent=msg;$(hid).className="hint bad"}
const PWHINT="Use at least 8 characters. A mix of letters, numbers and symbols is stronger.";
function clear(id,hid){$(id).classList.remove("bad");$(hid).className="hint";$(hid).textContent=hid==="pwH"&&mode==="signup"?PWHINT:""}
function validate(){let ok=true;const e=$("em").value.trim(),p=$("pw").value;
  clear("em","emH");clear("pw","pwH");clear("cf","cfH");
  if(!EM.test(e)){bad("em","emH","Enter a valid email address.");ok=false}
  if(!p){bad("pw","pwH","Enter your password.");ok=false}
  else if(mode==="signup"&&p.length<8){bad("pw","pwH","Password must be at least 8 characters.");ok=false}
  if(mode==="signup"&&p!==$("cf").value){bad("cf","cfH","Passwords do not match.");ok=false}
  return ok}
$("tIn").onclick=()=>setMode("signin");$("tUp").onclick=()=>setMode("signup");
$("eye").onclick=()=>{const t=$("pw").type==="password";$("pw").type=t?"text":"password";$("cf").type=t?"text":"password";$("eye").textContent=t?"Hide":"Show"};
$("pw").oninput=()=>{if(mode==="signup")$("str").className="str s"+score($("pw").value)};
$("f").onsubmit=async ev=>{ev.preventDefault();$("er").classList.add("hidden");if(!validate())return;
  const b=$("go"),old=b.textContent;b.disabled=true;b.innerHTML='<span class="spin"></span> Please wait…';
  try{await api(mode==="signup"?"/signup":"/login","POST",{email:$("em").value.trim(),password:$("pw").value});location.href=NEXT}
  catch(x){$("er").textContent=x.message;$("er").classList.remove("hidden");b.disabled=false;b.textContent=old}};
(async()=>{icons();const br=await loadBrand("Sign in");if(br.tagline)$("tag").textContent=br.tagline;
  try{const me=await api("/me");if(me.user)return location.replace(NEXT);
    if(me.needsSetup)$("setup").innerHTML='No administrator yet? <a href="admin.html" style="color:var(--acc);font-weight:600">Set up the panel</a>.'}catch(e){}
  setMode(mode);$("em").focus()})();
