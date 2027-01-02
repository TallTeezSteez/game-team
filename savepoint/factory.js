// Home and individual games use the same filtered board and one shared studio layout.
const Factory=(()=>{
 const icon='<svg width="22" height="20" viewBox="0 0 22 20" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M8 14h6l3 3c2 2 4 0 4-2l-2-9q-1-3-4-3H7Q4 3 3 6l-2 9c0 2 2 4 4 2Z"/><path d="M5 9h6M8 6v6m6-2h2m0-3h2"/></svg>';
 const labels={open:'Building',sent:'To check',hold:'On hold'},signals={open:'#76dfba',sent:'#ffca82',hold:'#b6b2d2'};
 const uniforms=['#70ebcd','#ffb87b','#c9a2ff','#7cc6ff','#ff93b8','#ffe171','#99dd87','#f99978','#b9acfe','#6ee3fb'];
 const number=i=>String(i+1).padStart(2,'0');
 const meaningful=s=>s&&!/^(?:[-–—.?]+|n\/a|none|unassigned|tbd)$/i.test(s.trim())?s.trim():'';
 // A desk stands for one assignment. Keep its identity across updates, including a change of state.
 function assignments(projects){
  const buckets={open:[],sent:[],hold:[]};
  for(const p of projects){
   if(p.kind!=='Games')continue;
   for(const [i,job] of ((p.board||p.bench)?.jobs||[]).entries()){
    const state=p.board?.paused?'hold':job.state;
    buckets[state]?.push({p,job,state,key:JSON.stringify([p.id,job.id??i])})
   }
  }
  return Object.values(buckets).flat()
 }
 const capacity=10;
 function desks(list,selected){
  const team=list.slice(0,capacity);
  if(selected&&!team.includes(selected))team[capacity-1]=selected;
  return team
 }
 // Revisit the whole room each round. A long backlog should never strand the tour at desk ten.
 function nextDesk(list,selected,state){
  const index=list.indexOf(selected);
  if(index>=capacity-1){
   state.queued=list[index+1]?.key;
   return list[0]
  }
  if(index===capacity-2&&list.length>capacity){
   const queued=list.findIndex(w=>w.key===state.queued);
   if(queued>=capacity-1)return list[queued]
  }
  return list[index+1]||list[0]
 }
 const reduced=()=>matchMedia('(prefers-reduced-motion: reduce)').matches;
 function studio(jobs,state,game){
  const tabs=Object.entries({all:'All',...labels,open:'Active jobs'}).map(([kind,label])=>{
   const n=kind==='all'?jobs.length:jobs.filter(w=>w.state===kind).length;
   return `<button id="status-${kind}" data-factory="filter" data-kind="${kind}" aria-pressed="${kind===state.filter}" style="--signal:${signals[kind]||'#fff'}">${label} <b>${n}</b></button>`
  }).join('');
  return `<div class="studio">
   <div class="studio-bar">${game&&agents(game)?`<b class="state">${agents(game)}</b>`:''}<div class="studio-tabs" role="group" aria-label="Filter jobs">${tabs}</div>
    <button id="studio-motion" class="btn" data-factory="motion">${state.paused?'Play':'Pause'} animation</button></div>
   <div class="studio-grid">
    <div class="studio-view"><div class="studio-room"><canvas id="studio-scene" width="480" height="286" aria-hidden="true"></canvas><div id="studio-desks"></div></div>
     <div class="studio-detail" id="studio-detail"></div></div>
    <div class="studio-side"><div class="studio-head"><b>Assignments</b><button id="studio-cycle" class="btn" data-factory="cycle"></button></div>
     <div id="studio-list" role="group" aria-label="Assignments"></div></div>
   </div>
   <p class="studio-note">One desk per job${jobs.length>capacity?', up to ten on screen. Pick any assignment to bring it into view':'. Select a desk to follow its work'}. ${S.checked&&Number.isFinite(Date.parse(S.checked))?'Last sync · '+e(when(S.checked)):'Waiting for a sync'}.</p>
  </div>`
 }
 function stateFor(key){
  const state=(open.studios??={})[key]??={filter:'all',paused:reduced(),auto:!reduced(),time:0,age:0};
  return state
 }
 function home(){
  const games=S.projects.filter(p=>p.kind==='Games');
  if(!games.length)return '';
  const jobs=assignments(games),state=stateFor('home'),expanded=!!state.expanded;
  const active=jobs.filter(w=>w.state==='open').length,review=jobs.filter(w=>w.state==='sent').length;
  const reports=games.filter(p=>agents(p)),total=reports.reduce((n,p)=>n+p.agents,0);
  const crew=reports.length?`<b class="state">${count(total,'active subagent')}</b> · `:'';
  return `<section class="studio-home">
   <button id="studio-toggle" data-factory="toggle" aria-expanded="${expanded}" aria-controls="studio-body"><canvas id="studio-peek" width="480" height="286" aria-hidden="true"></canvas>${icon} Game Factory <span>${crew}${count(active,'active job')} · ${review} to check</span><i aria-hidden="true"></i></button>
   <div id="studio-body" ${expanded?'':'hidden'}>${expanded?studio(jobs,state):''}</div></section>`
 }
 function page(p){
  return `<section class="studio-game"><div class="studio-title">
   <button class="btn" id="factory-back" data-factory="back">‹ Back to game</button><h1>${e(p.name)}</h1><span>${icon} Game Factory</span></div>
   ${p.problems?.board||p.problems?.repo?'<p class="dim">Showing the last available update.</p>':''}
   ${studio(assignments([p]),stateFor('game:'+p.id),p)}</section>`
 }
 function detail(w){
  const {p,job:j,state}=w;
  const info=(label,s)=>meaningful(s)?`<p><b>${label}</b> ${e(s)}</p>`:'';
  const work=S.stream?null:j.assignment;
  const links=S.stream?'':j.pull?out(T3+encodeURI(p.repo)+'/'+j.pull,'T3 Code','out')+out(GH+encodeURI(p.repo)+'/pull/'+j.pull,'GitHub','out'):
   (j.chat?out(j.chat,'T3 Code','out'):p.lead?out(p.lead,'Lead’s chat','out'):'')+(p.repo?out(GH+encodeURI(p.repo)+((j.issue||p.issue)?'/issues/'+(j.issue||p.issue):''),'GitHub','out'):'');
  return `<div class="studio-meta"><strong style="color:${signals[state]}">${labels[state]}</strong> · ${e(p.name)}${meaningful(work?.worker)?' · '+e(work.worker):''}</div>
   <h3>${e(j.title)}</h3>${info('Update',work?.status)}${info('Next',work?.next)}
   ${links||at==='today'?`<div class="studio-links">${at==='today'?`<button class="btn" data-go="${e(p.id)}">Open game</button>`:''}${links}</div>`:''}`
 }
 // A still of the room behind the closed bar on Home.
 let still;
 function peek(){
  const canvas=$('#studio-peek');if(!canvas)return;
  if(!still){still=document.createElement('canvas');still.width=480;still.height=286;workshop(still)(Array.from({length:capacity},(_,i)=>({state:i%3?'open':'sent'})),-1,1)}
  canvas.getContext('2d').drawImage(still,0,0)
 }
 let frame=0,observer,action,remember;
 function stop(){
  cancelAnimationFrame(frame);observer?.disconnect();remember?.();observer=action=remember=null
 }
 function mount(p){
  const state=stateFor(p?'game:'+p.id:'home'),canvas=$('#studio-scene');
  const filter=state.filter,jobs=assignments(p?[p]:S.projects),list=jobs.filter(w=>filter==='all'||w.state===filter);
  const rows=$('#studio-list'),targets=$('#studio-desks'),card=$('#studio-detail'),cycle=$('#studio-cycle');
  const paint=workshop(canvas);
  let selected=list.find(w=>w.key===state.selected)||list[0],team=[],visible=false,previous=0;
  const headline=w=>w.p.name+' · '+labels[w.state]+' · '+w.job.title;
  const empty=jobs.length?'No jobs in this group.':'No assignments yet.';
  const buttons=list.map((w,i)=>`<button id="job-${i}" data-factory="job" data-index="${i}" title="${e(headline(w))}">
   <i></i><span><small><b style="color:${signals[w.state]}">${labels[w.state]}</b> · ${e(w.p.name)}</small>${e(w.job.title)}</span></button>`);
  rows.innerHTML=buttons.join('')||`<p>${empty}</p>`;
  const seat=w=>team.indexOf(w);
  const updateCycle=()=>{
   cycle.disabled=list.length<2;
   cycle.setAttribute('aria-pressed',String(state.auto&&list.length>1));
   cycle.textContent=state.auto&&list.length>1?'Stop tour':'Tour jobs'
  };
  function select(w,reveal=true){
   selected=w;state.selected=w?.key;
   const next=desks(list,w);
   if(next.some((x,i)=>x!==team[i])){
    team=next;
    const focused=targets.contains(document.activeElement)&&document.activeElement.id;
    targets.innerHTML=team.map((a,i)=>`<button id="desk-${i}" data-factory="desk" data-index="${i}" title="${e(headline(a))}" aria-label="Desk ${number(i)} · ${e(headline(a))}" style="--accent:${uniforms[i]}"><b>${number(i)}</b></button>`).join('');
    if(focused)document.getElementById(focused)?.focus({preventScroll:true});
    list.forEach((a,i)=>{
     const n=seat(a),badge=rows.children[i].firstElementChild;
     badge.textContent=n<0?'→':number(n);badge.style.color=uniforms[n]||'#9698ac'
    })
   }
   for(const group of [targets,rows]){
    group.querySelector('[aria-pressed=true]')?.setAttribute('aria-pressed','false');
    group.children[group===targets?seat(w):list.indexOf(w)]?.setAttribute('aria-pressed','true')
   }
   card.innerHTML=w?detail(w):`<h3>${empty}</h3>${p?.history?.length?`<p>Last completed · ${e(p.history[0][0])}</p>`:''}`;
   if(w&&reveal){
    const row=rows.children[list.indexOf(w)];
    if(row.offsetTop<rows.scrollTop||row.offsetTop+row.offsetHeight>rows.scrollTop+rows.clientHeight)rows.scrollTop=row.offsetTop-rows.clientHeight/3
   }
   updateCycle();paint(team,seat(w),state.time)
  }
  function tick(now){
   if(!canvas.isConnected)return;
   if(now-previous>=1000/16){
    const dt=Math.min(150,now-previous)/1000;previous=now;
    if(!state.paused)state.time+=dt;
    if(state.auto&&list.length>1&&!rows.matches(':focus-within')&&!card.matches(':focus-within')&&!targets.matches(':focus-within')){
     state.age+=dt;
     if(state.age>=10){state.age=0;select(nextDesk(list,selected,state))}
    }
    if(!state.paused)paint(team,seat(selected),state.time)
   }
   frame=requestAnimationFrame(tick)
  }
  function animate(){
   cancelAnimationFrame(frame);
   if(visible&&(!state.paused||state.auto&&list.length>1)){previous=performance.now();frame=requestAnimationFrame(tick)}
  }
  action=d=>{
   if(d.factory==='filter'){
    state.filter=d.kind;state.age=0;state.scroll=0;state.queued=null;state.selected=null;draw()
   }else if(d.factory==='motion'){
    state.paused=!state.paused;$('#studio-motion').textContent=state.paused?'Play animation':'Pause animation';
    animate()
   }else if(d.factory==='cycle'){
    state.auto=!state.auto;state.age=0;updateCycle();animate()
   }else if(d.factory==='job'||d.factory==='desk'){
    state.auto=false;state.age=0;select((d.factory==='job'?list:team)[+d.index]);animate()
   }
  };
  select(selected,false);
  rows.scrollTop=state.scroll||0;
  remember=()=>{if(filter===state.filter)state.scroll=rows.scrollTop};
  observer=new IntersectionObserver((entries,source)=>{if(observer===source){visible=entries[0].isIntersecting;animate()}});
  observer.observe(canvas)
 }

 function sprite(c,w,x,y,t,pose,dir){
  const i=w.i%6,color=w.color,dark='#111328',skin=['#ffc592','#ba735c','#ffdbb8','#d59769','#985944','#f4b689'][i];
  const hair=['#293154','#522e42','#835671','#364065','#402d48','#a14f3b'][i];
  const bob=Math.sin(t*3+i)>0?1:0;
  c.save();c.translate(Math.round(x),Math.round(y));c.scale(dir,1);
  const r=(x,y,w,h,k)=>{c.fillStyle=k;c.fillRect(x,y,w,h)};
  for(const s of [-1,1]){
   const a=s*3-1;
   r(a,-8,5,7,dark);r(a+1,-7,3,5,'#545378');r(a,-3,7,3,dark);r(a+1,-2,5,1,'#cdd6ee')
  }
  c.translate(0,-bob-7);
  r(-5,-9,11,9,dark);r(-4,-8,9,6,'#545378');r(-7,-15,14,10,dark);r(-6,-14,11,8,color);r(-6,-10,3,4,'#0004');r(-3,-8,8,2,'#0004');
  r(-10,-14,5,9,dark);r(-9,-13,3,6,'#626489');r(-9,-13,3,2,color);
  r(-9,-26,18,10,dark);r(-7,-28,14,14,dark);r(-6,-25,14,9,skin);r(-4,-17,10,2,skin);
  r(-8,-26,14,4,hair);r(-6,-27,11,2,hair);r(-8,-24,6,7,hair);r(-3,-24,5,3,hair);
  r(2,-22,2,Math.sin(t*2.7+3*i)>.97?1:3,dark);r(7,-22,1,2,dark);r(5,-18,2,1,'#c96d60');
  if(i%3===1){
   r(-10,-27,18,4,dark);r(-7,-30,13,5,dark);r(-9,-26,20,2,color);r(-6,-29,11,3,color);r(-5,-29,5,1,'#fff8')
  }else{
   r(-6,-29,10,2,dark);r(-5,-28,8,2,color);r(-8,-27,3,7,color);
   if(i%3===2){r(-10,-31,7,6,dark);r(-9,-30,5,4,hair)}
  }
  r(-9,-23,7,7,dark);r(-8,-22,5,5,color);r(-7,-21,3,3,'#41466a');
  const hand=pose==='type'?4+Math.round(2*Math.sin(15*t)):0;
  r(-3+hand,-13,6,7,dark);r(-2+hand,-12,4,5,color);r(-1+hand,-9,4,3,skin);
  if(pose==='check'){r(4,-14,8,10,dark);r(5,-13,6,8,'#b1f3e1');r(6,-11,4,1,'#438eaa');r(6,-9,3,1,'#438eaa')}
  c.restore()
 }

 // The room is a single wood floor. Paint the windows, furnishings and desks once.
 function workshop(canvas){
  const backing=document.createElement('canvas');backing.width=480;backing.height=286;
  let c=backing.getContext('2d');
  const ink='#15152d',shade='#282543',metal='#525475',mint='#6bf7dc',warm='#ffd58f';
  function r(x,y,w,h,color){c.fillStyle=color;c.fillRect(Math.round(x),Math.round(y),w,h)}
  function grad(x,y,w,h,a,b){
   const g=c.createLinearGradient(x,y,x,y+h);g.addColorStop(0,a);g.addColorStop(1,b);r(x,y,w,h,g)
  }
  function glow(x,y,radius,color){
   const g=c.createRadialGradient(x,y,0,x,y,radius);g.addColorStop(0,color);g.addColorStop(1,'transparent');
   r(x-radius,y-radius,2*radius,2*radius,g)
  }
  function box(x,y,w,h,k){
   r(x,y,w,h,ink);r(x+1,y+1,w-2,h-2,k);r(x+1,y+1,w-2,1,'#ffffff40');r(x+1,y+h-3,w-2,2,'#08092044')
  }
  let seed=971;
  const rng=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296);
  function plant(x,y){
   for(let i=-2;i<=2;i++){
    const h=10+Math.round(rng()*12);
    r(x+i*2,y-h,2,h-6,'#306564');r(x+i*3-1,y-h,4,6,i%2?'#54ae90':'#8ddf9b');r(x+i*3,y-h-2,2,3,'#a8e4a0')
   }
   box(x-5,y-9,11,9,'#ad5e58');r(x-6,y-9,13,2,'#efaf86')
  }
  function mug(x,y,k){
   r(x+5,y-5,3,4,k);r(x+5,y-4,2,2,ink);r(x,y-6,6,6,k);r(x+1,y-5,4,1,'#592e42');r(x+1,y-3,1,2,'#fff8')
  }
  // Brick loft, city at dusk and a bank of high windows.
  grad(0,0,480,110,'#292245','#664050');
  for(let y=0;y<104;y+=7)for(let x=y%2?-8:0;x<480;x+=16)r(x,y,15,6,rng()<.5?'#7d4f641f':'#160d272d');
  box(112,3,256,85,ink);grad(116,6,248,78,'#474485','#ff9890');
  glow(283,53,77,'#ff824ebb');
  for(let y=-17;y<=17;y++){const dx=Math.round(Math.sqrt(290-y*y));r(283-dx,49+y,2*dx,1,'#ffe5a6')}
  for(let i=0;i<24;i++)r(121+rng()*207,20+rng()*37,4+rng()*29,1,'#ffcad546');
  const lights=[];
  for(let i=0;i<2;i++)for(let x=116;x<363;){
   const w=Math.min(364-x,8+Math.floor(rng()*16)),y=38+i*16+Math.floor(rng()*19);
   r(x,y,w,83-y,i?'#262745':'#594878');
   if(w>9){r(x+2,y-3,w-6,4,i?'#262745':'#594878');r(x+4,y-7,1,6,shade)}
   for(let j=2;j<w-2;j+=4)for(let k=y+4;k<81;k+=5)if(rng()<.5){
    r(x+j,k,2,2,rng()<.55?'#f7a375':'#9187c6');if(rng()<.2)lights.push([x+j,k])
   }
   x+=w+1
  }
  for(let x=114;x<=364;x+=50){r(x,5,4,80,ink);r(x+4,5,1,80,'#f9b4a366')}
  r(113,26,254,3,ink);box(109,83,262,6,'#694459');plant(131,84);plant(345,84);
  // Neon gamepad, cubbies of cartridges and a concept wall.
  glow(58,41,52,'#be5ad64a');box(15,20,83,37,'#282344');
  for(const x of [37,66]){
   for(let i=0;i<4;i++){r(x-i,32+i*3,2,4,mint);r(x+13+i,32+i*3,2,4,mint)}
   r(x-2,44,8,2,mint);r(x+10,44,8,2,mint)
  }
  r(38,30,41,2,mint);r(42,42,35,2,mint);r(51,32,15,10,'#282344');
  r(42,34,2,7,warm);r(39,37,8,2,warm);r(69,38,3,3,'#ff96b7');r(73,34,3,3,warm);
  glow(58,37,30,'#50e8ff30');
  box(12,65,86,38,'#362d49');
  for(let k=0;k<2;k++){
   for(let x=16;x<93;x+=6){const h=6+Math.round(rng()*7);
    r(x,81+k*16-h,5,h,['#b35960','#8293b4','#f3b66e','#5f99a5','#b282ad'][Math.floor(rng()*5)]);r(x,82+k*16-h,4,1,'#fff8')}
   r(13,81+k*16,84,3,'#825659')
  }
  plant(24,65);
  box(383,22,82,46,'#956054');
  for(let i=0;i<3;i++){
   const x=389+i*24,y=27+i%2*4;
   r(x,y,20,27,'#ffdfac');grad(x+1,y+1,18,18,['#885088','#416c98','#ae5161'][i],'#ffbd76');
   r(x+11,y+4,5,5,'#fff197');for(let j=1;j<19;j++){const h=Math.round(5+4*Math.sin(.4*j+i));r(x+j,y+21-h,1,h,'#454165')}
   r(x+3,y+23,11,1,'#b57169');r(x+9,y,2,2,'#e3484e')
  }
  // Coffee machine and stacked towers.
  box(385,80,79,24,'#50394e');box(390,61,21,21,metal);r(395,65,12,14,ink);r(397,66,8,3,'#bf6855');mug(397,79,'#f3d7ae');
  for(const x of [420,432,444]){box(x,71,12,26,metal);r(x+3,76,6,14,shade);r(x+4,91,3,2,mint)}
  plant(460,91);
  for(const x of [0,104,370,472])box(x,0,8,108,'#41324c');
  for(let i=0;i<480;i+=2)r(i,4+12*Math.abs(Math.sin(i*.026)),2,2,ink);
  for(let x=10;x<480;x+=20){const y=6+12*Math.abs(Math.sin(x*.026));r(x,y,3,4,warm);glow(x,y+2,8,'#ffbd6966')}
  r(0,0,480,5,ink);r(0,101,480,7,ink);
  for(let y=108;y<286;y+=9){
   r(0,y,480,9,shade);
   for(let x=(y%2?-32:0);x<480;x+=64){
    r(x,y,63,8,rng()>.5?'#674856':'#604451');r(x,y,63,1,'#ac6a6066');
    for(let i=0;i<4;i++)r(x+rng()*47,y+1+rng()*6,4+rng()*12,1,'#30162633')
   }
  }
  // One pool of light per shared table, with the chairs pulled up on the right.
  const points=uniforms.map((_,i)=>[48+96*(i%5),i<5?164:252]);
  for(const [i,[x,y]] of points.entries()){
   glow(x,y-30,68,'#ffb07b38');
   r(x-43,y-4,86,12,'#21193285');r(x-40,y+8,80,2,'#271c3566');
   for(const k of [-35,31])box(x+k,y-19,6,24,'#564055');
   box(x-31,y-19,16,22,metal);r(x-28,y-15,10,13,ink);r(x-26,y-13,6,2,'#8186a9');r(x-26,y-5,2,1,mint);
   for(let j=0;j<16;j++)r(x-6+j,y-19+Math.round(13*Math.sin(j*.2)),2,2,ink);
   box(x-42,y-26,84,9,'#ac6651');r(x-40,y-25,80,3,'#ecaa79');
   r(x-17,y-34,4,9,ink);r(x-23,y-27,16,2,ink);
   box(x-36,y-57,42,25,metal);r(x-34,y-55,38,21,ink);
   r(x-7,y-26,19,2,shade);r(x-6,y-26,15,1,'#d8baca');
   if(i%3===1)plant(x+33,y-26);else mug(x+29,y-26,i%2?'#94dccc':'#ffc396');
   r(x+15,y-10,4,12,ink);r(x+7,y+1,20,2,ink);r(x+7,y+2,4,3,ink);r(x+24,y+2,4,3,ink);
   box(x+7,y-14,23,6,'#393b59');box(x+25,y-32,7,20,metal)
  }
  c=canvas.getContext('2d');
  function monitor(x,y,i,t,color){
   glow(x+16,y+10,35,color+'45');r(x,y,36,19,'#17253c');r(x,y,36,3,'#44506b');
   r(x+1,y+1,2,1,'#fb9399');r(x+4,y+1,2,1,warm);
   if(i%5===0){
    grad(x,y+3,36,13,'#6960ba','#f99194');r(x+25,y+5,5,5,warm);r(x,y+15,36,4,'#36656a');r(x,y+14,36,2,'#88da92');
    const u=Math.floor(t*8)%30,v=Math.round(Math.abs(Math.sin(t*2))*5);r(x+u,y+10-v,4,4,ink);r(x+u,y+9-v,5,2,'#fff7be')
   }else if(i%5===1){
    for(let j=0;j<6;j++)r(x+3+j%3*3,y+5+j*2,3+(j*7+Math.floor(t*4))%18,1,j%2?mint:'#df9aea')
   }else if(i%5===2){
    for(let j=0;j<15;j++){const h=Math.round(2+9*Math.abs(Math.sin(t*4+j*.55)));r(x+3+j*2,y+17-h,1,h,j%3?color:warm)}
   }else if(i%5===3){
    for(let j=0;j<6;j++)r(x+2,y+5+2*j,3,2,uniforms[j]);
    for(let j=0;j<5;j++){const w=[2,4,6,5,3][j];r(x+19-w,y+6+j*2,w*2,2,color)}
    r(x+16,y+10,2,2,ink);r(x+21,y+10,2,2,ink);r(x+24+Math.sin(t*2)*4,y+6+Math.cos(t)*3,2,3,'white')
   }else{
    for(let j=0;j<4;j++)r(x+1,y+6+j*3,34,1,'#56637c');
    for(let j=0;j<5;j++)r(x+5+j*6,y+4,1,14,'#56637c');
    r(x+8,y+8,18,6,color);r(x+13,y+5,6,3,warm);r(x+16+Math.sin(t)*6,y+10,3,3,ink)
   }
  }
  // A work-in-progress game, code, mixer, sprite sheet and level editor.
  return (team,selected,time)=>{
   c.drawImage(backing,0,0);
   for(const [x,y] of lights)if(Math.sin(time*.8+x)>.3)r(x,y,2,2,'#ffe4aa');
   for(let n=0;n<3;n++)r(398+Math.sin(time*3+n),71-((time*5+n*3)%9),2,2,'#fff7');
   points.forEach(([x,y],i)=>{
    const w=team[i];if(!w)return;
    const work=w.state==='open',review=w.state==='sent',t=time+i*1.71;
    const color=uniforms[i],light=signals[w.state];
    if(i===selected){glow(x,y-28,53,color+'44');r(x-38,y+6,76,2,color)}
    monitor(x-33,y-54,i,work?t:0,light);
    r(x-39,y-21,13,2,light);
    const px=x+16+Math.round(Math.sin(t*3)),py=y-6;
    sprite(c,{i,color},px,py,t,review?'check':work?'type':'idle',-1);
    if(work){
     for(let j=0;j<2;j++){
      const hand=py-18+Math.round(Math.sin(t*15+j*3));
      r(px-11+j*5,hand,8,4,ink);r(px-10+j*5,hand+1,8,2,color);r(px-13+j*5,hand,4,3,'#ffca97')
     }
    }
    box(x+21,y-23,10,13,'#434163');r(x+23,y-21,6,2,color)
   })
  }
 }

 return {icon,meaningful,page,home,assignments,desks,nextDesk,detail,mount,peek,stop,click:d=>action?.(d)}
})();
