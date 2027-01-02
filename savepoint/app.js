const $=s=>document.querySelector(s),e=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const STREAM='savepoint-stream',box={get:()=>{try{return localStorage.getItem(STREAM)==='1'}catch{return false}},set:v=>{try{localStorage.setItem(STREAM,v?'1':'0')}catch{}}};
// Remembered per browser, so the recording PC stays on stream after a reload. ?stream=1 always starts on stream.
let air=box.get()||new URLSearchParams(location.search).get('stream')==='1',sure=false;
// The window remembers where you were, so Back, Forward and a reload work. Only in its own memory: nothing of it is in the address.
const memory=globalThis.history;
let S=null,at=memory?.state?.at||'today',seen='',drawn='',online=true,shot=0,ask=null,open={},drafts={},setup={};
// What somebody typed and didn't save yet, for each form. It's put back every time the page draws itself again.
const typed={},FORMS='#edit,#add,#connect,#words',formOf=f=>f.id==='edit'?'edit '+f.dataset.id:f.id;
const sent=new Map(),HIDE='Hide on stream';
const picker=()=>S.stream?'':`<button class="quiet" id="pick" aria-pressed="${!!open.hide}">${open.hide?'Done hiding':'Choose what to hide on stream'}</button>`;

const DAY=864e5,date=(t,o)=>new Intl.DateTimeFormat('en-US',{timeZone:S.zone,...o}).format(new Date(t)),ymd=t=>new Intl.DateTimeFormat('en-CA',{timeZone:S.zone,year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date(t));
const clock=t=>date(t,{hour:'numeric',minute:'2-digit'});
function when(t){if(!t)return 'No date yet';const d=ymd(t);return d===ymd(Date.now())?'Today, '+clock(t):d===ymd(Date.now()-DAY)?'Yesterday, '+clock(t):date(t,{month:'short',day:'numeric'})}
const low=t=>when(t).replace(/^[TY]/,c=>c.toLowerCase());
const short=x=>/^\d{4}-\d\d-\d\d$/.test(x)?date(x+'T18:00:00Z',{month:'short',day:'numeric'}):x;
const by=id=>S.projects.find(p=>p.id===id),count=(n,one,many=one+'s')=>`${n} ${n===1?one:many}`;
const names=l=>l.length<2?l.join(''):l.slice(0,-1).join(', ')+' and '+l.at(-1);
// Who builds a shared game. Viewers only learn that it's a team.
const together=p=>S.stream?'Built together':names(['You',...p.with]),MATES='<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="9" cy="8" r="3.5"/><circle cx="17" cy="9" r="2.8"/><path d="M2.5 19c0-3.6 2.9-6 6.5-6s6.5 2.4 6.5 6zM17 13.4c2.6 0 4.5 1.9 4.5 4.6h-4.200c-.1-1.7-.8-3.2-1.9-4.3.5-.2 1-.3 1.600-.3z"/></svg>';
const agents=p=>online&&Number.isInteger(p.agents)?count(p.agents,'active subagent'):'';
const path=p=>p.milestones.length?p.milestones:(p.board?.steps||[]);
const asks=only=>S.projects.filter(p=>!only||p.id===only).flatMap(p=>(p.board?.asks||[]).map(a=>({...a,p})));
const mine=a=>(drafts[a.id]??S.answers[a.id]??'').trim(),
 // An answer only lives here until it's copied for the Lead. Until then the question still counts as the owner's.
 sentAs=a=>{const x=S.sent?.[a.id];return x&&x.answer.trim()===mine(a)?x:null},yours=a=>!mine(a)||!S.stream&&!sentAs(a),left=()=>asks().filter(a=>yours(a)&&!a.p.board.paused).length;
// Saved lately isn't the same as being built: somebody has to be on a job.
const fresh=t=>!!t&&Date.now()-Date.parse(t)<1.5*DAY;
const busy=p=>!p.board?.paused&&(online&&p.agents>0||(fresh(p.saved)||fresh(p.board?.updated))&&!!(p.board||p.bench)?.jobs?.some(j=>j.state==='open'));
const live=p=>p.board?.paused?['On hold',1]:busy(p)?['Building now',0]:p.saved?['Last saved '+low(p.saved),1]:['Not connected yet',1];
// A game keeps its own mark even as new screenshots arrive.
function gameMark(p){
 const letters=(p.name.match(/[\p{L}\p{N}]+/gu)||[]).slice(0,2).map(w=>[...w][0]).join('').toUpperCase()||[...p.name][0];
 const style=[...p.name].reduce((n,c)=>(n*31+c.codePointAt(0))%4,0);
 const frame=[
  'M43 3 68 26 43 49 18 26Z M7 26H23 M63 26H79 M43 1V9 M43 43V51',
  'M43 5A21 21 0 1 0 43 47A21 21 0 1 0 43 5 M5 26H18 M68 26H81 M10 22H15 M71 30H76',
  'M12 29V14L43 5 74 14V29 M16 33V17L43 9 70 17V33 M20 36L43 47 66 36 M29 36L43 43 57 36',
  'M6 36L22 12H62 M11 40L27 16 M80 16L64 40H24 M75 12L59 36'
 ][style];
 return `<svg class="crest mark${style}" viewBox="0 0 86 52" aria-hidden="true" style="--c:${e(p.c)}"><path d="${frame}" fill="none" stroke="currentColor" opacity=".74"/><text x="43" y="33" text-anchor="middle">${e(letters)}</text></svg>`
}
function face(p,tile){
 const art=p.titleArt||p.icon;
 if(art)return `<img class="${p.kind==='Games'&&p.titleArt?'title-art':'icon'}" style="--c:${e(p.c)}" src="${e(art)}" alt="">`;
 if(tile&&p.kind==='Games')return gameMark(p);
 return p.pics[0]?`<img src="${e(p.pics[0])}" alt="">`:tile?`<div class="tile" style="background:${e(p.c)}">${e([...p.name][0])}</div>`:''
}
const pics=(p,app)=>!p.pics.length?`<div class="hero plain" style="--c:${e(p.c)}">${p.titleArt||p.icon?`<img class="mark" src="${e(p.titleArt||p.icon)}" alt="">`:`<span class="mark" aria-hidden="true">${e(p.name[0])}</span>`}<div>`:`<div class="hero ${app?'app':''}">${p.pics.slice(0,4).map((x,i,l)=>`<img class="${i===shot%l.length?'on':''}" src="${e(x)}" alt="">`).join('')}<div>`;
// "My Game | The tagline" under a title that already says My Game.
function tagline(p){const s=p.line||p.board?.focus||'';return s.startsWith(p.name)?s.slice(p.name.length).match(/^\s*[|:–—-]\s+(.+)/)?.[1]||s:s};
const cover=p=>p.pics[0]||(p.media?.find(x=>x.category==='screenshot')||p.media?.find(x=>x.category==='reference'))?.src;
const eye=x=>S.stream?'':!open.hide?(x.hidden||x.secret?'<span class="tagoff">Hidden on stream</span>':''):`<button class="quiet" data-hide="${x.id}" data-off="${x.hidden?0:1}">${x.secret?'Marked private':x.hidden?'Show on stream':HIDE}</button>`;

function slots(){
 const one=(id,pic,b,t,x='',n=0,c='',mates=false)=>`<button class="slot ${c}" data-go="${e(id)}" aria-current="${id===at}">${pic}<div><b>${e(b)}${mates?`<i class="mates" role="img" aria-label="Built together">${MATES}</i>`:''}</b><span>${e(t)}</span>${x}</div>${n?`<em aria-label="${count(n,S.stream?'decision':'open question')}">${n}</em>`:''}</button>`;
 const home='<svg class="crest home-icon" viewBox="24 7 38 38" aria-hidden="true"><path d="M27 25 43 11 59 25M31 23V40H40V30H46V40H55V23" fill="none" stroke="currentColor" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/></svg>';
 let h=one('today',home,'Home',left()?'':'All caught up','',left(),'home'),k='';
 const heard=S.stream?0:allSounds().length;if(heard)h+=one('sounds','<svg class="crest home-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 10v4M8 7v10M12 4v16M16 8v8M20 10v4" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>','Sounds',String(heard),'',0,'home');
 for(const p of S.projects){if(p.kind!==k)h+=`<h2>${e(k=p.kind)}</h2>`;const m=path(p),done=m.filter(x=>x.done).length;
  // Apps and websites get one line each. A finished plan needs no bar there.
  const game=p.kind==='Games',on=online&&p.agents>0,day=p.saved?when(p.saved):'No date yet',pips=m.length&&(game||done<m.length);
  h+=one(p.id,face(p,true),p.name,on?'Building now':game?day:day.replace('Today, ',''),pips?`<span class="pips" role="img" aria-label="${done} of ${m.length} done">${m.map(x=>`<i class="${x.done?'on':''}"></i>`).join('')}</span>`:'',asks(p.id).filter(yours).length,(game?'':'mini')+(p.board?.paused?' idle':'')+(on||p.saved&&ymd(p.saved)===ymd(Date.now())?' fresh':''),p.shared)}
 const n=$('#slots'),x=n.scrollLeft,y=n.scrollTop,focus=n.contains(document.activeElement)&&document.activeElement.dataset.go;
 n.innerHTML=h;n.scrollLeft=x;n.scrollTop=y;
 if(focus)Array.from(n.querySelectorAll('button')).find(b=>b.dataset.go===focus)?.focus({preventScroll:true})
}
function boardLink(a){
 const section=(a.waiting||'').toLowerCase().replace(/[^\p{L}\p{N} -]/gu,'').trim().replace(/ +/g,'-');
 return GH+encodeURI(a.p.repo)+'/issues/'+a.p.issue+(section?'#user-content-'+encodeURIComponent(section):'')
}
function contextOf(a){
 const p=a.p,source=a.context?.source||[a.title,a.detail].filter(Boolean).join(' '),related=a.context?.related||[];
 const goal=p.board.focus,steps=/milestones/i.test(source)?p.milestones:[];
 return `<div class="context" id="context-${a.id}">
 <div class="head"><b>${e(p.name)} · ${e(a.waiting||'Waiting on the board')}</b>${p.board.updated?`<span class="dim small">Board updated ${e(low(p.board.updated))}</span>`:''}</div>
 <p class="original">${e(source)}</p>
 ${goal?`<p class="dim"><b>Current goal</b> ${e(goal)}</p>`:''}
 ${steps.length?`<ol>${steps.map(x=>`<li><b>${e(x.title)}</b> ${e(x.can)}</li>`).join('')}</ol>`:''}
 ${p.repo&&/docs\/milestones\.md/i.test(source)?`<p><a class="link" href="${GH}${e(encodeURI(p.repo))}/blob/HEAD/docs/milestones.md" target="_blank" rel="noopener noreferrer">Read the milestones on GitHub</a></p>`:''}
 ${related.map(r=>`<p><a class="link" href="${GH}${e(encodeURI(p.repo))}/issues/${r.n}" target="_blank" rel="noopener noreferrer">#${r.n} ${e(r.title||'Read the issue')}</a>${r.summary?`<br>${e(r.summary)}`:''}</p>`).join('')}
 <div class="row">${doors(p,a.chat,a.issue,'out',a)}<button class="btn" data-question="${a.id}">Copy question</button>
 ${a.chat||p.lead?'':'<span class="small dim">No chat linked. Paste the question into T3 Code for more context.</span>'}</div></div>`
}
const TICK='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 13 5 5 9-11"/></svg>';
function askList(only,grouped){
 const l=asks(only);if(!l.length)return `<p class="dim" style="padding:14px 0">${S.stream?'Nothing to decide right now.':'Nothing is waiting on you.'}</p>`;
 const row=(a,each)=>{
  const x=mine(a),more=!S.stream&&open.context===a.id,own=!S.stream&&(open[a.id]??(!!x&&!a.options.includes(x))),went=!S.stream&&x&&sentAs(a);
  const said=S.stream||!x?'':went?`<span class="went">Copied for the Lead ${e(low(went.at))}</span>`:'<span class="unsent">Saved here, not sent yet</span>';
  // A question without answers to pick gets "Write answer" as its first button.
  const bareAsk=a.options.length<2,shown=a.options.length+(bareAsk?1:0),wide=a.options.some(o=>o.length>12),typedOwn=x&&!a.options.includes(x);
  const write=c=>`<button class="${c}" data-own="${a.id}" aria-expanded="${own}" ${c==='btn'&&!own&&typedOwn?'aria-pressed="true"':''}>${own?'Close editor':!bareAsk?'Write my own':typedOwn?TICK+'My answer':'Write answer'}</button>`;
  return `<article class="ask question ${went?'gone':''} ${a.hidden||a.secret?'isoff':''}">
   <div class="what"><h3>${e(a.title)}</h3>${a.detail?`<p class="dim">${e(a.detail)}</p>`:''}<div class="from">${said}${each&&age(a.since)?`<span>${age(a.since)}</span>`:''}${S.stream?'':`${bareAsk?'':write('quiet')}<button class="quiet" data-context="${a.id}" aria-expanded="${more}">${more?'Hide details':'Details &amp; links'}</button>`}${eye(a)}</div></div>
   <div class="choices ${wide?'wide':''} ${shown===4?'four':''}">${bareAsk&&!S.stream?write('btn'):''}${a.options.map(o=>`<button class="btn" data-ask="${a.id}" data-a="${e(o)}" aria-pressed="${x===o}">${x===o?TICK:''}${e(o[0].toUpperCase()+o.slice(1))}</button>`).join('')}</div>
   ${own?`<textarea data-t="${a.id}" maxlength="4000" aria-label="Your answer to: ${e(a.title)}" placeholder="In your own words">${e(a.options.includes(x)?'':drafts[a.id]??S.answers[a.id]??'')}</textarea>`:''}
   ${more?contextOf(a):''}</article>`
 };
 if(only&&!grouped)return `<div class="panel mine">${l.map(a=>row(a,true)).join('')}</div>`;
 const all=S.projects.map(p=>[p,l.filter(a=>a.p.id===p.id)]).filter(x=>x[1].length),block=([p,own])=>{
  const ages=new Set(own.map(a=>age(a.since))),same=ages.size===1;
  return `<section class="asker"><div class="who"><button data-go="${e(p.id)}" aria-label="Open ${e(p.name)}">${face(p,true)}</button><h3 class="${p.titleArt?'named':''}">${e(p.name)}</h3><p class="dim">${count(own.length,S.stream?'decision':'question')}${same&&[...ages][0]?'<br>'+[...ages][0]:''}</p></div><div><div class="panel">${own.map(a=>row(a,!same)).join('')}</div>${sendBar(p.id)}</div></section>`};
 const live=all.filter(x=>only||!x[0].board.paused),later=all.filter(x=>!live.includes(x)),n=later.reduce((n,x)=>n+x[1].length,0);
 return (live.length?live.map(block).join(''):`<p class="dim" style="padding:14px 0">${S.stream?'Nothing to decide right now.':'Nothing is waiting on you for the games in progress.'}</p>`)+(n?`<div class="later">${fold('later',`${count(n,S.stream?'decision':'question')} for what’s on hold`,later.map(x=>x[0].name).join(', '))}${open['fold later']?later.map(block).join(''):''}</div>`:'')
}
// Something you open and close. It stays open when the page draws itself again.
const fold=(key,title,more='')=>`<button class="fold-head" data-fold="${key}" aria-expanded="${!!open['fold '+key]}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m9 5 7 7-7 7"/></svg><b>${e(title)}</b>${more?`<span class="dim">${e(more)}</span>`:''}</button>`;
// Only offer a chat when we know where it goes.
// T3 Code is always purple and GitHub always orange, each with its own sign.
const brand=u=>/\/releases\/latest$/.test(u)?'':/^https:\/\/app\.t3\.codes\//.test(u)?'t3':/^https:\/\/github\.com\//.test(u)?'gh':'',signed=(b,t)=>b==='t3'?`<i>T3</i>${t.replace(/^T3 /,'')}`:b?'<i></i>'+t:t;
const out=(u,t,c='out half')=>`<a class="btn ${brand(u)} ${c}" href="${e(u)}" target="_blank" rel="noopener noreferrer" aria-label="${t}">${signed(brand(u),t)}</a>`;
function doors(p,chat,issue,c='out half',ask){
 const t=chat||p.lead,n=issue||p.issue;
 const url=ask&&!issue&&p.issue?boardLink(ask):GH+encodeURI(p.repo)+(n?'/issues/'+n:'');
 return (t?out(t,chat||!ask?'T3 Code':'T3 Code · Lead',c):'')+(p.repo?out(url,'GitHub',c):'')
}
// Answers go by the clipboard, never inside a web address. The Lead's chat opens beside it, ready to paste.
const PASTE=()=>/Mac/.test(globalThis.navigator?.platform||'')?'Cmd+V':'Ctrl+V';
function sendBar(pid){
 if(S.stream)return '';
 const p=by(pid),l=asks(pid).filter(mine),wait=l.filter(a=>!sentAs(a)),at=l.map(a=>sentAs(a)?.at).filter(Boolean).sort().at(-1);
 const where=p.lead?'the chat that opens':`${p.name}’s chat in T3 Code`,late=at&&Date.now()-Date.parse(at)>18e5;
 const [head,say]=wait.length?[`${count(wait.length,'answer')} not sent yet`,`The Lead can’t see ${wait.length===1?'it':'them'} until you paste ${wait.length===1?'it':'them'} in ${where}.`]
  :[`Copied ${low(at||Date.now())}`,late?'Still on the board. If the Lead didn’t get your answers, copy and paste them again.':`Now paste with ${PASTE()} in ${p.lead?'the Lead’s chat':where} and press Enter. The questions leave this page once the Lead takes them off the board.`];
 return `<div class="send ${wait.length?'':'done'}" data-only="${p.id}" ${l.length?'':'hidden'}><div><b>${e(head)}</b><span>${e(say)}</span></div><button class="btn ${wait.length?'main':''}" data-copy="${p.id}">${wait.length?(p.lead?'Copy and open the Lead’s chat':'Copy my answers'):'Copy again'}</button>${wait.length?'':nextUp(pid)}</div>`}
// The next game in progress with a question you didn't answer yet.
function nextUp(pid){
 if(at!==pid)return '';const p=S.projects.find(p=>p.id!==pid&&!p.board?.paused&&asks(p.id).some(a=>!mine(a)));
 return p?`<button class="btn main" data-go="${e(p.id)}">Next: ${e(p.name)}, ${count(asks(p.id).filter(a=>!mine(a)).length,'question')}</button>`:''
}
const T3='https://app.t3.codes/new?pr=',GH='https://github.com/';
const age=t=>{const d=Math.floor((Date.now()-Date.parse(t))/DAY);return d<1?'':d===1?'Waiting since yesterday':`Waiting ${d} days`};
function pulls(only){
 const l=S.projects.filter(p=>!only||p.id===only).flatMap(p=>p.pulls.map(x=>({...x,p}))).sort((a,b)=>a.since.localeCompare(b.since));if(!l.length)return '';
 return `<div class="pad" style="padding-top:44px"><h2>${S.stream?'Finished work being looked at':'Pull requests to look at'}</h2><p class="dim">${S.stream?'Changes that wait for a last look.':'Finished changes that wait for a yes. T3 Code opens the thread that made it, or offers a new one.'}</p>${l.map(x=>`<div class="ask ${x.hidden?'isoff':''}"><div>${only?'':`<div class="from">${face(x.p)}${e(x.p.name)}</div>`}<h3>${e(x.title)}</h3><p class="dim">${e(age(x.since)||'New today')}</p>${eye(x)}</div>${S.stream?'':`<div class="acts">${out(T3+encodeURI(x.p.repo)+'/'+x.number,'T3 Code')}${out(GH+encodeURI(x.p.repo)+'/pull/'+x.number,'GitHub')}</div>`}</div>`).join('')}</div>`}
function week(){
 const from=ymd(Date.now()-6*DAY),rows=S.projects.map(p=>{const seen=new Set();
  return [p,[...p.changes.map(([t,d])=>[t,ymd(d)]),...p.history].filter(([t,d])=>/^\d{4}-\d\d-\d\d$/.test(d)&&d>=from&&!seen.has(t)&&seen.add(t)).map(x=>x[0])]}).filter(([,l])=>l.length).sort((a,b)=>b[1].length-a[1].length);
 if(!rows.length)return '';
 return `<div class="pad" style="padding-top:44px"><h2>Finished in the last 7 days</h2><ul class="list week">${rows.map(([p,l])=>{const all=open['week'+p.id];return `<li><b>${e(p.name)} <span class="num">${l.length}</span></b><div class="dim">${(all?l:l.slice(0,3)).map(e).map(x=>`<div>${x}</div>`).join('')}${l.length>3?`<button class="quiet" data-week="${p.id}">${all?'Show fewer':`${l.length-3} more`}</button>`:''}</div></li>`}).join('')}</ul></div>`}
const COLOURS=['#76dfba','#f0a35a','#8cbeff','#ff8f8f','#e8d26a','#c9a2ff'];
function days(){
 const D=Array.from({length:15},(_,i)=>ymd(Date.now()-(14-i)*DAY)),who={};
 for(const p of S.projects)for(const [name,l] of Object.entries(p.people||{}))for(const d of l)((who[name]??={})[d]??=[]).push(p.name);
 const can=S.projects.some(p=>p.people),people=can&&open.people;
 const rows=people?Object.entries(who).map(([n,x])=>[n===S.me?'You':n,d=>x[d],Object.keys(x).filter(d=>d>=D[0]).length]).filter(x=>x[2]).sort((a,b)=>b[2]-a[2]).map((x,i)=>[...x,COLOURS[i%COLOURS.length]])
  :S.projects.map(p=>[p.name,d=>p.days.includes(d)&&[p.name],p.days.filter(d=>d>=D[0]).length,p.c]).filter(x=>x[2]);
 return `<div class="pad" style="padding-top:44px"><div class="head"><h2>${S.stream&&!S.guest?'Days with progress':people?'Days built, by person':'Days built'}</h2>${can?`<button class="btn" id="people" aria-pressed="${!!people}">${people?'Show by project':'Show by person'}</button>`:''}</div><p class="dim">A square lights up when something was saved to GitHub that day.${people&&rows.length<2?' Somebody you build with shows up here with their first save.':''}</p><div class="days"><span></span>${D.map(d=>`<em class="d">${+d.slice(8)}</em>`).join('')}${rows.map(([n,on,c,col])=>`<span title="${count(c,'day')}">${e(n)}</span>${D.map(d=>`<i class="${on(d)?'on':''}" style="--c:${e(col)}" title="${on(d)?e(short(d)+': '+on(d).join(', ')):''}"></i>`).join('')}`).join('')}</div></div>`}
function today(){
 const recent=S.projects.filter(p=>p.saved).sort((a,b)=>b.saved.localeCompare(a.saved)).slice(0,3);
 const groups=S.projects.filter(p=>p.board?.asks?.length).sort((a,b)=>!!a.board.paused-!!b.board.paused),only=groups.find(p=>p.id===open.group)?.id;
 const reviews=S.projects.reduce((sum,p)=>sum+p.pulls.length,0),section=open.section||'questions';
 const tabs=[['questions',S.stream?'Decisions':'Questions',left()],['reviews',S.stream?'In review':'Pull requests',reviews],['progress','Progress']];
 const chip=(id,name)=>`<button data-group="${e(id)}" aria-pressed="${id===(only||'')}">${e(name)}</button>`;
 // The newest game with a picture gets the big card, the other two stand beside it.
 const lead=recent.find(p=>p.kind==='Games'&&cover(p))||recent[0],side=recent.filter(p=>p!==lead);
 const art=p=>cover(p)?`<img class="art" src="${e(cover(p))}" alt="">`:`<i class="art" style="--c:${e(p.c)}"></i>`;
 const next=lead&&path(lead).find(x=>!x.done),chat=lead&&!S.stream&&lead.lead;
 const header=`<section class="pad overview"><div class="head"><h1>Home</h1><p class="dim">${e(date(Date.now(),{weekday:'long',month:'long',day:'numeric'}))}</p></div>
 ${lead?`<div class="recent" role="group" aria-label="Recently saved"><div class="save lead ${lead.kind==='Games'?'':'app'}">${art(lead)}<div><div>${online&&lead.agents>0?`<p class="state">Building now · ${agents(lead)}</p>`:''}<h2>${e(lead.name)}</h2><p>Saved ${e(low(lead.saved))}</p>${next?`<p>Next step: ${e(stepName(next))}</p>`:''}</div><div class="go">${chat?out(chat,'Lead’s chat',''):''}<button class="btn main" data-go="${e(lead.id)}" aria-label="Continue with ${e(lead.name)}">Continue</button></div></div></div>
 ${side.length?`<div class="beside">${side.map(p=>`<button class="save ${p.kind==='Games'?'':'app'}" data-go="${e(p.id)}">${art(p)}<span>${face(p,true)}<span><b>${e(p.name)}</b><small>${e(when(p.saved))}</small></span></span></button>`).join('')}</div>`:''}</div>`:''}
 ${awayHome()}
 ${Factory.home()}
 <nav class="sections" aria-label="Overview">${tabs.map(([id,name,n])=>`<button data-section="${id}" aria-pressed="${section===id}">${name}${n!=null?` <b id="total-${id}">${n}</b>`:''}</button>`).join('')}</nav></section>`;
 if(!S.projects.length)return header+`<p class="pad">${S.stream?'No projects to show.':'Open Settings, connect your GitHub, then add your first game or app.'}</p>`;
 if(section==='progress')return header+week()+days()+foot();
 if(section==='reviews')return header+(reviews?`<div class="pad">${picker()}</div>`+pulls():'<p class="pad dim">No pull requests to review.</p>')+foot();
 return header+`<div class="pad inbox"><div class="head">
 ${groups.length>1?`<div class="groups" role="group" aria-label="Filter questions by project">${chip('','All projects')}${groups.map(p=>chip(p.id,p.name)).join('')}</div>`:''}
 ${groups.length?picker():''}</div>${askList(only,true)}</div>`+foot()
}
function foot(){return `<footer>${S.preview?`This is a preview with real data from ${e(low(S.checked))}. It doesn’t update itself until it runs on your server.`:S.checked?`Read from GitHub ${e(low(S.checked))}. It checks again every two minutes.${S.stream?'':' <button class="quiet" data-recheck="1">Check now</button>'}`:'Nothing read from GitHub yet.'}</footer>`}
const pairs=(l,f=x=>x)=>`<ul class="list">${l.map(([a,b])=>`<li><b>${e(a)}</b><span class="dim">${e(f(b))}</span></li>`).join('')}</ul>`;
// Without a board, GitHub itself fills the bench: drafts, finished pull requests, open issues, and everything merged.
const PLAIN=[['open','Active jobs','Started, not finished yet.'],['sent','To check','Finished, and waiting for a look and a yes.'],['hold','On the list','Ideas and jobs for later, from its open issues on GitHub.'],['done','Done','Everything finished so far.']];
const STATES=[['open','Active jobs','Somebody on the team is working on these now.'],['sent','To check','Built, but not fully tested yet.'],['hold','Parked','They wait until you say go on.'],['done','Done','Finished and checked off.']];
function bench(p,b){
 const own=!!p.board,NAMES=own?STATES:PLAIN,hold=own&&b.paused,of=k=>k==='done'?p.history.map(([title,date,issue,refs])=>({title,date,issue,refs})):b.jobs.filter(j=>(hold?'hold':j.state)===k),n=Object.fromEntries(NAMES.map(([k])=>[k,of(k).length]));
 const on=n[open['tab'+p.id]]!==undefined?open['tab'+p.id]:(own?['open','sent','hold','done']:['open','sent','done','hold']).find(k=>n[k])||'open',list=of(on),all=open['jobs'+p.id+on];
 const tip=S.stream&&on==='hold'?'These wait for later.':own&&on==='sent'&&n.sent>5&&!S.stream?`Built, but not fully tested yet. Say “check it” to the Lead for the full check. The team’s own limit is 5.`:NAMES.find(x=>x[0]===on)[2];
 let last='';
 return `<div><div class="head"><h2>On the workbench</h2>${agents(p)?`<b class="state">${agents(p)}</b>`:''}${b.jobs.length&&on!=='done'?picker():''}</div><div class="tabs" role="tablist" aria-label="Jobs">${NAMES.map(([k,t])=>`<button role="tab" class="${k}" data-tab="${k}" data-of="${p.id}" aria-selected="${k===on}"><b>${n[k]}</b>${t}</button>`).join('')}</div>
 <div class="benchbox"><p class="dim">${list.length?e(tip):on==='done'?'Nothing is checked off yet.':'Nothing here right now.'}</p><ul class="list jobs">${list.slice(0,all?400:7).map(j=>{const day=on==='done'&&j.date!==last?short(last=j.date):'';
  return `<li class="${j.hidden||j.secret?'isoff':''}"><div>${day?`<time>${e(day)}</time>`:''}<b>${e(j.title)}</b>${S.stream||on==='done'?'':eye(j)}</div>${S.stream?'':on==='done'?(j.issue?`<div class="tiny"><span></span>${out(`${GH}${encodeURI(p.repo)}/${j.refs?'pull':'issues'}/${j.issue}`,'GitHub','out')}</div>`:''):`<div class="tiny">${j.pull?out(`${T3}${encodeURI(p.repo)}/${j.pull}`,'T3 Code','out')+out(`${GH}${encodeURI(p.repo)}/pull/${j.pull}`,'GitHub','out'):doors(p,j.chat,j.issue,'out')}</div>`}</li>`}).join('')}</ul>${list.length>7?`<button class="quiet" data-more="${p.id+on}">${all?'Show fewer':`Show all ${list.length}`}</button>`:''}</div></div>`}
// What a page still misses, and the words that let that project's own AI fill it in.
const lacks=p=>[!path(p).length&&['milestones','The plan, as a line of milestones','docs/milestones.md: a table | # | Milestone | You can | State |, 5 to 8 rows. "You can" says what a person can do once it is there. State is "Done, <month>" or "Not done". Show me the ones that are still to come before you save them.'],p.pics.length<3&&['pictures','Three good pictures','docs/showcase/1.jpg, 2.jpg and 3.jpg: run it with made-up data and take three clean screenshots, 1600 x 900, under 1 MB each, the best one first. Nothing private in them.'],!p.board&&['board','A board: what is being built, what waits for you','A board: one open GitHub issue named "BOARD | '+p.name+'". If this project has a .team folder, its board.py --new makes it. If not, give the issue these headings: Goal, Waiting on the owner, Doing now, Next, Done, Watch out. Doing now is a table: Job, Where it stands, Next step, Branch, Thread. Done is a table: When, What, Where.'],!p.news.length&&(p.board&&p.kind==='Games'?['news','What is new to try','Launcher/whats-new.txt: one line for each new thing, its name | what you can do with it, newest first.']:['news','What is new, in plain words','CHANGELOG.md: newest version first, one line for each thing a person can do now that they could not before.'])].filter(Boolean);
const fill=l=>`My progress page (Save Point) reads this project's GitHub by itself. Some of it is still empty. Please fill it in${l.length>1?', one project after the other':''}. Use only what is really in the project, and invent nothing. Leave out names, addresses, keys and other private things.\n\n${l.map(p=>`${l.length>1?`## ${p.name} (${p.repo})\n`:''}${lacks(p).map((x,i)=>`${i+1}. ${x[2]}`).join('\n')}`).join('\n\n')}\n\nOpen a pull request for each project, wait for the checks, and tell me in one line when it's in.`;
function versions(p){
 const l=[...p.releases].reverse().slice(-6);if(!l.length)return '';
 return `<div class="pad"><h2>Newest version: ${e(p.releases[0].name)}</h2><ol class="path" style="padding:0">${l.map(x=>`<li class="on">${e(x.tag||x.name)}<br><span class="dim small">${e(when(x.when))}</span></li>`).join('')}<li class="now">The next one</li></ol></div>`}
// The first one with something in it opens first: pictures of the game go before raw material for it.
const groups={showcase:'Showcase',screenshot:'Screenshots',model:'Model previews',reference:'References',title:'Title art',document:'PDFs',approved:'For stream',all:'All images'};
const group=(items,k)=>items.filter(x=>k==='all'?x.category!=='document':k==='approved'?x.approved:k==='model'?x.model:!x.model&&x.category===k);
// Use only the server's stream view, including when a new photo or a privacy change arrives.
let frame=0,latest='';
function updates(p){
 const images=group(p.media||[],'all').slice(0,12);
 const board=p.board||p.bench,work=board?.paused?[]:(board?.jobs||[]).filter(j=>j.state==='open').map(j=>['Being built',j.title]);
 const lines=[...work,...(p.changes||[]).slice(0,5).map(([title])=>['Recent change',title]),
  ...(p.history||[]).slice(0,3).map(([title])=>['Finished',title])];
 if(!lines.length)lines.push([p.board?.paused?'On hold':'Project update',p.board?.focus||p.line||p.name]);
 return {images,lines}
}
function playUpdates(advance=false){
 const dialog=$('#updates'),p=by(at);
 if(!S.stream||!p){dialog.close();dialog.replaceChildren();return}
 const {images,lines}=updates(p);
 if(!images.length){dialog.close();dialog.replaceChildren();return}
 const first=images[0].src;
 if(!dialog.open||first!==latest)frame=0;else if(advance)frame++;
 latest=first;
 const image=images[frame%images.length],[label,line]=lines[frame%lines.length];
 if(!dialog.open){
  dialog.innerHTML='<img alt=""><div><b></b><span></span><h2></h2></div><button class="btn" data-stop="1">Close</button>';
  dialog.showModal()
 }
 const img=dialog.querySelector('img');
 if(img.getAttribute('src')!==image.src)img.src=image.src;
 dialog.querySelector('b').textContent=p.name+' · '+(image.model?'Model preview':groups[image.category]||'Gallery')+' · '+when(image.time);
 dialog.querySelector('span').textContent=[agents(p),label].filter(Boolean).join(' · ');
 dialog.querySelector('h2').textContent=line
}
setInterval(()=>{if($('#updates').open)playUpdates(true)},12000);
function gallery(p){
 const items=p.media||[],whole=p.board&&p.kind==='Games';
 // On a game's page this is the one place for pictures, so the project's own showcase is a part of it. It opens on the newest screenshots.
 const show=whole?(by(p.id)||p).pics.map(src=>({src,own:true})):[];
 if(!items.length&&!show.length&&(S.stream||p.kind!=='Games'))return '';
 const match=k=>k==='showcase'?show:group(items,k);
 const tabs=Object.keys(groups).filter(k=>match(k).length),active=tabs.includes(open.filter)?open.filter:tabs.find(k=>!['showcase','title'].includes(k))||tabs[0];
 const list=match(active),full=!!open.gallery,few=whole?5:4,shown=full?list:list.slice(0,few),wall5=whole&&!full&&active!=='document';
 const toggle=list.length>few?`<button class="btn" data-expand="1" aria-expanded="${full}">${full?'Show fewer':'View all '+list.length}</button>`:'';
 return `<div class="pad library" id="at-pics"><div class="head"><h2>Gallery</h2><div class="row">
 ${S.stream&&match('all').length?'<button class="btn" data-play="1">Play updates</button>':''}
 ${!S.stream?'<button class="btn" data-import="1" aria-expanded="'+!!open.import+'">Add files</button>':''}
 ${toggle}</div></div>
 ${!S.stream&&open.import?`<div class="upload"><label>Import as <select id="category"><option value="reference">Reference</option><option value="screenshot">Screenshot</option><option value="title">Title art</option></select></label>
 <input type="file" id="library-files" accept="image/jpeg,image/png,image/webp,application/pdf" multiple>
 <p class="dim small">PNG, JPG, WebP or PDF up to 32 MB each. PDFs stay private. New title art replaces the sidebar image.</p></div>`:''}
 ${!S.stream&&setup.gallery?`<p role="status">${e(setup.gallery)}</p>`:''}
 ${p.waits?'<p class="dim small">More is on GitHub. Save Point reached its limit for today, which keeps you inside GitHub’s free allowance. The rest comes by itself.</p>':''}
 ${tabs.length?`<div class="filters">${tabs.map(k=>`<button data-filter="${k}" aria-pressed="${k===active}">${groups[k]} <span>${match(k).length}</span></button>`).join('')}</div>`:''}
 ${!S.stream&&items.length&&!wall5&&active!=='showcase'?`<p class="dim small">${!p.stream?'This game is hidden on stream. Enable it in Settings when ready. ':''}${match('model').length?'Model previews are approved automatically. Use Undo to hide one. Other images need approval.':'Only images you approve here can appear in the stream gallery.'}</p>`:''}
 ${!items.length&&!show.length?'<p class="dim">Add reference art, screenshots or a PDF to start this gallery.</p>':''}
 ${active==='document'?`<div class="documents">${shown.map(x=>`<a href="${e(x.src)}" target="_blank" rel="noopener"><b>PDF</b><span>${e(x.name)}<small>${e(when(x.time))}</small></span> ↗</a>`).join('')}</div>`:
 wall5?`<div class="pics ${shown.length<5?'few':'wall'}" style="--n:${Math.max(2,shown.length)}">${shown.map((x,i)=>`<button data-big="${e(x.src)}" aria-label="${e(groups[active])}, picture ${i+1}, larger"><img src="${e(x.src)}" alt="" loading="lazy">${x.time?`<span>${e(when(x.time))}</span>`:''}</button>`).join('')}</div>`:
 `<div class="plates">${shown.map((x,i)=>`<div><button class="plate" data-big="${e(x.src)}" aria-label="Open ${e(x.name||'image '+(i+1))}"><img alt="" loading="lazy" src="${e(x.src)}"></button>
 ${S.stream||x.own?'':`<b title="${e(x.name)}">${e(x.name)}</b><span class="small dim">${e(when(x.time))}</span>
 ${x.canShare||x.approved?`<button class="quiet" data-approve="${x.id}" aria-pressed="${x.approved}">${x.approved?'✓ Approved · Undo':'Approve for stream'}</button>`:'<span class="tagoff">Private</span>'}`}</div>`).join('')}</div>`}
 ${full&&toggle?`<div class="fold">${toggle}</div>`:''}</div>`
}
let slides=[],position=0;
function enlarge(src,move=0){
 const modal=$('#big'),p=by(at);if(!p)return;
 if(src){
  const filter=document.querySelector('[data-filter][aria-pressed=true]')?.dataset.filter;
  slides=src.startsWith('/library/')?group(p.media,filter).map(x=>x.src):p.pics;
  if(!slides.includes(src)&&src.startsWith('/library/'))slides=group(p.media,'all').map(x=>x.src);
  position=slides.indexOf(src)
 }
 if(!slides.length||position<0)return;
 position=(position+move+slides.length)%slides.length;
 const here=slides[position],label=p.media?.find(x=>x.src===here)?.name;
 modal.innerHTML=`<img src="${e(here)}" alt="${e(label||'Gallery picture')}"><div class="viewer"><button class="btn" data-move="-1" aria-label="Previous image">←</button><span role="status">${label?e(label)+' · ':''}${position+1} / ${slides.length}</span><button class="btn" data-move="1" aria-label="Next image">→</button><button class="btn" data-close="1">Close</button></div>`;
 if(!modal.open)modal.showModal();else modal.querySelector('[data-move="'+move+'"]')?.focus()
}
document.addEventListener('keydown',ev=>{if($('#big').open&&['ArrowLeft','ArrowRight'].includes(ev.key)){ev.preventDefault();enlarge('',ev.key==='ArrowLeft'?-1:1)}});
async function importFiles(files){
 const id=at,category=$('#category').value;let bad=0;
 setup.gallery='Importing…';draw();
 for(const file of files)try{
  if(file.size>32*1024*1024||!(await fetch('/api/import',{method:'POST',headers:{'X-Savepoint':'import','X-Project':id,'X-Name':encodeURIComponent(file.name),'X-Category':category},body:file})).ok)bad++
 }catch{bad++}
 if(id!==at||S.stream)return;
 setup.gallery=bad?`${bad} files couldn’t be added. Check the format, size and connection.`:'Added to your private gallery. Identical files appear once.';
 open.filter=files.every(f=>/\.pdf$/i.test(f.name))?'document':'all';open.import=!!bad;poll(true)
}
function noteLink(x,i,p){
 if(x.url.startsWith('https:'))return out(x.url,e(x.name),'');
 const link=`<a class="btn" href="${e(x.url)}" title="Open in ${x.url.startsWith('drift:')?'Drift':'Obsidian'}">${e(x.name)}</a>`;
 return x.page?`<div class="note-link">${link}<button class="btn" data-show="${i}" data-of="${p.id}" aria-label="Present ${e(x.name)} in Save Point" title="Present in Save Point">▶</button></div>`:link
}
function project(p){
 if(p.kind==='Games'&&open.factory===p.id)return Factory.page(p);
 if(S.stream&&p.kind==='Games'){
  const recent=group(p.media||[],'all').slice(0,3).map(x=>x.src);
  if(recent.length)p={...p,pics:[...recent,...p.pics]}
 }
 // Give a new game a cover before it has a showcase. Only images visible in this view qualify.
 const front=cover(p),b=p.board||p.bench,m=path(p),done=m.filter(x=>x.done).length,now=m.findIndex(x=>!x.done),[state,off]=live(p),focus=p.board?.focus;
 const bad=!S.stream&&(p.problems.repo||p.problems.board||p.problems.changes||p.problems.milestones);
 const factory=p.kind==='Games'?`<button class="btn main factory-enter" data-factory="enter">${Factory.icon} Game Factory</button>`:'';
 const since=(p.board?.session||'').replace(/(\d{4}-\d\d-\d\d)( \d\d:\d\d)?/,(_,d)=>short(d));
 let links='';
 if(!S.stream){const l=[...(p.lead?[['Lead’s chat',p.lead]]:[]),...(p.home?[['Open it',p.home]]:[]),...(p.releases.length&&p.repo?[['Download',`${GH}${encodeURI(p.repo)}/releases/latest`]]:[]),...(p.issue?[['GitHub board',`${GH}${encodeURI(p.repo)}/issues/${p.issue}`]]:p.ok&&p.repo?[['GitHub',GH+encodeURI(p.repo)]]:[])];
  links=`<button class="btn" data-edit="${p.id}" aria-expanded="${open.edit===p.id}">Edit this page</button>${p.links.map((x,i)=>noteLink(x,i,p)).join('')}${l.map(([n,u])=>out(u,e(n),'')).join('')}`}
 const steps=m.length?`<div class="steps"><h2>${done} of ${m.length} ${p.milestones.length?'milestones':'steps'} done</h2><ol class="path">${m.map((x,i)=>`<li class="${x.done?'on':i===now?'now':''}"><small>${x.done?'Done':i===now?(busy(p)?'Working on this':'Next'):i===now+1&&busy(p)?'Next':'Later'}</small>${e(stepName(x))}</li>`).join('')}</ol></div>`:'';
 let h=pics(!p.pics.length&&front?{...p,pics:[front]}:p,p.kind!=='Games').replace('class="hero ',`class="hero ${p.board&&p.kind==='Games'?'game ':''}`)+`<div class="title"><p class="state ${off?'off':''}">${e([state,agents(p)].filter(Boolean).join(' · '))}</p><h1>${e(p.name)}</h1><p>${e(tagline(p))}</p>${p.shared?`<p class="crewmates">${MATES}${e(together(p))}</p>`:''}${since?`<p>${e(since)}</p>`:''}</div>${links||factory?`<div class="links">${links}${factory}</div>`:''}${steps}</div></div>`;
 if(bad&&!S.preview)h+=`<div class="pad"><p class="tagoff">${e(why(bad))} ${p.saved?'You see the last good copy.':''} <button class="quiet" data-go="setup">Open settings</button></p></div>`;
 if(!S.stream&&open.edit===p.id)h+=`<div class="pad">${edit(p)}</div>`;
 const game=p.board&&p.kind==='Games';
 if(game)h+=play(p);
 if(!game&&p.board&&p.board.asks.length)h+=`<div class="pad yours"><h2>${S.stream?'Being decided':`${count(p.board.asks.length,'question')} for you`}</h2>${askList(p.id)}${sendBar(p.id)}</div>`;
 const app=!p.board||p.kind!=='Games',about=app&&p.about&&(p.about.points.length||p.about.intro.length>90)?`<h2>What it does</h2>${p.about.intro&&p.about.intro!==p.line?`<p class="dim" style="max-width:70ch;margin-top:6px">${e(p.about.intro)}</p>`:''}`:'',points=about?p.about.points.map(([t,x])=>`<li><b>${e(t)}</b>${x?`<span class="dim">${e(x)}</span>`:''}</li>`).join(''):'';
 const news=p.news.length?[app?'What’s new':'New to try',p.news,x=>x]:about?null:p.history.length?['Finished lately',p.history.slice(0,5),short]:p.changes.length?['What changed',p.changes,when]:null,newest=p.releases[0];
 const today=(focus&&p.line?`<div><h2>Right now</h2><p>${e(focus)}</p></div>`:'')+(m[now]?.can?`<div><h2>Next you can</h2><p>${e(m[now].can)}</p></div>`:'');
 const beside=today+(news?`<div><h2>${news[0]}</h2>${pairs(news[1],news[2])}${newest&&m.length?`<p class="dim" style="margin-top:10px">Newest release: ${e(newest.name)}, ${e(when(newest.when))}</p>`:''}</div>`:about?`<div>${about}<ul class="list">${points}</ul></div>`:'');
 const work=b?bench(p,b):p.repo?'':`<div><h2>Not connected yet</h2><p class="dim" style="margin-top:8px">${S.stream?'More about this one soon.':'It has no project of its own on GitHub that I know of, so there is no date to show.'}</p></div>`;
 if(!game&&(work||beside))h+=`<div class="pad cols">${work}${beside?`<div class="beside">${beside}</div>`:''}</div>`;
 if(!m.length)h+=versions(p);
 if(news&&about)h+=`<div class="pad">${about}<ul class="points">${points}</ul></div>`;
 h+=pulls(p.id);
 if(!game&&p.pics.length)h+=`<div class="pad"><h2>${p.board?'Latest pictures':'Pictures'}</h2>${wall(p)}</div>`;
 if(!game)h+=gallery(p)+soundsOf(p);
 if(!S.stream&&!game&&p.board&&!p.board.asks.length)h+=`<div class="pad"><h2>Questions for you</h2>${askList(p.id)}</div>`;
 const thin=!S.stream&&p.repo&&p.ok?lacks(p):[];
 if(thin.length)h+=`<div class="pad"><div class="more"><div><h3>This page can show more</h3><p class="dim">Still missing: ${thin.map(x=>e(x[1][0].toLowerCase()+x[1].slice(1))).join('; ')}. This project’s own AI can make that, and it shows up here by itself.</p></div><button class="btn main" data-fill="${p.id}">Copy the message for its AI</button></div></div>`;
 return h+foot()
}
// Some plans only number their milestones. Then what you can do there is the better name.
const stepName=x=>/^\W*\d+\s*(?:[-–—]\s*\d+)?\W*$/.test(x.title)&&x.can?x.can:x.title;
const note=s=>Factory.meaningful(s||'');
const go=(u,t)=>`<a class="btn gh icon" href="${e(u)}" target="_blank" rel="noopener noreferrer" aria-label="${e(t)}" title="${e(t)}"><i></i></a>`;
// A game with a board: what you have to do, what is being built, what you can try, and what is finished. In that order.
function play(p){
 const b=p.board,mineOnly=!S.stream,hold=b.paused,of=k=>b.jobs.filter(j=>(hold?'hold':j.state)===k),now=of('open'),parked=of('hold'),news0=since(p),isNew=j=>!!news0?.built.has(j.id),ready=of('sent').sort((a,b)=>isNew(b)-isNew(a));
 const questions=b.asks.length,n=asks(p.id).filter(yours).length,issue=j=>p.repo&&j.issue?GH+encodeURI(p.repo)+'/issues/'+j.issue:'';
 const more=(k,l,some)=>l.length>some?`<button class="quiet" data-more="${p.id+k}">${open['jobs'+p.id+k]?'Show fewer':`Show all ${l.length}`}</button>`:'',cut=(k,l,some)=>open['jobs'+p.id+k]?l:l.slice(0,some);
 const tile=(k,c,x,t)=>`<button class="${c}" data-jump="at-${k}"><b>${x}</b>${t}</button>`;
 let h=`<nav class="pad glance" aria-label="On this page">${tile('ask','sent',mineOnly?n:questions,S.stream?'Being decided':n===1?'Needs you':'Need you')}${hold?tile('now','hold',parked.length,'On hold'):tile('now','open',now.length,'Being built')}${tile('try','try',ready.length,S.stream?'Waiting for a test':'Ready to try')}${tile('done','done',p.history.length,'Finished')}${news0?.say?`<p class="since"><b>Since ${e(low(away.t))}</b> ${e(news0.say)}</p>`:''}</nav>`;

 // 1. You
 const you=!questions&&!mineOnly?'':`<section class="pad yours" id="at-ask"><h2>${S.stream?'Being decided':questions?n||hold?`${count(questions,'question')} for you`:'All answered':'Nothing needs you right now'}</h2>${questions?askList(p.id)+sendBar(p.id):''}
  ${mineOnly&&p.told?.length?`<div class="told">${fold('told '+p.id,'Your earlier answers')}${!open['fold told '+p.id]?'':`<p class="dim">These questions are no longer on the board.</p><ul class="list">${p.told.map(x=>`<li><b>${e(x.question)}</b><span>${e(x.answer)}</span><span class="dim small">${e(when(x.at))}${x.copied?'':' · never copied for the Lead'}</span></li>`).join('')}</ul>`}</div>`:''}</section>`;
 // Viewers came for the work and the pictures. Your questions go below that.
 if(mineOnly)h+=you;

 // 2. The team. A job whose next step waits for the owner says so, and comes first.
 const turn=j=>/\bowner\b/i.test(note(j.assignment?.next)),cards=[...now].sort((a,b)=>turn(b)-turn(a));
 const card=j=>{const w=j.assignment,next=note(w?.next),stands=note(w?.status),your=turn(j);
  return `<article class="job ${your?'turn':''} ${j.hidden||j.secret?'isoff':''}"><h3>${e(j.title)}</h3>${stands?`<p><small>Now</small>${e(stands)}</p>`:''}${next?`<p class="next"><small>${your?'Next, needs you':'Next'}</small>${e(next)}</p>`:''}
   ${mineOnly?`<div class="foot">${j.chat?out(j.chat,'T3 Chat',''):''}${issue(j)?go(issue(j),`${j.title} on GitHub`):''}${eye(j)}</div>`:''}</article>`};
 const plan=path(p),step=plan.find(x=>!x.done);
 const idle=`<p class="dim">${hold?'This game is on hold.':`Nobody is on a job right now.${step?` Next on the plan: ${e(stepName(step))}${/[.!?]$/.test(stepName(step))?'':'.'}`:''}`}</p>${mineOnly&&p.lead?`<p class="row">${out(p.lead,'Lead’s chat','')}</p>`:''}`;
 if(!mineOnly)h+=gallery(p);
 h+=`<section class="pad" id="at-now"><div class="head"><h2>${hold?'On hold':'Being built now'}</h2>${b.jobs.length?picker():''}</div>
  ${b.focus?`<p class="aim"><b>Goal right now</b> ${e(b.focus[0].toUpperCase()+b.focus.slice(1))}</p>`:''}
  <div class="floor">${cards.length?`<div class="crew">${cards.map(card).join('')}</div>`:idle}
  ${parked.length?`${hold?'':'<h3 class="sub">Parked</h3>'}<ul class="list rows">${cut('hold',parked,6).map(j=>`<li class="${j.hidden||j.secret?'isoff':''}"><div><b>${e(j.title)}</b>${note(j.assignment?.next)?`<span class="dim">Next: ${e(note(j.assignment.next))}</span>`:''}${eye(j)}</div>${mineOnly&&issue(j)?go(issue(j),`${j.title} on GitHub`):''}</li>`).join('')}</ul>${more('hold',parked,6)}`:''}</div></section>`;
 if(mineOnly)h+=gallery(p)+soundsOf(p);

 // 3. Built, and waiting for a test
 if(ready.length||!hold)h+=`<section class="pad" id="at-try"><div class="head"><h2>${S.stream?'Built, waiting for a test':'Ready to try'}</h2></div>
  <p class="dim">${!ready.length?'Nothing is waiting for a test.':S.stream?'Built, but not fully tested yet.':'Built, but not signed off. Try them in the game and tell the Lead what’s wrong.'}</p>
  ${mineOnly&&ready.length>10?`<div class="nudge"><p><b>${ready.length} is a long list.</b> The team aims for 5 or fewer. The Lead can test these first and leave you only what needs your eyes.</p><button class="btn" data-check="${p.id}">${p.lead?'Copy the request and open the chat':'Copy the request'}</button></div>`:''}
  ${ready.length?`<ul class="list rows two">${cut('sent',ready,8).map(j=>`<li class="${j.hidden||j.secret?'isoff':''}"><div><b>${e(j.title)}${isNew(j)?' <i class="new">New</i>':''}</b>${note(j.assignment?.next)?`<span class="dim">Look at: ${e(note(j.assignment.next))}</span>`:''}${eye(j)}</div>${mineOnly&&issue(j)?go(issue(j),`${j.title} on GitHub`):''}</li>`).join('')}</ul>${more('sent',ready,8)}`:''}</section>`;

 if(!mineOnly)h+=you;

 // 4. Finished, and what it adds up to
 // The same day is named once.
 let last='';const done=cut('done',p.history,8).map(([t,d])=>{const day=d!==last?short(last=d):'';return `<li><time>${e(day)}</time><b>${e(t)}</b></li>`}).join('');
 const can=step?.can&&stepName(step)!==step.can?`<div><h2>Next you can</h2><p>${e(step.can)}</p></div>`:'',news=p.news.length?`<div><h2>New to try</h2>${pairs(p.news)}</div>`:'';
 h+=`<section class="pad cols" id="at-done"><div><h2>Finished</h2>${done?`<ul class="list log">${done}</ul>${more('done',p.history,8)}`:'<p class="dim">Nothing is checked off yet.</p>'}</div>${can||news?`<div class="beside">${can}${news}</div>`:''}</section>`;
 return h
}
// One big picture with four beside it, and the rest in pairs below. The cover is at the top of the page already, so it stays out when the others fill the wall.
function wall(p){
 const all=p.pics.map((x,i)=>[x,i]),few=all.length<5,rest=all.slice(1),l=rest.length>4&&rest.length%2?rest:all;
 return `<div class="pics ${few?'few':'wall'}" style="--n:${Math.max(2,l.length)}">${l.map(([x,i],k)=>`<button class="${k>4?'wide':''}" data-big="${e(x)}" aria-label="${e(p.name)}, picture ${i+1}, larger"><img src="${e(x)}" alt="" loading="lazy"></button>`).join('')}</div>`
}
// Everything on a project's page that is the owner's to change.
function edit(p){
 return `<form class="form edit" id="edit" data-id="${p.id}"><div class="two"><div><label for="e-name">Name</label><input id="e-name" maxlength="60" value="${e(p.name)}" required></div><div><label for="e-kind">Kind</label><select id="e-kind">${['Games','Apps','Websites and tools'].map(k=>`<option ${k===p.kind?'selected':''}>${k}</option>`).join('')}</select></div></div>
 <div><label for="e-line">What it is, in one line</label><input id="e-line" maxlength="140" value="${e(p.ownLine)}" placeholder="${e(p.line||'Empty: the line comes from GitHub')}">${p.oldLine?`<p class="dim small">From before: “${e(p.oldLine)}”. It isn’t shown, because it may have come from GitHub. <button type="button" class="btn" id="e-old" data-line="${e(p.oldLine)}">Use this line</button></p>`:''}</div>
 <div><label for="e-with">Who builds this with you</label><input id="e-with" maxlength="400" value="${e((p.with||[]).join(', '))}" placeholder="Names, with commas. Empty: only you" autocomplete="off"><p class="dim small">Marks it as a shared project. On stream it only says “Built together”, without the names.</p></div>
 <div><div class="head"><b>Pictures</b><button type="button" class="btn" data-find="${p.id}" data-on="${p.find?0:1}" aria-pressed="${p.find}">${p.find?'Finds them by itself':'Only the ones I pick'}</button></div><p class="dim small">It looks in the project on GitHub, then on its website. The first one is the cover.</p>
 <div class="pick">${p.gallery.map(x=>`<div class="${x.off?'gone':''}"><img src="${e(x.src)}" alt=""><button type="button" class="quiet" data-first="${e(x.name)}" ${x.src===p.pics[0]?'disabled':''}>${x.src===p.pics[0]?'Cover':'Make cover'}</button><button type="button" class="quiet" data-off="${e(x.name)}">${x.mine?'Delete':x.off?'Show':'Hide'}</button></div>`).join('')}<label class="add"><input type="file" id="e-pic" accept="image/png,image/jpeg,image/webp" multiple><span>Add pictures</span></label></div><p class="dim small">You can also paste a screenshot here with Ctrl+V.</p></div>
 <div><label for="e-lead">The Lead’s chat in T3 Code</label><input id="e-lead" value="${e(p.ownLead)}" placeholder="https://app.t3.codes/threads/…" autocomplete="off"><p class="dim small">In T3 Code, use Copy link in the thread’s menu, then paste it here.</p></div><div><label for="e-links">Links, one per line</label><textarea class="box" id="e-links" rows="4" placeholder="Storyboard | drift://open?page=…">${e(p.links.map(l=>l.name+' | '+l.url).join('\n'))}</textarea><p class="dim small">A name, a line, then the address. In Drift, right-click a page and pick Copy link. Drift links open on a computer that has Drift.</p></div><div class="row"><button class="btn main">Save</button><button type="button" class="btn" data-edit="${p.id}">Close</button></div>${say('e')}</form>`}
const why=x=>({setup:'Save Point has no GitHub key yet.',none:'No GitHub project is linked.',missing:'The GitHub key can’t see this project.',access:'The GitHub key isn’t allowed to read this, or it has expired.',board:'Its board on GitHub is closed or gone.',format:'The board has a heading I can’t read.',busy:'GitHub asked for a short break.',network:'GitHub can’t be reached right now.'}[x]||'Something couldn’t be read.');
const say=k=>setup[k]?`<p class="say ${setup[k][1]?'bad':''}" role="status">${e(setup[k][0])}</p>`:'';
// The words are the same as state() in team/pcs.py: change both.
const lastSeen=p=>p.seen?'Last seen '+low(p.seen):'Never seen';
function pcState(p){
 const over=p.until&&Date.parse(p.until)<=Date.now(),says=over?'pause':p.says,on=p.seen&&Date.now()-Date.parse(p.seen)<15e5,busy=p.jobs.length;
 const till=p.until&&!over?` until ${low(p.until)}`:'';
 if(says==='off')return ['Off','','Not for building.'];
 if(says==='pause')return !busy?['Yours','mine','Paused. Nothing from the team runs here.']:on?['Saving','wait','You asked for it back. It’s putting its work away.']:['Look at it','bad',`${lastSeen(p)}, and it never said its work is saved.`];
 return !on?['Offline','bad',`${lastSeen(p)}. Is it awake, with T3 Code open?${busy?' These were still open there:':''}`]:busy?['Working','on',`Building${till}.`]:['Ready','on',`It may build${till}.`]
}
function pcLink(p){
 if(p.main)return 'The Lead works here, and sends work to the others.';
 if(!p.link)return 'No T3 Code link written down, so work has to be started on that PC itself.';
 const n=Math.ceil((Date.parse(p.link+'T12:00:00Z')-Date.now())/DAY);
 return n<1?'The T3 Code link has run out. Make a new one to send it work.':`Linked in T3 Code, so the Lead can send it work. ${n>5?`${n} days left.`:`Only ${count(n,'day')} left: renew it.`}`
}
const PCADD=['On the new computer, install T3 Code, sign in, and open the game’s folder.','Start a chat there and say: “Add this PC to my list as Laptop.” Use any short name.','To let the Lead start work on it from your main PC: in T3 Code on both, open Settings, Labs, and turn on Linked environments. Then on the main PC open Settings, Environments, Linked environments, and pair them.','It starts paused. Say it may build when you want it to.'];
function pcs(){
 const l=S.pcs?.list||[],n=S.pcs?.issue,bad=S.pcs?.problem;
 return `<section id="pcs"><div class="head"><h2>Your computers</h2>${n?out(`${GH}${encodeURI(S.pcs.repo)}/issues/${n}`,'GitHub',''):''}</div><p class="dim">${l.length?'Which ones build for you right now. Hand one over when you don’t need it, and take it back when you do: another one finishes the work.':'No list yet. Add the PC you’re on first, then any others.'}</p>${bad?`<p class="tagoff">${e(why(bad))} You see the last good copy.</p>`:''}
 ${l.map((p,i)=>{const [w,c,t]=pcState(p),mine=w==='Yours'||w==='Off',wait=w==='Saving'||w==='Look at it';
 return `<div class="pc"><div class="pc-top"><b>${e(p.name)}</b><span class="lamp ${c}">${w}</span><span class="dim small">${p.main?'Main PC':'Helper'}</span></div><div><p>${e(t)}</p>${p.jobs.length?`<ul class="pc-jobs">${p.jobs.map(j=>`<li>${e(j)}</li>`).join('')}</ul>`:''}<p class="dim small">${p.has.map(([k,v])=>e(k==='System'||k==='Graphics'?v:k==='Free disk'?v+' free':k+' '+v)).join(' · ')||'It hasn’t said what it can do yet.'}</p><p class="dim small">${e(pcLink(p))}</p></div><div class="pc-do"><button class="btn ${mine?'main':''}" data-pc="${i}" data-say="${mine?'go':wait?'now':'pause'}">${mine?'Let it build':wait?'Ask again':'I need it back'}</button>${wait||w==='Working'?(p.chat?out(p.chat,'T3 Code','out'):''):''}</div></div>`}).join('')}
 <p class="say" id="pcsay" role="status"></p>
 <details ${l.length?'':'open'}><summary>Add another computer</summary><ol class="how">${PCADD.map(x=>`<li>${x}</li>`).join('')}</ol><p class="dim small">Three, four or more is fine. T3 Code’s own free link, T3 Connect, covers three machines. After that, use your home network or Tailscale.</p></details>
 <p class="dim small">“Ready” and “Working” mean it checked in during the last 25 minutes. This page can’t wake a sleeping PC.</p></section>`}
function thinOnes(){
 const l=S.projects.filter(p=>p.repo&&p.ok&&lacks(p).length);if(!l.length)return '';
 return `<section><h2>Pages that can show more</h2><p class="dim">${e(l.map(p=>p.name).join(', '))}. Something is missing on GitHub for ${l.length===1?'this one':'these'}: milestones, pictures, a board or what’s new. One message lets your AI fill them all in.</p><p style="margin-top:14px"><button class="btn main" data-fill="all">Copy the message</button></p></section>`}
function settings(){
 const gh='https://github.com/settings/personal-access-tokens/new';
 return `<div class="pad" style="max-width:940px">
 ${pcs()}
 ${thinOnes()}
 <section><h2>What viewers see</h2><p class="dim">“Go on stream” hides everything you switch off here, plus notes, settings and answers you typed.</p>
 ${S.projects.map(p=>`<div class="set"><div><b>${e(p.name)}</b><br><span class="dim small">${p.repo?(p.ok||S.preview?'Saved '+e(low(p.saved)):e(why(p.problems.repo))):'No GitHub project linked'}</span></div><button class="btn" data-air="${p.id}" data-on="${p.stream?0:1}" aria-pressed="${p.stream}">${p.stream?'On stream':'Hidden on stream'}</button><button class="quiet" data-edit="${p.id}">Edit page</button><button class="quiet" data-drop="${p.id}">${open['drop'+p.id]?'Sure? Take it off the page':'Remove'}</button></div>`).join('')}</section>
 ${S.left?.length?`<section><h2>Still hidden on stream</h2><p class="dim">You hid these, and they aren’t open anymore. They stay off stream, and so does what names them, until you show them again.</p>${S.left.map(x=>`<div class="set"><div><b>${e(x.title||'Something you hid earlier')}</b>${x.from?`<br><span class="dim small">${e(x.from)}</span>`:''}</div><button class="btn" data-back="${x.id}">Show on stream</button></div>`).join('')}</section>`:''}
 <section><h2>Words that never show on stream</h2><p class="dim">Names, places or story secrets, one per line. Any line with one of these words disappears on stream. Pictures aren’t checked.</p><div class="form"><textarea class="box" id="words" rows="5" aria-label="Words that never show on stream">${e(S.words.join('\n'))}</textarea><div><button class="btn main" id="savewords">Save words</button></div>${say('w')}</div></section>
 <section><h2>Add a game, app or website</h2><p class="dim">It only needs a project on your GitHub. It starts hidden on stream.</p><div class="set"><div><b>New GitHub projects</b><br><span class="dim small">${S.auto?'A project you work on shows up here by itself.':'You add each one yourself.'}</span></div><button class="btn" id="auto" aria-pressed="${S.auto}">${S.auto?'Added by themselves':'Add them by themselves'}</button></div><form class="form" id="add"><div><label for="a-repo">GitHub project</label><input id="a-repo" name="repo" list="others" autocomplete="off" required pattern="[A-Za-z0-9._\\-]+"><datalist id="others">${S.others.map(x=>`<option value="${e(x)}">`).join('')}</datalist></div><div><label for="a-name">Name on the page</label><input id="a-name" name="name" maxlength="60" required></div><div><label for="a-kind">Kind</label><select id="a-kind" name="kind"><option>Games</option><option selected>Apps</option><option>Websites and tools</option></select></div><div><button class="btn main">Add it</button></div>${say('a')}</form></section>
 <section><h2>On your other computers and your phone</h2><p class="dim">${S.local?'This copy runs on this computer only, so only this computer can open it. To have it everywhere, it moves to a server that is always on, with a sign-in in front. The steps are in its README.':'Open this same address there and sign in. Then make it an app: on a computer or Android phone press “Get the app” at the top, on an iPhone tap Share, then Add to Home Screen.'}</p></section>
 <section><h2>GitHub key</h2><p class="dim">Save Point can only read, never change anything. The key stays on your server.</p><ol class="how"><li>Open <a class="link" href="${gh}" target="_blank" rel="noopener">GitHub’s new key page</a> and name the key Save Point.</li><li>Under Repository access, pick All repositories. New projects then work by themselves.</li><li>Under Permissions, add Contents, Issues and Pull requests. Leave all three on Read-only.</li><li>Press Generate token, copy it, and paste it here.</li></ol><form class="form" id="connect"><div><label for="token">New key</label><input id="token" type="password" autocomplete="off" spellcheck="false" placeholder="github_pat_…" ${S.preview?'disabled':''}></div><div><button class="btn main" ${S.preview?'disabled':''}>Connect</button></div>${S.preview?'<p class="dim">Off in the preview.</p>':say('k')}</form></section></div>`+foot()
}
function draw(top,quiet){
 if(!S)return;
 if($('#updates').open)playUpdates();
 if($('#big').open){
  const p=by(at),available=new Set([...(p?.pics||[]),...(p?.media||[]).map(x=>x.src)]);
  if(slides.some(src=>!available.has(src))){$('#big').close();$('#big').replaceChildren();slides=[]}
 }
 if(!['today','setup','sounds'].includes(at)&&!by(at)||S.stream&&['setup','sounds'].includes(at))at='today';
 if(S.stream||at!=='sounds'&&!by(at)?.sounds)soundLeave();
 $('#air').className='btn'+(S.stream?' air':'');$('#air').textContent=sure?'Sure? Show everything':S.stream?'On stream':'Go on stream';$('#air').setAttribute('aria-pressed',S.stream);
 $('#setup').hidden=S.stream;$('#get').hidden=!ask;$('#air').hidden=!!S.guest;
 notice();slots();
 const html=at==='today'?today():at==='setup'?settings():at==='sounds'?soundPage():project(by(at)),n=S.stream?0:left();
 document.title=n?`(${n}) Save Point`:'Save Point';
 // News that changes nothing on this page leaves it alone: open menus, the mouse and what you read stay where they are.
 const core=x=>x.replace(/<footer>.*?<\/footer>/s,'');
 if(quiet&&!$('#studio-scene')&&core(html)===core(drawn)){if(html!==drawn&&$('#main footer'))$('#main footer').outerHTML=html.match(/<footer>.*?<\/footer>/s)[0];drawn=html;return}
 drawn=html;
 const y=scrollY,was=$('#main').contains(document.activeElement)&&typing()?document.activeElement:null,spot=was&&(()=>{try{return [was.selectionStart,was.selectionEnd]}catch{}})();
 const factoryFocus=document.activeElement?.closest?.('.studio-game,.studio-home')?document.activeElement.id:'';
 Factory.stop();
 $('#main').innerHTML=html;
 Factory.peek();soundPaint();
 if($('#studio-scene'))Factory.mount(at==='today'?null:by(at));
 if(factoryFocus)document.getElementById(factoryFocus)?.focus({preventScroll:true})
 for(const f of document.querySelectorAll(FORMS))for(const [id,v] of Object.entries(typed[formOf(f)]||{})){const x=document.getElementById(id);if(x)x.value=v}
 // Whoever is typing goes on in the same place.
 const same=was&&!top&&(was.id?document.getElementById(was.id):was.dataset.t&&document.querySelector(`[data-t="${was.dataset.t}"]`)||was.dataset.w&&document.querySelector(`[data-w="${was.dataset.w}"]`));if(same){same.focus({preventScroll:true});try{if(spot?.[0]!=null)same.setSelectionRange(...spot)}catch{}}
 scrollTo(0,top?0:y)
}
function notice(){
 const stale=!S.preview&&S.checked&&Date.now()-Date.parse(S.checked)>S.every*3,m=!online?'Can’t reach your server. You see the last page it sent.':stale&&!S.stream?`GitHub was last read ${low(S.checked)}. Check the key in Settings.`:'';
 $('#alert').innerHTML=m?`<p class="bar2">${e(m)}</p>`:'';
}
const typing=()=>document.activeElement?.matches?.('textarea,input,select');
let turn=0;
// Everything that belongs to the page you leave.
const fresher=()=>{shot=0;setup={};open.edit='';open.filter='';open.gallery=open.import=false;delete typed.connect};
const placeNow=(y=0)=>({at,factory:open.factory||'',y});
function move(change){clearTimeout(resting);soundLeave();Factory.stop();memory?.replaceState(placeNow(scrollY),'');change();memory?.pushState(placeNow(),'');draw(true)}
addEventListener('popstate',ev=>{const s=ev.state||{};if(!S)return;clearTimeout(resting);Factory.stop();at=s.at||'today';open.factory=s.factory||'';fresher();draw(true);scrollTo(0,s.y||0)});
// A browser doesn't keep what is written while the page closes, so the place is kept a moment after you scrolled.
let resting;addEventListener('scroll',()=>{clearTimeout(resting);resting=setTimeout(()=>{if(S)memory?.replaceState(placeNow(scrollY),'')},150)},{passive:true});
if(memory)memory.scrollRestoration='manual';

// What the team did while you were away. The browser keeps how each game stood when you last touched this page. Never on stream.
const AWAY=45*6e4,LAST='savepoint-last';let away=null,touched=0,last=null;
const stand=()=>Object.fromEntries(S.projects.filter(p=>p.board).map(p=>[p.id,{jobs:p.board.jobs.map(j=>[j.id,j.state]),asks:p.board.asks.map(a=>a.id),done:p.history.length}]));
function saveLast(){try{localStorage.setItem(LAST,JSON.stringify({...last,away}))}catch{}}
function welcome(){
 if(S.stream)return;
 try{last=JSON.parse(localStorage.getItem(LAST))}catch{}
 if(last?.t){away=last.away||null;touched=last.t;if(Date.now()-last.t>AWAY)away={t:last.t,games:last.games}}
}
// A hand on the mouse or a key is being here. An open window on a second screen isn't.
function here(ev){
 if(!S||S.stream||document.hidden)return;
 const now=Date.now(),back=touched&&now-touched>AWAY;if(!back&&now-touched<6e4)return;
 if(back&&last?.games)away={t:last.t,games:last.games};
 touched=now;last={t:now,games:stand()};saveLast();
 // Never draw under a finger or a click: that would swallow it. The next look at the server does it then.
 if(back){seen='';if(ev?.type==='pointermove')draw()}
}
// While a button is held down nothing is drawn again, or the click would be lost.
let holding=false;addEventListener('pointerdown',()=>{holding=true});for(const x of ['pointerup','pointercancel','blur'])addEventListener(x,()=>{holding=false});
for(const x of ['pointermove','pointerdown','keydown','wheel'])addEventListener(x,here,{passive:true});
function since(p){
 const was=!S.stream&&away?.games?.[p.id];if(!was||!p.board)return null;
 const old=new Map(was.jobs),asked=new Set(was.asks),jobs=p.board.jobs,built=new Set(jobs.filter(j=>j.state==='sent'&&old.get(j.id)!=='sent').map(j=>j.id));
 const say=[[p.history.length-was.done,n=>`${n} finished`],[built.size,n=>`${n} ready to try`],[jobs.filter(j=>j.state==='open'&&!old.has(j.id)).length,n=>`${n} started`],[p.board.asks.filter(a=>!asked.has(a.id)).length,n=>count(n,'new question')],[(p.media||[]).filter(x=>x.time>away.t&&x.category!=='document').length,n=>count(n,'new picture')]].filter(x=>x[0]>0).map(([n,f])=>f(n)).join(' · ');
 return {built,say}
}
function awayHome(){
 if(S.stream||!away)return '';
 const l=S.projects.map(p=>[p,since(p)]).filter(x=>x[1]?.say);if(!l.length)return '';
 return `<section class="away"><div class="head"><h2>While you were away</h2><span class="dim">Since ${e(low(away.t))}</span><button class="quiet" id="seen-it">Got it</button></div>${l.map(([p,x])=>`<button data-go="${e(p.id)}">${face(p,true)}<b>${e(p.name)}</b><span>${e(x.say)}</span></button>`).join('')}</section>`
}
// Back from the Lead's chat: look at once, and ask GitHub again when the last reading is over a minute old.
const recheck=()=>S&&!S.stream&&!S.preview?post('check',{}):0;
async function back(){if(document.hidden||!S)return;await poll();if(S?.checked&&Date.now()-Date.parse(S.checked)>6e4&&await recheck()===200)poll()}
addEventListener('focus',back);
async function poll(force){
 const n=++turn,mode=air;
 try{
  const r=await fetch('/api/state'+(mode?'?stream=1':''),{signal:AbortSignal.timeout(9000)});if(!r.ok)throw 0;const t=await r.text();
  if(n!==turn||mode!==air)return;
  const was=online;online=true;
  if(force||t!==seen||!was){const x=JSON.parse(t);if(!typing()&&!Object.keys(typed).length&&S?.build&&x.build!==S.build)return location.reload();if(force||!typing()&&!holding){const first=!S;seen=t;S=x;if(first)welcome();draw(false,!force);if(first&&memory?.state?.y)scrollTo(0,memory.state.y)}else notice()}
 }catch{if(n!==turn)return;if(mode!==(S?.stream??mode)){S=null;seen=drawn='';$('#slots').innerHTML='';$('#main').innerHTML='<p class="pad">Can’t reach your server. Trying again.</p>'}else if(S){
  const liveCount=S.projects.some(p=>agents(p));online=false;
  force||liveCount?draw():notice()
 }else drawn='',$('#main').innerHTML='<p class="pad">Can’t reach your server. Trying again.</p>'}
}
// Sends a form. What was typed stays until it's saved, and what was typed meanwhile stays after that too.
async function sends(f,to,body){
 const k=formOf(f),was={...typed[k]},r=await post(to,body);
 if(r===200&&typed[k]){for(const [id,v] of Object.entries(was))if(typed[k][id]===v)delete typed[k][id];if(!Object.keys(typed[k]).length)delete typed[k]}
 return r
}
const saved=k=>typed[k]?['Saved, but not what you typed after that. Press Save again.',1]:['Saved.'];
async function post(to,body){try{const r=await fetch('/api/'+to,{method:'POST',headers:{'Content-Type':'application/json','X-Savepoint':to},body:JSON.stringify(body)});return r.status}catch{return 0}}
const saveAnswer=(id,answer,wait=0)=>{drafts[id]=answer;clearTimeout(sent.get(id));sent.set(id,setTimeout(async()=>{const s=await post('answer',{id,answer});
 if(s===200){S.answers[id]=answer;if(drafts[id]===answer)delete drafts[id]}else{online=s!==0&&online;$('#alert').innerHTML=`<p class="bar2">${s===409?'That question just changed on the board. Reload and answer the new one.':'Your answer isn’t saved yet. Keep this page open and try again.'}</p>`}},wait))};
async function copy(b,t,ok){let good=true;try{await navigator.clipboard.writeText(t)}catch{const x=document.createElement('textarea');x.value=t;document.body.append(x);x.select();good=document.execCommand('copy');x.remove()}b.textContent=good?ok:'Couldn’t copy here';return good}
document.addEventListener('click',async ev=>{
 if(ev.target.closest('[data-stop]'))return $('#updates').close();
 if(ev.target.closest('#big')){
  const move=ev.target.closest('[data-move]')?.dataset.move;
  if(move)enlarge('',Number(move));else if(!ev.target.closest('.viewer')||ev.target.closest('[data-close]'))$('#big').close();
  return
 }
 if(ev.target.closest('dialog'))return;
 const b=ev.target.closest('button');if(!b||!S)return;const d=b.dataset;
 if(await soundClick(b,d))return;
 if(d.factory){
  if(d.factory==='toggle'){
   const state=open.studios.home;state.expanded=!state.expanded;draw();
   const toggle=$('#studio-toggle');toggle.focus({preventScroll:true});
   if(!state.expanded)toggle.scrollIntoView({block:'nearest'})
  }
  else if(d.factory==='enter'){move(()=>{open.factory=at});$('#factory-back')?.focus({preventScroll:true})}
  else if(d.factory==='back'){move(()=>{open.factory=''});$('.factory-enter')?.focus({preventScroll:true})}
  else Factory.click(d);
  return
 }
 if(b.id==='air'){Factory.stop();open.factory=''}
 if(b.id==='air'){
  if(S.stream&&!sure){sure=true;draw();setTimeout(()=>{if(sure){sure=false;draw()}},4000);return}
  air=!S.stream;sure=false;box.set(air);
  // Clear the private page first, then load the other one.
  if(air){$('#big').close();$('#big').replaceChildren();slides=[];S={...S,stream:true,projects:[],answers:{},notes:[],words:[],others:[],pcs:null};seen=drawn='';$('#slots').innerHTML='';$('#main').innerHTML='<p class="pad">Getting the stream page…</p>'}
  if(!air&&new URLSearchParams(location.search).has('stream'))history.replaceState(history.state,'','/');
  drafts={};open={};setup={};at=at==='setup'?'today':at;delete typed.connect;return poll(true)}
 if(d.section||d.group!==undefined){
  if(d.section)open.section=d.section;else open.group=d.group;
  open.context='';draw();
  document.querySelector(d.section?'.sections [aria-pressed=true]':'.groups [aria-pressed=true]')?.focus({preventScroll:true})
 }
 else if(d.go){if(d.go===at&&!open.factory&&!open.edit)scrollTo({top:0,behavior:'smooth'});else move(()=>{if(d.go==='today'){open.section='';open.group=''}at=d.go;open.factory='';fresher()})}
 else if(d.fold){const k='fold '+d.fold;open[k]=!open[k];draw();document.querySelector(`[data-fold="${d.fold}"]`)?.focus({preventScroll:true})}
 else if(b.id==='seen-it'){away=null;saveLast();draw()}
 else if(d.recheck){b.disabled=true;b.textContent='Checking…';await recheck();poll(true)}
 else if(d.context){open.context=open.context===d.context?'':d.context;draw();document.querySelector(`[data-context="${d.context}"]`)?.focus({preventScroll:true})}
 else if(d.question){const a=asks().find(x=>x.id===d.question);if(a)await copy(b,[a.p.name,a.context?.source||[a.title,a.detail].join(' '),a.p.issue&&boardLink(a),'Explain this question, what led to it and what each choice means. Please leave it unanswered.'].filter(Boolean).join('\n\n'),'Copied')}
 else if(d.ask){const a=mine({id:d.ask})===d.a?'':d.a;open[d.ask]=false;saveAnswer(d.ask,a);draw();document.querySelector(`[data-ask="${d.ask}"][data-a="${CSS.escape(d.a)}"]`)?.focus({preventScroll:true})}
 else if(d.own){open[d.own]=b.getAttribute('aria-expanded')!=='true';draw();document.querySelector(`[data-t="${d.own}"]`)?.focus()}
 else if(d.copy){
  // Only what the Lead doesn't have yet. "Copy again" gives all of them.
  const p=by(d.copy),all=asks(p.id).filter(mine),wait=all.filter(a=>!sentAs(a)),l=wait.length?wait:all,answers=l.map(a=>({id:a.id,answer:mine(a)}));
  if(await copy(b,`My answers for ${p.name}:\n${l.map(a=>`- ${a.title}\n  Answer: ${mine(a)}`).join('\n')}\n\nCheck off each question on the board, then carry on.`,'Copied')){
   if(p.lead)window.open(p.lead,'_blank','noopener,noreferrer');
   // Words typed a moment ago are saved first, so the page knows the same answer as the Lead.
   for(const a of answers)if(drafts[a.id]!==undefined)await post('answer',a);
   if(await post('sent',{answers})===200)poll(true)
  }
 }
 else if(d.check){const p=by(d.check),n=p.board.jobs.filter(j=>j.state==='sent').length;
  if(await copy(b,`Check it. ${n} built jobs for ${p.name} are under Waiting for test. Run the full check on them, move what passes to Done, and give me a short list of what only I can judge.`,'Copied. Paste it to the Lead')&&p.lead)window.open(p.lead,'_blank','noopener,noreferrer')}
 else if(d.jump)document.getElementById(d.jump)?.scrollIntoView({behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth',block:'start'});
 else if(d.pc){const p=S.pcs.list[d.pc],lead=S.projects.filter(x=>x.lead).sort((a,b)=>(b.saved||'').localeCompare(a.saved||''))[0]?.lead,go=d.say==='go',to=go?lead:p.chat||lead;
  const t=go?`The ${p.name} is free. Let it build beside this one until I say I need it back.`:`I need the ${p.name}${d.say==='now'?' now':' back'}. Save and push what's open there, wrap up, and finish that work on another PC.`;
  if(await copy(b,t,'Copied')){$('#pcsay').textContent=to?`Copied. Paste it in the chat that just opened.`:go?'Copied. Paste it to your Lead.':`Copied. Paste it to your Lead, or press “I need this PC” in T3 Code on the ${p.name}.`;if(to)window.open(to,'_blank','noopener,noreferrer')}}
 else if(b.id==='people'){open.people=!open.people;draw()}
 else if(d.week){open['week'+d.week]=!open['week'+d.week];draw()}
 else if(d.show)present(by(d.of),+d.show,b);
 else if(d.tab){open['tab'+d.of]=d.tab;draw();document.querySelector(`[data-tab="${d.tab}"]`)?.focus({preventScroll:true})}
 else if(d.edit){const same=at===d.edit&&open.edit===d.edit;at=d.edit;if(same)delete typed['edit '+d.edit];setup={};open.edit=same?'':d.edit;draw();$('#edit')?.scrollIntoView({block:'center'})}
 else if(d.hide){if(await post('hide',{id:d.hide,hidden:d.off==='1'})===200)poll(true)}
 else if(d.back){if(await post('hide',{id:d.back,hidden:false,left:true})===200)poll(true)}
 else if(b.id==='pick'){open.hide=!open.hide;draw()}
 else if(d.more){open['jobs'+d.more]=!open['jobs'+d.more];draw()}
 else if(d.play)playUpdates();
 else if(d.big)enlarge(d.big);
 else if(d.expand){
  open.gallery=!open.gallery;draw();
  const top=document.querySelector('.library .head [data-expand]');top?.focus({preventScroll:true});
  if(!open.gallery)document.querySelector('.library')?.scrollIntoView({block:'start'})
 }
 else if(d.filter){const p=by(at);open.filter=d.filter;if(!(p?.board&&p.kind==='Games'))open.gallery=true;draw();document.querySelector('.filters [aria-pressed=true]')?.focus({preventScroll:true})}
 else if(d.import){open.import=!open.import;delete setup.gallery;draw()}
 else if(d.approve){if(await post('project',{id:at,approve:d.approve,show:b.getAttribute('aria-pressed')!=='true'})===200)poll(true);else b.textContent='Not saved. Try again.'}
 else if(d.air){if(await post('project',{id:d.air,stream:d.on==='1'})===200)poll(true)}
 else if(d.drop){if(!open['drop'+d.drop]){open['drop'+d.drop]=true;draw()}else if(await post('project',{id:d.drop,removed:true})===200){delete open['drop'+d.drop];delete typed['edit '+d.drop];poll(true)}}
 else if(b.id==='savewords'){const w=$('#words').value.split('\n').map(x=>x.trim()).filter(Boolean),r=await sends($('#words'),'words',{words:w});setup={w:r===200?saved('words'):['Not saved. Keep each line under 80 letters.',1]};poll(true)}
 else if(d.fill){const l=d.fill==='all'?S.projects.filter(p=>p.repo&&p.ok&&lacks(p).length):[by(d.fill)];if(await copy(b,fill(l),'Copied. Paste it to your AI')&&l.length===1&&l[0].lead)window.open(l[0].lead,'_blank','noopener,noreferrer')}
 else if(d.find){if(await post('project',{id:d.find,find:d.on==='1'})===200)poll(true)}
 else if(d.first||d.off){const f=b.closest('#edit');if(f&&await post('project',{id:f.dataset.id,...(d.first?{first:d.first}:{off:d.off})})===200)poll(true)}
 else if(b.id==='auto'){if(await post('auto',{on:!S.auto})===200)poll(true)}
 else if(b.id==='e-old'){const x=$('#e-line');x.value=d.line;keep(x)}
 else if(b.id==='get'&&ask){const x=ask;ask=null;x.prompt();b.hidden=true}
});
document.addEventListener('submit',async ev=>{ev.preventDefault();const f=ev.target;
 if(f.id==='add'){const r=await sends(f,'project',{repo:$('#a-repo').value.trim(),name:$('#a-name').value,kind:$('#a-kind').value});setup={a:r===200?['Added. Its first reading takes up to two minutes.']:r===409?['That one is on the page already.',1]:['That didn’t work. Check the project’s name.',1]};poll(true)}
 if(f.id==='edit'){const links=$('#e-links').value.split('\n').filter(x=>x.trim()).map(x=>{const i=x.lastIndexOf('|');return {name:x.slice(0,Math.max(0,i)).trim(),url:x.slice(i+1).trim()}});
  const r=await sends(f,'project',{id:f.dataset.id,name:$('#e-name').value,kind:$('#e-kind').value,...(($('#e-line').value||!$('#e-old'))&&{line:$('#e-line').value}),lead:$('#e-lead').value.trim(),with:$('#e-with').value.split(',').map(x=>x.trim()).filter(Boolean),links});setup={e:r===200?saved(formOf(f)):['Not saved. Names have at most 40 letters, and 12 fit. The chat needs a T3 Code thread link. Each link needs a name, a | and an address that starts with https:// or drift://open.',1]};if(r===200)poll(true);else draw()}
 if(f.id==='connect'){const i=$('#token'),token=i.value.trim();i.value='';delete typed.connect;setup={k:['Checking the key…']};draw();const r=await post('connect',{token});setup={k:r===200?['Connected.']:r===422?['GitHub didn’t accept that key, or it can’t see your projects.',1]:r===400?['That isn’t a GitHub key. It starts with github_pat_.',1]:r===409?['It’s busy reading. Try again in a moment.',1]:['Couldn’t connect. Try again.',1]};poll(true)}
});
// Pictures become small ones here, before they go to the server: at most 1600 wide.
async function addPictures(files){
 const f=$('#edit');if(!f)return;const id=f.dataset.id;let bad=0;
 for(const file of [...files].filter(x=>x.type.startsWith('image/')).slice(0,12))try{
  const pic=await createImageBitmap(file),k=Math.min(1,1600/pic.width,1600/pic.height),c=document.createElement('canvas');c.width=Math.round(pic.width*k);c.height=Math.round(pic.height*k);
  const g=c.getContext('2d');g.fillStyle='#101116';g.fillRect(0,0,c.width,c.height);g.drawImage(pic,0,0,c.width,c.height);
  if(await post('picture',{id,data:c.toDataURL('image/jpeg',.86).split(',')[1]})!==200)bad++
 }catch{bad++}
 setup={e:bad?[`${count(bad,'picture')} didn’t work. Use a PNG, JPG or WebP. A page holds twelve of your own.`,1]:['Added.']};poll(true)
}
function keep(x){
 const f=x.type!=='file'&&x.id&&x.closest(FORMS);if(!f)return;const of=typed[formOf(f)]??={},k={edit:'e',add:'a',words:'w',connect:'k'}[f.id];
 // "Saved" was about what was there before.
 if(of[x.id]!==x.value&&setup[k]){delete setup[k];(f.id==='words'?f.parentElement:f).querySelector('.say')?.remove()}
 of[x.id]=x.value
}
// Closing the window with something that isn't saved yet: the browser asks first.
addEventListener('beforeunload',ev=>{if(Object.keys(typed).some(k=>k!=='connect'))ev.preventDefault()});
document.addEventListener('change',ev=>{if(ev.target.id==='library-files')importFiles([...ev.target.files]);else if(ev.target.id==='e-pic')addPictures(ev.target.files);else keep(ev.target)});
document.addEventListener('paste',ev=>{const l=[...ev.clipboardData?.files||[]];if(l.length&&$('#edit')){ev.preventDefault();addPictures(l)}});
addEventListener('beforeinstallprompt',ev=>{ev.preventDefault();ask=ev;$('#get').hidden=false});addEventListener('appinstalled',()=>{ask=null;$('#get').hidden=true});
document.addEventListener('input',ev=>{keep(ev.target);const id=ev.target.dataset?.t;if(!id)return;saveAnswer(id,ev.target.value,600);const a=asks().find(a=>a.id===id),x=a&&document.querySelector(`.send[data-only="${a.p.id}"]`);if(x)x.outerHTML=sendBar(a.p.id);const total=$('#total-questions');if(total)total.textContent=left();slots()});
if(!matchMedia('(prefers-reduced-motion:reduce)').matches)setInterval(()=>{const l=document.querySelectorAll('.hero>img');if(l.length>1){shot++;l.forEach((x,i)=>x.classList.toggle('on',i===shot%l.length))}},9000);
setInterval(()=>poll(),10000);poll(true);
