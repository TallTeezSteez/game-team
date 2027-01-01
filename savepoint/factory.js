// A toy factory floor driven by the same filtered snapshot as the workbench.
// No background connections. One character per known thread, otherwise one per job.
const Factory=(()=>{
 const icon='<svg width="20" height="20" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true"><path fill-rule="evenodd" d="M1 18V3h4v7l6-4v4l7-4v12H1Zm3-5v2h2v-2H4Zm5 0v2h2v-2H9Zm5 0v2h2v-2h-2Z"/></svg>';
 const labels={open:'Building',sent:'To check',hold:'On hold'},signals={open:'#7ce7c3',sent:'#ffd08c',hold:'#c0b7dc'};
 const uniforms=['#70ebcd','#ffb87b','#c9a2ff','#7cc6ff','#ff93b8','#ffe171'];
 const number=i=>String(i+1).padStart(2,'0');
 const meaningful=s=>s&&!/^(?:[-–—.?]+|n\/a|none|unassigned|tbd)$/i.test(s.trim())?s.trim():'';
 function crew(p,stream,byJob=false){
  const groups=new Map(),jobs=(p.board||p.bench)?.jobs||[];
  for(const [index,job] of jobs.entries()){
   const worker=stream?'':meaningful(job.assignment?.worker);
   const key=(!byJob&&((!stream&&job.chat)||worker.toLowerCase()))||'job:'+(job.id??index);
   if(!groups.has(key))groups.set(key,{key,name:worker,jobs:[]});
   groups.get(key).jobs.push({...job,state:p.board?.paused?'hold':job.state});
  }
  const rank=j=>['open','sent','hold'].indexOf(j.state);
  const people=[...groups.values()];
  for(const person of people)person.jobs.sort((a,b)=>rank(a)-rank(b));
  people.sort((a,b)=>rank(a.jobs[0])-rank(b.jobs[0]));
  return people.map((x,i)=>({...x,i,name:x.name||'Station '+number(i),color:uniforms[i%6],state:x.jobs[0].state}));
 }
 function page(p){
  const jobs=(p.board||p.bench)?.jobs||[],paused=p.board?.paused;
  const checked=S.checked&&Number.isFinite(Date.parse(S.checked))?when(S.checked):'No sync yet';
  const source=p.board?'Board':'GitHub';
  const counts=Object.keys(labels).map(k=>`<span><b style="color:${signals[k]}">${jobs.filter(j=>(paused?'hold':j.state)===k).length}</b>${labels[k]}</span>`).join('');
  return `<section class="factory">
   <nav><button class="btn" id="factory-back" data-factory="back">‹ Back to ${open.towerBack?'Home factory':'game'}</button><button id="factory-motion" class="btn" data-factory="motion"></button></nav>
   <div class="mill-top"><div><div class="mill-kicker">${icon} Game Factory</div><h1>${e(p.name)}</h1></div><div class="mill-counts" aria-label="Job counts">${counts}</div></div>
   <div class="mill-layout"><div class="mill-machine-wrap"><div class="mill-machine">
    <div class="mill-stage"><canvas id="factory-floor" width="512" height="294" aria-hidden="true"></canvas><div id="mill-workers"></div></div>
    <div class="mill-tools" id="mill-tools"></div></div>
    <div class="mill-roster" id="mill-roster"></div></div>
    <div class="mill-card" id="mill-card" aria-live="polite" tabindex="-1"></div></div>
   <p class="mill-note">${p.problems?.board||p.problems?.repo?'Last available snapshot · ':''}${source} sync · ${e(checked)}. The crew illustrates assigned work. Movement is playful, not a live activity log.${S.stream?' Thread names and links are hidden on stream.':''}</p>
  </section>`
 }
 function order(p,j){
  const assignment=S.stream?null:j.assignment;
  const info=(title,text)=>meaningful(text)?`<strong>${title}</strong><p>${e(text)}</p>`:'';
  const links=S.stream?'':j.pull?out(T3+encodeURI(p.repo)+'/'+j.pull,'T3 Code','out')+out(GH+encodeURI(p.repo)+'/pull/'+j.pull,'GitHub','out'):
   (j.chat?out(j.chat,'T3 Code','out'):p.lead?out(p.lead,'Lead’s chat','out'):'')+(p.repo?out(GH+encodeURI(p.repo)+((j.issue||p.issue)?'/issues/'+(j.issue||p.issue):''),'GitHub','out'):'');
  return `<div class="mill-order"><span class="mill-state" style="--signal:${signals[j.state]}">${labels[j.state]}</span>
   <h3>${e(j.title)}</h3>${info('Where it stands',assignment?.status)}${info('Next step',assignment?.next)}
   ${links?`<div class="mill-links">${links}</div>`:''}</div>`
 }
 let frame=0,action,observer,startTower;
 const stop=()=>{cancelAnimationFrame(frame);observer?.disconnect();observer=null;action=startTower=null};
 // Keep the station numbers and grouping used when entering a game's factory.
 function roster(p,stream,mode){
  const threads=crew(p,stream),shared=threads.some(w=>w.jobs.length>1);
  const byJob=shared&&(mode??threads.length===1);
  return {threads,shared,byJob,all:byJob?crew(p,stream,true):threads}
 }
 function levels(projects,stream,review){
  const rows=[];
  for(const p of projects){
   if(p.kind!=='Games'||p.board?.paused)continue;
   const {all,byJob}=roster(p,stream);
   for(let i=0;i<all.length;i+=6){
    const people=all.slice(i,i+6).filter(w=>w.state==='open'||(review&&w.state==='sent'));
    if(people.length)rows.push({p,byJob,people,floor:i/6})
   }
  }
  return rows
 }
 function home(){
  if(!S.projects.some(p=>p.kind==='Games'))return '';
  const state=open.tower??={},expanded=!!state.expanded;
  let rows=levels(S.projects,S.stream,state.review);
  // Let a quiet shift show finished work, unless the viewer chose active only.
  if(!rows.length&&state.review==null)rows=levels(S.projects,S.stream,true);
  const quiet=rows.length>0&&rows.every(row=>row.people[0].state==='sent');
  const review=state.review??quiet;
  const games=new Set(rows.map(row=>row.p.id)).size;
  const summary=games?count(games,'game')+' · '+count(rows.length,'floor')+(quiet?' to check':''):'Off shift';
  const level=({p,people,floor},i)=>{
   const jobs=people.flatMap(w=>w.jobs),active=jobs.filter(j=>j.state==='open').length;
   const reviews=review&&jobs.filter(j=>j.state==='sent').length;
   const status=[active&&active+' building',reviews&&reviews+' to check'].filter(Boolean).join(' · ');
   return `<div class="tower-level">
    <button class="tower-sign" data-factory="visit" data-row="${i}" id="level-${i}"><small>Floor ${number(floor)} ↗</small><b>${e(p.name)}</b><span>${status}</span></button>
    <div class="tower-stage"><canvas width="688" height="106" aria-hidden="true"></canvas>${people.map((w,j)=>{
     const title=e(p.name+' · '+w.name+' · '+w.jobs[0].title);
     return `<button class="mill-worker" id="station-${i}-${j}" data-factory="visit" data-row="${i}" data-station="${j}" title="${title}" aria-label="Inspect ${title}"></button>`
    }).join('')}</div></div>`
  };
  if(expanded)startTower=()=>animateTower(rows,state);
  if(expanded)action=d=>{
   if(d.factory==='visit'){
    const row=rows[d.row],person=row.people[d.station??0];
    open.towerBack={y:scrollY,id:d.station==null?'level-'+d.row:`station-${d.row}-${d.station}`};
    open.mill={game:row.p.id,selected:person.key,byJob:row.byJob,paused:state.paused};
    open.factory=at=row.p.id;draw(true);$('#factory-back').focus({preventScroll:true})
   }else if(d.factory==='review'){state.review=!review;draw()}
   else if(d.factory==='motion'){state.paused=!state.paused;draw()}
  };
  state.paused??=matchMedia('(prefers-reduced-motion: reduce)').matches;
  return `<section class="tower">
   <button id="tower-toggle" data-factory="tower" aria-expanded="${expanded}" aria-controls="tower-building">${icon} Game Factory <span>${summary}</span><i aria-hidden="true"></i></button>
   <div id="tower-building" ${expanded?'':'hidden'}>${expanded?`
    <div class="tower-tools"><button class="btn" id="tower-review" data-factory="review" aria-pressed="${review}">Include jobs to check</button>
    ${rows.length?`<button class="btn" id="tower-motion" data-factory="motion">${state.paused?'Play':'Pause'} animation</button>`:''}</div>
    ${rows.length?`<canvas id="tower-roof" width="512" height="62" aria-hidden="true"></canvas>${rows.map(level).join('')}`:''}
    <div class="tower-bottom"><span>${rows.length?'Pick a worker or floor to inspect assignments. Animation follows the board.':'No active game floors. New assignments appear here after sync.'}</span><button class="btn" data-factory="tower">Collapse ↑</button></div>`:''}</div></section>`
 }
 // One shared workshop and clock for the whole building. The lift travels
 // through a continuous shaft, even when only a few floors are visible.
 function animateTower(rows,state){
  const roof=$('#tower-roof');
  if(!roof)return;
  const source=document.createElement('canvas');source.width=512;source.height=294;
  const render=workshop(source,'Game Factory',true),visible=new Set();
  render([],null,0,0);roof.getContext('2d').drawImage(source,0,0);
  const stages=[...document.querySelectorAll('.tower-stage')];
  function paint(i){
   const stage=stages[i],c=stage.firstElementChild.getContext('2d'),t=state.time||0;
   const places=render(rows[i].people,null,t+i*2.7,0);
   for(let k=0;k<2;k++)c.drawImage(source,0,63+k*111,322,106,k*322,0,322,106);
   places.forEach(([x,y],j)=>{
    const b=stage.children[j+1],half=j<3?0:1;
    b.style.left=(x+half*322)/688*100+'%';b.style.top=(y-63-half*111)/106*100+'%'
   });
   const rect=(x,y,w,h,color)=>{c.fillStyle=color;c.fillRect(x,y,w,h)};
   rect(644,0,44,106,'#111429');
   for(const x of [648,681]){
    rect(x,0,3,106,'#55587c');rect(x+5,0,1,106,'#373954');
    for(let y=0;y<106;y+=53)rect(x,y+7,3,5,'#91eed7')
   }
   const distance=rows.length*106-49;
   const y=Math.round((.5-.5*Math.cos(t*48/distance))*distance)+6-i*106;
   rect(664,0,3,Math.max(0,y),'#85708f');
   rect(650,y,32,36,'#764452');rect(653,y+4,26,28,'#292544');
   rect(650,y,32,3,'#ffbf70');rect(650,y+33,32,3,'#ffbf70');
   crate(c,660,y+32,'#ffc686');crate(c,672,y+32,'#7ce7c3');crate(c,666,y+21,'#c9a2ff')
  }
  let last=performance.now();
  function tick(now){
   if(now-last>=1000/15){
    state.time=(state.time||0)+Math.min(now-last,150)/1000;last=now;visible.forEach(paint)
   }
   frame=requestAnimationFrame(tick)
  }
  observer=new IntersectionObserver((entries,sourceObserver)=>{
   if(sourceObserver!==observer)return;
   for(const entry of entries){
    const i=stages.indexOf(entry.target);
    if(entry.isIntersecting){visible.add(i);paint(i)}else visible.delete(i)
   }
   cancelAnimationFrame(frame);
   if(!state.paused&&visible.size)frame=requestAnimationFrame(tick)
  },{rootMargin:'200px'});
  stages.forEach(stage=>observer.observe(stage))
 }
 function mount(p,focus){
  const floor=$('#factory-floor'),reduced=matchMedia('(prefers-reduced-motion: reduce)');
  const state=open.mill??={};
  if(state.game!==p.id){state.game=p.id;state.selected=null;state.byJob=null}
  const {threads,shared,byJob,all}=roster(p,S.stream,state.byJob);
  let selected=all.find(x=>x.key===state.selected)||all[0],start=0,elapsed=state.time||0,previous=0;
  const floors=Math.ceil(all.length/6),motion=$('#factory-motion');
  let team,targets,greetUntil=0;
  const scene=workshop(floor,p.name);
  function paint(){
   const places=scene(team,selected,elapsed,greetUntil-elapsed);
   places.forEach(([x,y],i)=>{
    targets[i].style.left=x/512*100+'%';
    targets[i].style.top=y/294*100+'%';
   })
  }
  function select(person){
   if(person?.key!==selected?.key)greetUntil=0;
   selected=person;state.selected=person?.key;
   for(const b of document.querySelectorAll('[data-factory="worker"]'))b.setAttribute('aria-pressed',String(+b.dataset.index===person?.i));
   const card=$('#mill-card');
   if(!person){
    card.innerHTML=`<div class="mill-kicker">Off shift</div><h2>Quiet on the floor</h2><p>${p.board?'No assignments on the board right now.':'No current assignments found. Board tasks or draft pull requests will appear here.'}</p>${p.history?.length?`<div class="mill-order"><strong>Last completed</strong><p>${e(p.history[0][0])}</p></div>`:''}`
   }else{
    card.innerHTML=`<div class="mill-person" style="--uniform:${person.color}"><canvas width="32" height="32" aria-hidden="true"></canvas><div><small>Station ${number(person.i)}</small><h2>${e(person.name===('Station '+number(person.i))?'Work order':person.name)}</h2></div></div>${person.jobs.map(j=>order(p,j)).join('')}`;
    sprite(card.querySelector('canvas').getContext('2d'),person,16,35,0,'idle',1);
   }
   card.style.maxHeight=person?.jobs.length>2?'min(68vh,580px)':'';
   card.scrollTop=0;paint()
  }
  function shift(person){
   start=Math.floor((person?.i||0)/6)*6;team=all.slice(start,start+6);
   const attrs=w=>`data-factory="worker" data-index="${w.i}" title="${e(w.name+' · '+w.jobs[0].title)}"`;
   $('#mill-workers').innerHTML=team.map(w=>`<button id="figure-${w.i}" class="mill-worker" ${attrs(w)} aria-label="Inspect ${e(w.name)} · ${e(w.jobs[0].title)}"></button>`).join('');
   targets=$('#mill-workers').children;
   $('#mill-roster').innerHTML=team.map(w=>{
    const heading=byJob?w.jobs[0].title:w.name;
    const sub=byJob?labels[w.state]+' · '+w.name:w.jobs[0].title+(w.jobs.length>1?' +'+(w.jobs.length-1):'');
    return `<button id="crew-${w.i}" ${attrs(w)} style="--uniform:${w.color}"><i>${number(w.i)}</i><span><b>${e(heading)}</b><small>${e(sub)}</small></span></button>`
   }).join('');
   const view=shared?`<button id="mill-mode" data-factory="group">${byJob?'Group by thread':'Show one station per job'}</button>`:'';
   const hint=p.board?.paused?'Board paused':!person?'No assignments':shared?(byJob?count(threads.length,'thread')+' · '+count(all.length,'job station'):'Grouped by thread'):'Select a worker to see their assignment';
   $('#mill-tools').innerHTML=`<span>${hint}</span>${view}${floors>1?`<div><button data-factory="prev" id="mill-prev" aria-label="Previous floor">‹</button> Floor ${start/6+1} / ${floors} <button id="mill-next" data-factory="next" aria-label="Next floor">›</button></div>`:''}`;
   select(person);
  }
  function tick(now){
   if(!floor.isConnected)return;
   if(now-previous>=1000/24){
    elapsed+=Math.min(100,now-previous)/1000;previous=now;state.time=elapsed;paint()
   }
   frame=requestAnimationFrame(tick)
  }
  function animate(){
   cancelAnimationFrame(frame);
   motion.textContent=state.paused?'Play animation':'Pause animation';
   if(!state.paused){previous=performance.now();frame=requestAnimationFrame(tick)}
  }
  action=d=>{
   if(d.factory==='worker'){
    select(all[+d.index]);
    if(!state.paused)greetUntil=elapsed+1.15;
   }
   else if(d.factory==='group'){
    state.byJob=!byJob;
    const job=selected.jobs[0];
    state.selected=state.byJob?'job:'+job.id:threads.find(w=>w.jobs.some(j=>j.id===job.id))?.key;
    stop();mount(p,'mill-mode')
   }
   else if(d.factory==='motion'){state.paused=!state.paused;animate()}
   else{
    shift(all[(start+(d.factory==='next'?6:-6)+floors*6)%(floors*6)]);
    $('#mill-'+d.factory)?.focus({preventScroll:true})
   }
  };
  state.paused??=reduced.matches;
  shift(selected);animate();
  if(focus)document.getElementById(focus)?.focus({preventScroll:true})
 }

 // Pixel sprites share the same wardrobe on the floor and in the inspector.
 function sprite(c,w,x,y,t,pose,dir){
  const i=w.i%6,color=w.color,dark='#111328',skin=['#ffc592','#ba735c','#ffdbb8','#d59769','#985944','#f4b689'][i];
  const hair=['#293154','#522e42','#835671','#364065','#402d48','#a14f3b'][i];
  const walk=pose==='walk'||pose==='carry',step=walk?Math.round(Math.sin(t*13)*3):0;
  const bob=walk?Math.abs(step)>1?1:0:Math.sin(t*3+i)>0?1:0;
  c.save();c.translate(Math.round(x),Math.round(y));c.scale(dir,1);
  const r=(x,y,w,h,k)=>{c.fillStyle=k;c.fillRect(x,y,w,h)};
  for(const s of [-1,1]){
   const a=s*(3+step)-2,h=step*s>1?1:0;
   r(a,-8-h,5,7,dark);r(a+1,-7-h,3,5,'#545378');r(a,-3-h,7,3,dark);r(a+1,-2-h,5,1,'#cdd6ee')
  }
  c.translate(0,-bob);
  r(-7,-15,14,10,dark);r(-6,-14,11,8,color);r(-6,-10,3,4,'#0004');r(-3,-8,8,2,'#0004');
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
  const hand=pose==='type'?4+Math.round(2*Math.sin(15*t)):walk?step:0;
  r(-3+hand,-13,6,7,dark);r(-2+hand,-12,4,5,color);r(-1+hand,-9,4,3,skin);
  if(pose==='carry'){crate(c,9,-6,color);r(3,-10,4,3,skin)}
  if(pose==='check'){r(4,-14,8,10,dark);r(5,-13,6,8,'#b1f3e1');r(6,-11,4,1,'#438eaa');r(6,-9,3,1,'#438eaa')}
  c.restore()
 }
 function crate(c,x,y,color){
  c.fillStyle='#12152b';c.fillRect(x-7,y-11,14,11);
  c.fillStyle=color;c.fillRect(x-6,y-10,12,9);
  c.fillStyle='#190d3555';c.fillRect(x-6,y-7,12,6);
  c.fillStyle='#fff9';c.fillRect(x-2,y-10,3,5);c.fillRect(x+2,y-4,3,2)
 }
 function workshop(canvas,title,compact=false){
  // Bake walls, the distant city, lights and furniture once. Only moving parts redraw.
  const backing=document.createElement('canvas');backing.width=512;backing.height=294;
  let c=backing.getContext('2d');
  const ink='#101229',edge='#65678b',steel='#383955',mint='#73f9db',amber='#ffbe60';
  const r=(x,y,w,h,k)=>{c.fillStyle=k;c.fillRect(Math.round(x),Math.round(y),w,h)};
  const grad=(x,y,w,h,a,b)=>{
   const g=c.createLinearGradient(x,y,x,y+h);g.addColorStop(0,a);g.addColorStop(1,b);r(x,y,w,h,g)
  };
  const glow=(x,y,radius,color)=>{
   const g=c.createRadialGradient(x,y,0,x,y,radius);g.addColorStop(0,color);g.addColorStop(1,'transparent');
   r(x-radius,y-radius,2*radius,2*radius,g)
  };
  const poly=(points,color)=>{
   c.fillStyle=color;c.beginPath();for(const [x,y] of points)c.lineTo(Math.round(x),Math.round(y));c.closePath();c.fill()
  };
  const bar=(x,y,w,h,k=steel)=>{
   r(x,y,w,h,ink);r(x+1,y+1,w-2,h-2,k);r(x+1,y+1,w-2,1,'#ffffff45');r(x+1,y+h-3,w-2,2,'#0004')
  };
  function rail(x,y,w){
   bar(x,y,w,11);
   for(let i=x+3;i<x+w-6;i+=12){r(i,y+2,6,6,ink);r(i+1,y+3,4,3,edge)}
   r(x,y,w,1,'#8b92ad')
  }
  let seed=[...title].reduce((s,v)=>s+v.codePointAt(0),418);
  const rng=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296);
  function pot(x,y){
   bar(x-5,y-8,11,8,'#a96254');r(x-6,y-8,13,2,'#ffb686');
   for(let a=-2;a<=2;a++){const h=9+Math.round(rng()*9);r(x+a*2,y-h,2,h-8,'#398977');r(x+a*2-1,y-h-3,4,6,a%2?'#4fc293':'#86e5ad')}
  }
  function pipe(x,y,w,h){
   r(x,y,w,h,ink);r(x+1,y+1,w-2,h-2,'#ac5554');r(x+1,y+1,w-2,2,'#ffad72');
   if(h>w)r(x+1,y+1,2,h-2,'#ed925d');
   for(let a=9;a<Math.max(w,h)-3;a+=36)bar(x+(w>h?a:-1),y+(w>h?-1:a),w>h?5:w+2,w>h?h+2:5)
  }
  // Sunset seen through the clerestory.
  grad(0,0,512,76,'#292e6c','#ff9888');glow(105,37,57,'#ffe5829c');
  for(let i=0;i<95;i++)r(rng()*512,rng()*46,1,1,'#fbe4fe');
  for(let y=-14;y<=14;y++){const dx=Math.round(Math.sqrt(196-y*y));r(105-dx,34+y,dx*2,1,'#ffdea0')}
  for(let j=0;j<2;j++)for(let x=0;x<512;){
   const w=7+Math.floor(rng()*22),y=28+j*10+Math.floor(rng()*24),k=j?'#242345':'#584577';
   r(x,y,w,75-y,k);r(x+3,y-3,w-6,5,k);if(rng()>.6)r(x+5,y-12,1,10,k);
   for(let m=2;m<w-2;m+=5)for(let v=y+3;v<61;v+=5)if(rng()>.47)r(x+m,v,2,2,rng()>.4?'#faaa75':'#908bd1');
   x+=w+1
  }
  for(let x=0;x<512;x+=64){
   bar(x,0,6,66);poly([[x+5,57],[x+58,0],[x+64,0],[x+9,57]],'#19183088');
   r(x+6,0,2,57,'#fcb0d32b')
  }
  r(0,0,512,5,ink);r(0,56,512,238,'#191932');pipe(0,54,512,8);
  for(let x=0;x<512;x+=48)bar(x,63,46,211,'#2d2c4c');
  for(const y of [145,256]){
   grad(10,y-82,310,82,'#1b1934','#45436c');
   r(8,y-16,306,19,'#56526c');
   for(let k=0;k<320;k+=19)r(k,y-15,1,17,'#1d244855');
   r(8,y-13,305,1,'#aea2ac44');
   for(let x=20;x<301;x+=48){bar(x,y-69,32,22);for(let z=0;z<4;z++)r(x+3,y-65+4*z,26,2,'#1d203c')}
   for(const x of [40,134,228]){
    for(let k=-14;k<=14;k+=28)r(x+k,y-83,2,15,ink);
    poly([[x-17,y-67],[x+17,y-67],[x+39,y-11],[x-42,y-11]],'#ffdf8520');
    glow(x,y-63,41,'#ffd87f59');bar(x-20,y-71,40,6,'#af6d53');r(x-16,y-66,32,3,'#ffefad');
    // Monitors, console, drawers and task stool.
    r(x-20,y-20,66,6,'#18162b');bar(x-19,y-22,64,6,'#a46356');
    r(x-17,y-16,5,16,ink);r(x+38,y-16,4,16,ink);bar(x-14,y-16,13,15);
    for(let a=0;a<3;a++)r(x-10,y-14+4*a,6,1,edge);
    r(x-2,y-28,5,6,ink);bar(x-17,y-43,34,20,'#606480');r(x-15,y-41,30,16,'#182d43');
    bar(x+21,y-38,13,16);r(x+24,y-35,7,10,ink);r(x+25,y-33,5,2,mint);
    r(x-8,y-23,17,1,'#bbbbde');r(x+14,y-25,5,3,'#f79677');
    bar(x+14,y-10,17,4);r(x+21,y-7,3,7,ink);r(x+16,y-2,13,2,ink)
   }
   for(const x of [102,196,290])pot(x,y-1);
   rail(0,y+1,331);bar(0,y+12,332,12);
   for(let x=7;x<314;x+=28){r(x,y+15,22,5,'#282742');r(x+2,y+16,3,1,'#9a98bc')}
   for(let x=14;x<316;x+=96)r(x,y+17,24,2,'#ffb465')
  }
  for(const x of [0,316,500]){bar(x,57,12,234);for(const y of [66,155,265])bar(x-1,y,14,10)}
  // A two-storey glass build chamber fed by both conveyor belts.
  grad(330,64,169,199,'#16142d','#112d40');pipe(337,67,8,188);pipe(484,66,9,184);
  for(let y=94;y<222;y+=23)for(let x=350;x<479;x+=21){r(x,y,17,1,'#466e8b44');r(x,y,1,19,'#466e8b44')}
  glow(416,162,98,'#33c4d35c');
  for(const x of [352,467]){
   bar(x,81,10,143);r(x+3,86,3,135,'#418eac');r(x+4,95,1,108,mint)
  }
  bar(340,68,150,13);bar(363,64,102,22,'#40455f');
  r(369,69,90,12,ink);
  for(let x=374;x<453;x+=10)r(x,72,6,6,x<428?mint:'#373955');
  for(const y of [86,217]){bar(348,y,134,8);r(368,y+3,94,3,mint);glow(414,y,44,'#42f7e85a')}
  bar(343,225,144,36);bar(355,226,120,31,'#4b4b66');r(360,230,110,21,ink);
  for(const x of [337,478])for(let y=231;y<254;y+=6)r(x,y,13,3,'#dca967');
  rail(318,257,195);bar(319,268,193,12);
  for(let x=326;x<511;x+=14)poly([[x,278],[x+6,270],[x+12,270],[x+6,278]],'#ddb04e');
  pipe(0,282,512,8);r(0,290,512,4,ink);
  c=canvas.getContext('2d');

  function island(t,running){
   c.save();c.translate(414,157+Math.round(Math.sin(t*1.4)*3));
   // A miniature playable world suspended in the projector.
   poly([[-46,0],[46,0],[28,20],[16,20],[11,29],[-13,29],[-27,17]],ink);
   for(let x=-40;x<42;x+=6){
    const h=21-Math.floor(Math.abs(x)*.43)+Math.round(5*Math.sin(x));
    r(x,0,6,h,'#64476d');r(x+1,0,4,h-2,'#97677e');r(x+1,2,3,5,'#e39072')
   }
   for(let i=0;i<4;i++)r(-45+i*4,-i*3,90-i*8,4,['#388784','#47ac84','#84db8b','#b2ed97'][i]);
   function tree(x,y,h){
    r(x-1,y-11,3,13,'#713f58');
    for(let i=0;i<3;i++){
     const top=y-h+i*5;
     poly([[x,top],[x-5-i,top+10],[x+6+i,top+10]],['#72e3ac','#47be98','#2c9181'][i]);
     r(x-2,top+5,2,3,'#e4fbaa')
    }
   }
   tree(-30,-6,24);tree(29,-5,30);tree(20,-3,23);
   r(-12,-29,25,23,'#563653');r(-10,-26,21,20,'#ffdca6');r(5,-33,4,13,'#c87565');
   poly([[-17,-24],[0,-39],[17,-24]],ink);poly([[-14,-24],[0,-36],[14,-24]],'#ff8c65');
   r(-5,-16,7,10,'#815365');r(5,-20,4,6,'#ed8852');r(6,-19,2,4,'#fff298');
   c.save();c.translate(0,-26);c.rotate(t*.44);
   for(let i=0;i<4;i++){c.rotate(Math.PI/2);r(-1,0,2,22,ink);r(1,7,4,14,'#fff0c0');r(2,8,1,11,'#e8ac86')}
   c.restore();r(-2,-28,5,5,'#d57152');
   for(let i=0;i<3;i++){
    const x=-24+i*3;
    r(x,-5,3,43,['#399ed4','#87eafa','#4eccea'][i]);
    r(x,(t*25+11*i)%38,2,4,'#dcfffa')
   }
   c.restore();
   for(let i=0;i<17;i++){
    const x=367+(i*31)%96,y=211-((t*11+i*17)%113);
    r(x,y,1,2,mint);if(i%4===0)r(x-1,y,3,1,'#f3ffcf')
   }
   if(running){
    const y=98+(t*23)%109;r(365,y,98,1,'#9cfff999');r(365,y-5,98,5,'#89ffec12')
   }
   // A tiny oscillating assembly arm and its claw.
   for(const d of [-1,1]){
    const x=414+d*69,y=137+Math.round(13*Math.sin(t+d));
    bar(x-6,y-7,12,14);bar(x+(d<0?0:-18),y-3,18,6,'#b77e58');
    for(const v of [-1,1])r(x-20*d-4,y+v*5,9,3,'#f9bc6a');
    r(x-18*d-2,y-4,4,11,'#f9bc6a')
   }
   c.fillStyle=mint;c.textAlign='center';c.font='bold 10px monospace';c.fillText('BUILD CORE',415,244)
  }
  return (workers,selected,t,greeting)=>{
   c.drawImage(backing,0,0);
   const running=workers.some(w=>w.state==='open');
   const places=[];
   for(let i=0;i<8;i++)if(Math.sin(t*2+i*9)>.3)r(28+i*64,10+i*5%19,2,2,'#fff2ca');
   for(const y of [146,257]){
    for(let x=15;x<315;x+=36)r(x+(running?Math.floor(t*23)%36:0),y+7,6,2,'#b2b1d6');
    for(let x=320;x<331;x+=5)r(x,y-1,3,4,running?mint:edge)
   }
   if(!compact)island(t,running);
   workers.forEach((w,index)=>{
    const x=40+index%3*94,y=index<3?145:256;
    const work=w.state==='open',review=w.state==='sent',light=signals[w.state];
    const cycle=(t+4+index*3.7)%14;
    let px=x+17,py=y,pose=review?'check':work?'type':'idle',dir=work?-1:1;
    if(work&&cycle>6&&cycle<12){
     const u=Math.min(1,(cycle-6)/2.5,(12-cycle)/2.5);
     px+=Math.round(u*35);py+=Math.round(4*Math.sin(u*Math.PI));
     pose=cycle<9?'carry':'walk';dir=cycle<9.5?1:-1;
    }
    glow(x,y-32,32,light+'57');r(x-14,y-40,28,14,'#172a43');
    for(let n=0;n<5;n++)r(x-12+(n%2)*3,y-39+n*2,4+((work?Math.floor(t*3):1)+index*5+n*3)%13,1,n%3?light:'#c598f7');
    r(x+25,y-30,4,2,light);
    r(px-12,py-2,24,3,'#0c0d2266');
    sprite(c,w,px,py,t,pose,dir);
    if(work&&cycle>=9&&cycle<14){
     const travel=cycle-9,box=x+61+Math.max(0,travel-.25)*66;
     if(box<317)crate(c,Math.round(box),y+1-Math.round(6*Math.max(0,1-4*travel)),w.color)
    }
    const active=w===selected,yy=py-48;
    if(active){
     glow(px,py-15,25,w.color+'28');r(px-11,py+1,22,2,w.color);
     if(greeting>0){
      const h=py-54+Math.round(greeting*12),k='#ff8fae';
      r(px+11,h,11,4,ink);r(px+12,h-1,4,4,k);r(px+18,h-1,4,4,k);
      for(let n=0;n<5;n++)r(px+12+n,h+2+n,10-n*2,1,k);
      r(px+13,h,2,1,'#fff')
     }
    }
    r(px-10,yy-1,20,13,ink);r(px-9,yy,18,11,active?w.color:'#1c1e35');
    poly([[px-4,yy+10],[px+4,yy+10],[px,yy+14]],active?w.color:ink);
    c.font='bold 9px monospace';c.textAlign='center';c.fillStyle=active?ink:w.color;c.fillText(number(w.i),px,yy+9);
    places.push([px,py+1])
   });
   return places
  }
 }
 return {icon,page,crew,mount,stop,home,levels,mountHome:()=>startTower?.(),click:d=>action?.(d)}
})();
