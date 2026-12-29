const $=s=>document.querySelector(s),esc=s=>String(s??'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');
const cl=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)),f=(x,d=0,u='')=>x==null||!isFinite(x)?'No data':(x<0&&+x.toFixed(d)!=0?'−':'')+Math.abs(x).toFixed(d)+(u?' '+u:'');
const COL={Persistence:'#7f93ab',Ridge:'#f7b13c',Physics:'#a78bfa',CNN:'#2fd6ee',Hybrid:'#4f9dff'},ML=['Ridge','Physics','CNN','Hybrid'],ALL=['Persistence',...ML];
const TC={HIGH:'ok',MEDIUM:'warn',LOW:'bad',INVALID:'bad',NORMAL:'ok',LIMITED:'warn',PROTECTIVE:'bad',SAFETY:'bad',REVIEW:'warn',QUIET:'ok',MODERATE:'warn',ELEVATED:'bad'};
const MC={NORMAL:'#2fd18b',LIMITED:'#f7b13c',PROTECTIVE:'#ff5a5f'};
let S={},D=null,X=null,A={},LIVE=null,ST={training:'Starting',log:[]},TESTS=null,view='overview',cur='',hour=0,seq=0,ERR=[];
const G={run:!matchMedia('(prefers-reduced-motion:reduce)').matches,zoom:1,yaw:-.35,pit:.32,t:0,need:1,ok:null,lay:{wind:1,mag:1,aur:1,cld:1,orb:1}};
addEventListener('error',e=>ERR.push(e.message));addEventListener('unhandledrejection',e=>ERR.push(String(e.reason&&e.reason.message||e.reason)));
let off=0;
async function api(path,body){try{const r=await fetch('/api/'+path,body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:undefined),j=await r.json();if(!r.ok)throw Error(j&&j.error||r.status);if(off){off=0;$('#lost').hidden=true}return j}catch(e){if(e instanceof TypeError){off=1;$('#lost').hidden=false}throw e}}
/* ---------- charts ---------- */
let K={},kid=0;
const svg=(o,h=210)=>{const k='c'+kid++;K[k]=o;return`<svg data-c="${k}" height="${h}" role="img" aria-label="${esc(o.a||'Chart')}"></svg>`};
const nice=(a,b)=>{const r=(b-a)/4||1,p=10**Math.floor(Math.log10(r)),s=[1,2,2.5,5,10].find(q=>q*p>=r)*p,t=[];for(let v=Math.ceil(a/s)*s;v<=b+1e-9;v+=s)t.push(+v.toFixed(6));return t};
function draw(e){const o=K[e.dataset.c];if(!o)return;const W=e.clientWidth,H=+e.getAttribute('height');if(!W)return;const l=o.l??46,r=o.r??10,t=10,b=26,x=o.x,vals=o.s.flatMap(q=>q.d).concat(o.band?[...o.band.lo,...o.band.hi]:[],(o.m||[]).map(q=>q.y)).filter(v=>v!=null);
 if(!vals.length){e.innerHTML='<text x="46" y="40">No measurements in this period</text>';return}
 let a=o.min??Math.min(...vals),z=o.max??Math.max(...vals);const sp0=z-a||1;if(o.min==null)a-=sp0*.06;if(o.max==null)z+=sp0*.06;const X1=x[x.length-1],px=i=>l+(W-l-r)*(x[i]-x[0])/(X1-x[0]||1),py=v=>t+(H-t-b)*(z-v)/(z-a);
 const path=d=>{let s='',on=0;d.forEach((v,i)=>{if(v==null)on=0;else{s+=(on?'L':'M')+px(i).toFixed(1)+' '+py(v).toFixed(1);on=1}});return s};
 let h='';if(!o.noy)nice(a,z).forEach(v=>h+=`<line x1="${l}" x2="${W-r}" y1="${py(v)}" y2="${py(v)}" stroke="#12294a"/><text x="${l-7}" y="${py(v)+4}" text-anchor="end">${v<0?'−'+-v:v}</text>`);
 const xf=i=>o.lab?o.lab[i]:o.xf?o.xf(x[i]):x[i],need=o.lab?110:74,sp=X1-x[0],raw=sp/Math.max(1,Math.floor((W-l)/need)),st=(o.day?[24,48,72,96,120]:sp==24?[2,4,6,8,12,24]:[1,2,3,5,10,20,24,48,72]).find(q=>q>=raw)||sp||1;
 const pv=v=>l+(W-l-r)*(v-x[0])/(X1-x[0]||1);(o.ticks||[]).forEach(v=>{if(v>=x[0]&&v<=X1)h+=`<text x="${pv(v)}" y="${H-7}" text-anchor="middle">${esc(o.xf?o.xf(v):v)}</text>`});if(!o.ticks)x.forEach((v,j)=>{if(Math.abs(v/st-Math.round(v/st))<1e-6&&px(j)<W-r-24||(j==0&&x[0]%st&&(st-x[0]%st)*(W-l-r)/sp>need*.8))h+=`<text x="${px(j)}" y="${H-7}" text-anchor="${px(j)<l+20?'start':'middle'}">${esc(xf(j))}</text>`});
 if(o.band)h+=`<path d="${path(o.band.lo)}${o.band.hi.map((v,i)=>[v,i]).reverse().map(([v,i])=>'L'+px(i).toFixed(1)+' '+py(v).toFixed(1)).join('')}Z" fill="${o.band.c||'#4f9dff'}" opacity=".2"/>`;
 (o.m||[]).forEach(q=>h+=`<line x1="${l}" x2="${W-r}" y1="${py(q.y)}" y2="${py(q.y)}" stroke="${q.c||'#ff5a5f'}" stroke-dasharray="4 4"/><text x="${W-r}" y="${py(q.y)-5}" text-anchor="end" style="fill:${q.c||'#ff969a'}">${q.t}</text>`);
 o.s.forEach(q=>{if(q.dot)q.d.forEach((v,i)=>{if(v!=null)h+=`<circle cx="${px(i)}" cy="${py(v)}" r="4" fill="${q.c}"/>`});if(q.w!==0)h+=`<path d="${path(q.d)}" fill="none" stroke="${q.c}" stroke-width="${q.w||2}" stroke-linejoin="round" ${q.dash?'stroke-dasharray="5 4"':''}/>`});
 if(o.at!=null)h+=`<line x1="${px(o.at)}" x2="${px(o.at)}" y1="${t}" y2="${H-b}" stroke="#fff" opacity=".7"/>`;
 h+=`<line class="x" y1="${t}" y2="${H-b}" stroke="#9cc" opacity="0"/>`;e.innerHTML=h;
 e.onpointermove=ev=>{const u=x[0]+(ev.clientX-e.getBoundingClientRect().left-l)/(W-l-r)*(X1-x[0]);let i=0;x.forEach((q,j)=>{if(Math.abs(q-u)<Math.abs(x[i]-u))i=j});const n=e.querySelector('.x');n.setAttribute('x1',px(i));n.setAttribute('x2',px(i));n.setAttribute('opacity',.6);
  tip(ev,`<b>${esc(xf(i))}</b>`+o.s.map(q=>`<br><span style="color:${q.c}">${q.n}</span> ${o.vf?o.vf(q.d[i]):f(q.d[i],o.dp??1)}`).join('')+(o.band?`<br>Interval ${f(o.band.lo[i],0)} to ${f(o.band.hi[i],0)}`:''))};
 e.onpointerleave=()=>{$('#tip').style.opacity=0;e.querySelector('.x').setAttribute('opacity',0)}}
