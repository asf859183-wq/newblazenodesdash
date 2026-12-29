/* BlazeNodes fx: reveal, spotlight, count-up, live timers, landing effects */
(function(){
const RM=matchMedia("(prefers-reduced-motion: reduce)").matches;
document.body.classList.add("dark");
if(!document.querySelector(".aurora")){const a=document.createElement("div");a.className="aurora";a.innerHTML="<i></i><i></i><i></i>";document.body.prepend(a)}
/* spotlight that follows the cursor */
const SPOT=".card,.glass,.stat,.loc,.oc,.srv,.pnl,.nd";
document.addEventListener("mousemove",e=>{const t=e.target.closest&&e.target.closest(SPOT);if(!t)return;const r=t.getBoundingClientRect();t.style.setProperty("--mx",(e.clientX-r.left)+"px");t.style.setProperty("--my",(e.clientY-r.top)+"px");t.dataset.spot=1},{passive:true});
/* scroll reveal */
const io=new IntersectionObserver(es=>es.forEach(x=>{if(x.isIntersecting){x.target.classList.add("in");io.unobserve(x.target)}}),{threshold:.12,rootMargin:"0px 0px -40px 0px"});
function reveal(root){(root||document).querySelectorAll(".gfeat>*,.gsteps>*,.gsec,.gsub,.gplan,.gstrip,.oswrap,.qa,.lvdemo,.stats>.stat,.layout2>div>*,.side2>*,.hero-d,.top,.nodes>*,.grid>.card,.pool-big>*").forEach((el,i)=>{if(el.dataset.rv)return;el.dataset.rv=1;if(RM)return;el.classList.add("rv");const sib=[...el.parentNode.children].indexOf(el);el.style.transitionDelay=Math.min(sib,8)*70+"ms";io.observe(el)})}
/* count-up for big numbers */
function counts(root){(root||document).querySelectorAll(".stat b,.gstrip b,.pool-big .stat b").forEach(b=>{if(b.dataset.cu)return;const tn=[...b.childNodes].find(n=>n.nodeType===3&&/^\s*[\d.]+/.test(n.nodeValue));if(!tn)return;b.dataset.cu=1;if(RM)return;
  const m=tn.nodeValue.match(/^(\s*)([\d.]+)(.*)$/s);const end=parseFloat(m[2]),dec=(m[2].split(".")[1]||"").length;if(!isFinite(end)||end===0)return;const t0=performance.now(),D=900;
  const step=t=>{const k=Math.min(1,(t-t0)/D),e=1-Math.pow(1-k,3);tn.nodeValue=m[1]+(end*e).toFixed(dec)+m[3];if(k<1)requestAnimationFrame(step)};requestAnimationFrame(step)})}
/* live elapsed timers */
setInterval(()=>{document.querySelectorAll(".live[data-since]").forEach(el=>{const s=Date.now()/1000-(+el.dataset.since);const t=el.querySelector("[data-el]");if(t)t.textContent=mmss(s)})},500);
/* observe dynamic renders */
let q=null;new MutationObserver(()=>{if(q)return;q=requestAnimationFrame(()=>{q=null;reveal();counts()})}).observe(document.body,{childList:true,subtree:true});
reveal();counts();

/* scroll progress bar + sticky nav shrink */
const sp=document.createElement("div");sp.className="scrollbar";document.body.appendChild(sp);
addEventListener("scroll",()=>{const h=document.documentElement;sp.style.transform=`scaleX(${h.scrollTop/Math.max(1,h.scrollHeight-h.clientHeight)})`;const n=document.querySelector(".gnav");if(n)n.classList.toggle("sm",scrollY>40)},{passive:true});
/* cursor glow */
if(!RM&&matchMedia("(hover:hover)").matches){const g=document.createElement("div");g.className="cglow";document.body.appendChild(g);let gx=0,gy=0,tx=0,ty=0;addEventListener("mousemove",e=>{tx=e.clientX;ty=e.clientY},{passive:true});(function f(){gx+=(tx-gx)*.12;gy+=(ty-gy)*.12;g.style.transform=`translate(${gx-250}px,${gy-250}px)`;requestAnimationFrame(f)})()}
/* magnetic primary buttons */
if(!RM)document.addEventListener("mousemove",e=>{document.querySelectorAll(".btn-xl:hover,.btn-p:hover").forEach(b=>{const r=b.getBoundingClientRect(),x=(e.clientX-r.left-r.width/2)/r.width,y=(e.clientY-r.top-r.height/2)/r.height;b.style.transform=`translate(${x*6}px,${y*5}px)`})},{passive:true});
document.addEventListener("mouseout",e=>{const b=e.target.closest&&e.target.closest(".btn-p,.btn-xl");if(b)b.style.transform=""});
/* click ripple */
document.addEventListener("click",e=>{const b=e.target.closest&&e.target.closest(".btn");if(!b||RM)return;const r=b.getBoundingClientRect(),s=document.createElement("span");s.className="rip";s.style.left=(e.clientX-r.left)+"px";s.style.top=(e.clientY-r.top)+"px";b.appendChild(s);setTimeout(()=>s.remove(),700)});
/* word-by-word headline rise */
document.querySelectorAll(".ghero h1,.auth-l h2").forEach(h=>{if(RM)return;let i=0;const walk=n=>{[...n.childNodes].forEach(c=>{if(c.nodeType===3){const f=document.createDocumentFragment();c.nodeValue.split(/(\s+)/).forEach(w=>{if(!w.trim()){f.appendChild(document.createTextNode(w));return}const s=document.createElement("span");s.className="wd";s.style.animationDelay=(i++*70+120)+"ms";s.textContent=w;f.appendChild(s)});c.replaceWith(f)}else if(c.nodeType===1&&c.tagName!=="BR")walk(c)})};walk(h)});
/* gold dust particles in the hero */
const hero=document.querySelector(".ghero");if(hero&&!RM){const cv=document.createElement("canvas");cv.className="dust";document.body.prepend(cv);const x=cv.getContext("2d");let W,H,P=[];const rs=()=>{W=cv.width=innerWidth;H=cv.height=innerHeight;P=Array.from({length:Math.min(70,Math.round(W/22))},()=>({x:Math.random()*W,y:Math.random()*H,r:Math.random()*1.6+.3,v:Math.random()*.35+.08,a:Math.random()*.5+.15,d:Math.random()*6.28}))};rs();addEventListener("resize",rs);
  (function f(){x.clearRect(0,0,W,H);P.forEach(p=>{p.y-=p.v;p.x+=Math.sin(p.d+=.01)*.25;if(p.y<-5){p.y=H+5;p.x=Math.random()*W}x.beginPath();x.fillStyle=`rgba(245,217,138,${p.a})`;x.shadowColor="rgba(229,187,82,.8)";x.shadowBlur=8;x.arc(p.x,p.y,p.r,0,6.28);x.fill()});requestAnimationFrame(f)})()}

/* ---------- landing page effects ---------- */
if(document.querySelector(".ghero")){
  /* marquee of operating systems */
  const mo=()=>{const l=document.querySelector(".oslist");if(!l||l.dataset.mq||!l.children.length)return;l.dataset.mq=1;const inner=l.innerHTML;l.innerHTML=`<div class="mq-track">${inner}${inner}</div>`;l.classList.add("mq")};
  new MutationObserver(mo).observe(document.body,{childList:true,subtree:true});mo();
  /* typed terminal in the hero mock */
  const T=document.querySelector(".gm-t"),bar=document.querySelector(".gm-p .meter i"),pt=document.querySelector(".gm-p small span:last-child");
  if(T){const script=[["$ blaze create --os ubuntu-26.04 --node frankfurt","c"],["› Allocating 2 vCPU · 2 GB RAM · 10 GB disk","m"],["› Downloading Ubuntu 26.04 image 100%","m"],["› Creating the virtual disk","m"],["› Booting the operating system…","m"],["› Configuring SSH and your password","m"],["✓ Server online · BN-A1B2C3","ok"]];
    const run=async()=>{for(;;){T.innerHTML="";if(bar)bar.style.width="0%";for(let i=0;i<script.length;i++){const [txt,cls]=script[i];const p=document.createElement("p");p.className=cls;T.appendChild(p);
      for(let k=0;k<=txt.length;k++){p.textContent=txt.slice(0,k);await new Promise(r=>setTimeout(r,cls==="c"?32:12))}
      if(bar)bar.style.width=Math.round((i+1)/script.length*100)+"%";if(pt)pt.textContent=Math.round(18+(i+1)/script.length*40)+"s";await new Promise(r=>setTimeout(r,i===script.length-1?3200:380))}}};
    if(!RM)run()}
  /* parallax tilt on hero mock */
  const mock=document.querySelector(".gmock");if(mock&&!RM)document.addEventListener("mousemove",e=>{const x=(e.clientX/innerWidth-.5)*2,y=(e.clientY/innerHeight-.5)*2;mock.style.transform=`perspective(1200px) rotateY(${x*5}deg) rotateX(${-y*4}deg) rotate(-1deg)`},{passive:true});
  /* live provisioning demo */
  const demo=document.getElementById("lvdemo");if(demo){
    const msgs=[[2,"Queued…"],[5,"Preparing Ubuntu 26.04 image…"],[22,"Downloading Ubuntu 26.04 image: 38%"],[45,"Downloading Ubuntu 26.04 image: 100%"],[50,"Creating the virtual disk…"],[55,"Writing cloud-init configuration…"],[60,"Starting the virtual machine…"],[62,"Booting the operating system…"],[90,"Finishing first-boot setup (cloud-init)…"],[100,"Server is ready"]];
    let k=0,t0=Math.floor(Date.now()/1000);const mk=()=>({id:"demo",claimedAt:t0,prog:{pct:msgs[k][0],steps:msgs.slice(0,k+1).map((x,i)=>({t:t0+i*3,m:x[1]}))}});
    demo.innerHTML=liveConsole(mk(),{title:"Deploying Ubuntu 26.04 on Frankfurt"});const el=demo.firstElementChild;el.dataset.since=Date.now()/1000;
    setInterval(()=>{k++;if(k>=msgs.length){k=0;t0=Math.floor(Date.now()/1000);el.dataset.since=Date.now()/1000;el.querySelector("[data-log]").innerHTML="";el.dataset.n=0}patchLive(el,mk())},1500)}
}
})();