function tip(ev,h){const t=$('#tip');t.innerHTML=h;t.style.opacity=1;t.style.left=Math.max(4,Math.min(ev.clientX+14,innerWidth-t.offsetWidth-8))+'px';t.style.top=Math.max(8,ev.clientY-t.offsetHeight-10)+'px'}
const spark=(d,c,h=34)=>{d=(d||[]).filter(v=>v!=null);if(d.length<3)return'';const a=Math.min(...d),z=Math.max(...d);return`<svg viewBox="0 0 100 ${h}" preserveAspectRatio="none" height="${h}" aria-hidden="true"><path d="${d.map((v,i)=>(i?'L':'M')+(i/(d.length-1)*100).toFixed(1)+' '+(2+(h-4)*(z-v)/(z-a||1)).toFixed(1)).join('')}" fill="none" stroke="${c}" stroke-width="1.5" vector-effect="non-scaling-stroke"/></svg>`};
const key=a=>a.map(([n,c])=>`<span class="key"><i style="background:${c}"></i>${n}</span>`).join('');
const row=(a,b,c='')=>`<div class="row"><span>${a}</span><b class="${c}">${b}</b></div>`,tag=(t,c='')=>`<span class="tag ${c}">${t}</span>`,note=t=>`<p class="sm mut" style="margin-top:8px">${t}</p>`;
const bar=(l,v,m,t,c)=>`<div class="bar"><span>${l}</span><div><i style="width:${cl(v/m)*100}%;background:${c||'var(--blue)'}"></i></div><b>${t}</b></div>`;
const card=(h,b,x='',c='')=>`<div class="card ${c}"><div class="hd"><h2>${h}</h2>${x}</div>${b}</div>`;
const ttl=(h,p)=>`<div class="ttl"><div><h1>${h}</h1><p>${p}</p></div></div>`,pc=x=>x==null?'—':(100*x).toFixed(0)+'%',nn=(x,d)=>x==null?'—':x.toFixed(d);
const SRC=()=>X?X.real?tag('NASA OMNI measurements','ok'):tag('Synthetic data','warn'):'',xs=()=>X.w.obs.map((_,i)=>i),dl=()=>X.w.dates||X.w.obs.map((_,i)=>'Day '+Math.floor(i/24));
const wait=h=>ttl(h,'This page uses the trained models.')+`<div class="card"><h2>${ST.error?'Training failed':'Models are getting ready'}</h2><p class="mut" style="margin-top:6px">${esc(ST.error||ST.training)}</p><p style="margin-top:8px">The first start downloads NASA data and trains every model, which can take a few minutes. Later starts use the saved results. The rest of the dashboard already works.</p></div>`;
const live=()=>S.live&&LIVE&&LIVE.ok,INP=()=>live()?tag('NOAA live','ok'):tag('Simulated inputs','warn');
