const $=s=>document.querySelector(s),e=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const STREAM='savepoint-stream',box={get:()=>{try{return localStorage.getItem(STREAM)==='1'}catch{return false}},set:v=>{try{localStorage.setItem(STREAM,v?'1':'0')}catch{}}};
// Remembered per browser, so the recording PC stays on stream after a reload. ?stream=1 always starts on stream.
let air=box.get()||new URLSearchParams(location.search).get('stream')==='1',sure=false;
let S=null,at='today',seen='',online=true,shot=0,archived=false,open={},drafts={},setup={};
const sent=new Map(),HIDE='Hide on stream';
const picker=()=>S.stream?'':`<button class="quiet" id="pick" aria-pressed="${!!open.hide}">${open.hide?'Done hiding':'Choose what to hide on stream'}</button>`;

const DAY=864e5,date=(t,o)=>new Intl.DateTimeFormat('en-US',{timeZone:S.zone,...o}).format(new Date(t)),ymd=t=>new Intl.DateTimeFormat('en-CA',{timeZone:S.zone,year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date(t));
const clock=t=>date(t,{hour:'numeric',minute:'2-digit'});
function when(t){if(!t)return 'No date yet';const d=ymd(t);return d===ymd(Date.now())?'Today, '+clock(t):d===ymd(Date.now()-DAY)?'Yesterday, '+clock(t):date(t,{month:'short',day:'numeric'})}
const low=t=>when(t).replace(/^[TY]/,c=>c.toLowerCase());
const short=x=>/^\d{4}-\d\d-\d\d$/.test(x)?date(x+'T18:00:00Z',{month:'short',day:'numeric'}):x;
const by=id=>S.projects.find(p=>p.id===id),count=(n,one,many=one+'s')=>`${n} ${n===1?one:many}`;
const path=p=>p.milestones.length?p.milestones:(p.board?.steps||[]);
const asks=only=>S.projects.filter(p=>!only||p.id===only).flatMap(p=>(p.board?.asks||[]).map(a=>({...a,p})));
const mine=a=>(drafts[a.id]??S.answers[a.id]??'').trim(),left=()=>asks().filter(a=>!mine(a)).length;
const live=p=>p.board?.paused?['On hold',1]:p.saved&&Date.now()-Date.parse(p.saved)<1.5*DAY?['Building now',0]:p.saved?['Last saved '+low(p.saved),1]:['Not connected yet',1];
const pics=(p,app)=>`<div class="hero ${app?'app':''}">${p.pics.slice(0,app?1:4).map((x,i,l)=>`<img class="${i===shot%l.length?'on':''}" src="${e(x)}" alt="">`).join('')}<div>`;
const eye=x=>S.stream?'':!open.hide?(x.hidden||x.secret?'<span class="tagoff">Hidden on stream</span>':''):`<button class="quiet" data-hide="${x.id}" data-off="${x.hidden?0:1}">${x.secret?'Marked private':x.hidden?'Show on stream':HIDE}</button>`;

function slots(){
 const one=(id,pic,b,t,x='')=>`<button class="slot" data-go="${id}" aria-current="${id===at}">${pic}<div><b>${e(b)}</b><span>${e(t)}</span>${x}</div></button>`;
 let h=one('today',`<div class="tile">${left()}</div>`,S.stream?'Being decided':'Waiting on you','Over all games'),k='';
 for(const p of S.projects){if(p.kind!==k)h+=`<h2>${e(k=p.kind)}</h2>`;const m=path(p),done=m.filter(x=>x.done).length;
  h+=one(p.id,p.pics[0]?`<img src="${e(p.pics[0])}" alt="">`:`<div class="tile" style="background:${e(p.c)}">${e(p.name[0])}</div>`,p.name,p.saved?when(p.saved):'No date yet',m.length?`<span class="pips" aria-label="${done} of ${m.length} done">${m.map(x=>`<i class="${x.done?'on':''}"></i>`).join('')}</span>`:'')}
 const n=$('#slots'),x=n.scrollLeft;n.innerHTML=h;n.scrollLeft=x
}
function askList(only){
 const l=asks(only);if(!l.length)return `<p class="dim" style="padding:14px 0">${S.stream?'Nothing to decide right now.':'Nothing is waiting on you.'}</p>`;
 return l.map(a=>{const x=mine(a),own=!S.stream&&(open[a.id]??(!!x&&!a.options.includes(x)));
 return `<div class="ask ${a.hidden||a.secret?'isoff':''}"><div>${only?'':`<div class="from">${a.p.pics[0]?`<img src="${e(a.p.pics[0])}" alt="">`:''}${e(a.p.name)}</div>`}<h3>${e(a.title)}</h3><p class="dim">${e(a.detail)}${age(a.since)?` <span class="small">${age(a.since)}.</span>`:''}</p>${eye(a)}</div><div class="acts">${a.options.map((o,i)=>`<button class="btn ${a.options.length===1?'half':''}" data-ask="${a.id}" data-a="${e(o)}" aria-pressed="${x===o}">${e(o)}</button>`).join('')}${S.stream?'':`<button class="btn ${a.options.length===1?'half':''}" data-own="${a.id}" aria-expanded="${own}">Write it</button>${doors(a.p,a.chat,a.issue)}`}</div>${own?`<textarea data-t="${a.id}" maxlength="4000" aria-label="Your answer to: ${e(a.title)}" placeholder="In your own words">${e(a.options.includes(x)?'':drafts[a.id]??S.answers[a.id]??'')}</textarea>`:''}</div>`}).join('')
}
// The same two buttons everywhere: the chat that is on it (else the Lead's), and its page on GitHub (else the board).
const out=(u,t,c='out half')=>`<a class="btn ${c}" href="${e(u)}" target="_blank" rel="noopener noreferrer">${t}</a>`;
function doors(p,chat,issue,c='out half'){
 const t=chat||p.lead,n=issue||p.issue;
 return (t?out(t,'T3 Code',c):`<button class="btn ${c}" data-edit="${p.id}" data-why="lead">T3 Code</button>`)+out(GH+encodeURI(p.repo)+(n?'/issues/'+n:''),'GitHub',c)}
// Answers go by the clipboard, never inside a web address. The Lead's chat opens beside it, ready to paste.
function sendBar(only){
 if(S.stream)return '';
 const l=S.projects.filter(p=>(!only||p.id===only)&&asks(p.id).some(mine)),n=l.reduce((n,p)=>n+asks(p.id).filter(mine).length,0);
 return `<div class="send" id="send" data-only="${only||''}" ${n?'':'hidden'}><b>${n} answered</b><div class="opts">${l.map(p=>`<button class="btn main" data-copy="${p.id}">${p.lead?`Copy and open ${e(p.name)}’s Lead`:`Copy for ${e(p.name)}’s Lead`}</button>`).join('')}</div></div>`}
const T3='https://app.t3.codes/new?pr=',GH='https://github.com/';
const age=t=>{const d=Math.floor((Date.now()-Date.parse(t))/DAY);return d<1?'':d===1?'Waiting since yesterday':`Waiting ${d} days`};
function pulls(only){
 const l=S.projects.filter(p=>!only||p.id===only).flatMap(p=>p.pulls.map(x=>({...x,p}))).sort((a,b)=>a.since.localeCompare(b.since));if(!l.length)return '';
 return `<div class="pad" style="padding-top:44px"><h2>${S.stream?'Finished work being looked at':'Pull requests to look at'}</h2><p class="dim">${S.stream?'Changes that wait for a last look.':'Finished changes that wait for a yes. T3 Code opens the thread that made it, or offers a new one.'}</p>${l.map(x=>`<div class="ask ${x.hidden?'isoff':''}"><div>${only?'':`<div class="from">${x.p.pics[0]?`<img src="${e(x.p.pics[0])}" alt="">`:''}${e(x.p.name)}</div>`}<h3>${e(x.title)}</h3><p class="dim">${e(age(x.since)||'New today')}</p>${eye(x)}</div>${S.stream?'':`<div class="acts">${out(T3+encodeURI(x.p.repo)+'/'+x.number,'T3 Code')}${out(GH+encodeURI(x.p.repo)+'/pull/'+x.number,'GitHub')}</div>`}</div>`).join('')}</div>`}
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
 const p=S.projects.filter(p=>p.board&&!p.board.paused&&p.pics.length).sort((a,b)=>(b.saved||'').localeCompare(a.saved||''))[0]||S.projects.find(p=>p.pics.length),n=left();
 const last=S.projects.filter(x=>x.saved).sort((a,b)=>b.saved.localeCompare(a.saved))[0];
 return (p?pics(p):'<div class="hero"><div>')+`<p class="state">${last?`Last save: ${e(last.name)}, ${e(low(last.saved))}`:''}</p><h1>${S.stream?(n?`${count(n,'decision')} to make`:'Everything is decided'):n?`${count(n,'question')} ${n===1?'is':'are'} waiting on you`:S.projects.length?'You’re all caught up':'A new save file'}</h1><p>${!S.projects.length&&!S.stream?'Open Settings, connect your GitHub, then add your first game or app.':S.stream?'What gets decided here goes to the AI teams that build the games.':'Tap an answer. Everything that doesn’t need you keeps going.'}</p></div></div>
 <div class="pad">${left()||asks().length?picker():''}${askList()}${sendBar()}</div>`+pulls()+week()+days()+foot()
}
function foot(){return `<footer>${S.preview?`This is a preview with real data from ${e(low(S.checked))}. It doesn’t update itself until it runs on your server.`:S.checked?`Read from GitHub ${e(low(S.checked))}. It checks again every two minutes.`:'Nothing read from GitHub yet.'}</footer>`}
const pairs=(l,f=x=>x)=>`<ul class="list">${l.map(([a,b])=>`<li><b>${e(a)}</b><span class="dim">${e(f(b))}</span></li>`).join('')}</ul>`;
const STATES=[['open','Being built','Somebody on the team is working on these now.'],['sent','To check','Built, but not fully tested yet.'],['hold','Parked','They wait until you say go on.'],['done','Done','Finished and checked off.']];
function bench(p,b){
 const hold=b.paused,of=k=>k==='done'?p.history.map(([title,date,issue])=>({title,date,issue})):b.jobs.filter(j=>(hold?'hold':j.state)===k),n=Object.fromEntries(STATES.map(([k])=>[k,of(k).length]));
 const on=n[open['tab'+p.id]]!==undefined?open['tab'+p.id]:['open','sent','hold','done'].find(k=>n[k])||'open',list=of(on),all=open['jobs'+p.id+on];
 const tip=S.stream&&on==='hold'?'These wait for later.':on==='sent'&&n.sent>5&&!S.stream?`Built, but not fully tested yet. Say “check it” to the Lead for the full check. The team’s own limit is 5.`:STATES.find(x=>x[0]===on)[2];
 let last='';
 return `<div><div class="head"><h2>On the workbench</h2>${b.jobs.length&&on!=='done'?picker():''}</div><div class="tabs" role="tablist" aria-label="Jobs">${STATES.map(([k,t])=>`<button role="tab" class="${k}" data-tab="${k}" data-of="${p.id}" aria-selected="${k===on}"><b>${n[k]}</b>${t}</button>`).join('')}</div>
 <p class="dim">${list.length?e(tip):on==='done'?'Nothing is checked off yet.':'Nothing here right now.'}</p><ul class="list jobs">${list.slice(0,all?400:7).map(j=>{const day=on==='done'&&j.date!==last?short(last=j.date):'';
  return `<li class="${j.hidden||j.secret?'isoff':''}"><div>${day?`<time>${e(day)}</time>`:''}<b>${e(j.title)}</b>${S.stream||on==='done'?'':eye(j)}</div>${S.stream?'':on==='done'?(j.issue?`<div class="tiny"><span></span>${out(`${GH}${encodeURI(p.repo)}/issues/${j.issue}`,'GitHub','out')}</div>`:''):`<div class="tiny">${doors(p,j.chat,j.issue,'out')}</div>`}</li>`}).join('')}</ul>${list.length>7?`<button class="quiet" data-more="${p.id+on}">${all?'Show fewer':`Show all ${list.length}`}</button>`:''}</div>`}
function project(p){
 const b=p.board,m=path(p),done=m.filter(x=>x.done).length,now=m.findIndex(x=>!x.done),[state,off]=live(p);
 const bad=!S.stream&&(p.problems.repo||p.problems.board||p.problems.changes||p.problems.milestones);
 let h=pics(p,!b)+`<p class="state ${off?'off':''}">${e(state)}</p><h1>${e(p.name)}</h1><p>${e(p.line||b?.focus)}</p>${b?.session?`<p>${e(b.session)}</p>`:''}</div></div>`;
 if(bad&&!S.preview)h+=`<div class="pad"><p class="tagoff">${e(why(bad))} ${p.saved?'You see the last good copy.':''} <button class="quiet" data-go="setup">Open settings</button></p></div>`;
 if(!S.stream){const l=[...(p.lead?[['Lead’s chat',p.lead]]:[]),...(p.issue?[['GitHub board',`${GH}${encodeURI(p.repo)}/issues/${p.issue}`]]:p.ok&&p.repo?[['GitHub',GH+encodeURI(p.repo)]]:[])];
  h+=`<div class="pad"><div class="links">${p.links.map((x,i)=>x.page?`<button class="btn" data-show="${i}" data-of="${p.id}">${e(x.name)}</button>`:`<a class="btn" href="${e(x.url)}" ${x.url.startsWith('https:')?'target="_blank" rel="noopener noreferrer"':''}>${e(x.name)}</a>`).join('')}${l.map(([n,u])=>out(u,e(n),'')).join('')}<button class="btn" data-edit="${p.id}">Edit links</button></div></div>`}
 if(m.length)h+=`<div class="pad"><div class="head"><h2>${done} of ${m.length} ${p.milestones.length?'milestones':'steps'} done</h2></div><ol class="path" style="padding:0">${m.map((x,i)=>`<li class="${x.done?'on':i===now?'now':''}">${e(x.title)}</li>`).join('')}</ol>${m[now]?.can?`<p style="margin-top:22px;max-width:70ch"><b>Next you can:</b> <span class="dim">${e(m[now].can[0].toLowerCase()+m[now].can.slice(1))}</span></p>`:''}${b?.focus&&p.line?`<p style="margin-top:10px;max-width:70ch"><b>Right now:</b> <span class="dim">${e(b.focus)}</span></p>`:''}</div>`;
 const news=p.news.length?['New to try',p.news,x=>x]:p.history.length?['Finished lately',p.history.slice(0,4),short]:p.changes.length?['What changed',p.changes,when]:null;
 const left=news?`<div><h2>${news[0]}</h2>${pairs(news[1],news[2])}${p.release?`<p class="dim" style="margin-top:10px">Newest release: ${e(p.release.name)}, ${e(when(p.release.when))}</p>`:''}</div>`:'';
 let right='';
 if(b)right=bench(p,b);
 else if(!p.repo)right=`<div><h2>Not connected yet</h2><p class="dim" style="margin-top:8px">${S.stream?'More about this one soon.':'It has no project of its own on GitHub that I know of, so there is no date to show.'}</p></div>`;
 if(left||right)h+=`<div class="pad cols" style="padding-top:40px">${left}${right}</div>`;
 if(b&&(b.asks.length||!S.stream))h+=`<div class="pad" style="padding-top:40px"><h2>${S.stream?'Being decided':b.asks.length?`${count(b.asks.length,'question')} for you`:'Questions for you'}</h2>${askList(p.id)}${sendBar(p.id)}</div>`;
 h+=pulls(p.id);
 if(b&&p.pics.length)h+=`<div class="pad" style="padding-top:40px"><h2>Latest pictures</h2><div class="pics">${p.pics.map((x,i)=>`<button data-big="${e(x)}" aria-label="${e(p.name)}, picture ${i+1}, larger"><img src="${e(x)}" alt="" loading="lazy"></button>`).join('')}</div></div>`;
 return h+foot()
}
const why=x=>({setup:'Save Point has no GitHub key yet.',none:'No GitHub project is linked.',missing:'The GitHub key can’t see this project.',access:'The GitHub key isn’t allowed to read this, or it has expired.',board:'No single open board was found on GitHub.',format:'The board has a heading I can’t read.',busy:'GitHub asked for a short break.',network:'GitHub can’t be reached right now.'}[x]||'Something couldn’t be read.');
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
function settings(){
 const gh='https://github.com/settings/personal-access-tokens/new';
 return `<div class="pad" style="max-width:940px">
 ${pcs()}
 <section><h2>How your AI team works</h2><p class="dim">How it talks to you, what it may decide alone, whether your games look alike, and what it may clean up. Tap what you want, and paste the message to your AI.</p><p style="margin-top:14px"><a class="btn" href="/team-settings#change" target="_blank" rel="noopener">Team settings</a></p></section>
 <section><h2>What viewers see</h2><p class="dim">“Go on stream” hides everything you switch off here, plus notes, settings and answers you typed.</p>
 ${S.projects.map(p=>`<div class="set"><div><b>${e(p.name)}</b><br><span class="dim small">${p.repo?(p.ok||S.preview?'Saved '+e(low(p.saved)):e(why(p.problems.repo))):'No GitHub project linked'}</span></div><button class="btn" data-air="${p.id}" data-on="${p.stream?0:1}" aria-pressed="${p.stream}">${p.stream?'On stream':'Hidden on stream'}</button><button class="quiet" data-edit="${p.id}" aria-expanded="${open.edit===p.id}">Links</button><button class="quiet" data-drop="${p.id}">${open['drop'+p.id]?'Sure? Take it off the page':'Remove'}</button>${open.edit===p.id?`<form class="form edit" id="edit" data-id="${p.id}"><div><label for="e-lead">The Lead’s chat in T3 Code</label><input id="e-lead" value="${e(p.ownLead)}" placeholder="https://app.t3.codes/threads/…" autocomplete="off"><p class="dim small">In T3 Code, use Copy link in the thread’s menu, then paste it here.</p></div><div><label for="e-links">Links, one per line</label><textarea class="box" id="e-links" rows="4" placeholder="Storyboard | drift://open?page=…">${e(p.links.map(l=>l.name+' | '+l.url).join('\n'))}</textarea><p class="dim small">A name, a line, then the address. In Drift, right-click a page and pick Copy link. Drift links open on a computer that has Drift.</p></div><div><button class="btn main">Save links</button></div>${say('e')}</form>`:''}</div>`).join('')}</section>
 <section><h2>Words that never show on stream</h2><p class="dim">Names, places or story secrets, one per line. Any line with one of these words disappears on stream. Pictures aren’t checked.</p><div class="form"><textarea class="box" id="words" rows="5" aria-label="Words that never show on stream">${e(setup.words??S.words.join('\n'))}</textarea><div><button class="btn main" id="savewords">Save words</button></div>${say('w')}</div></section>
 <section><h2>Add a game, app or website</h2><p class="dim">It only needs a project on your GitHub. It starts hidden on stream.</p><form class="form" id="add"><div><label for="a-repo">GitHub project</label><input id="a-repo" name="repo" list="others" autocomplete="off" required pattern="[A-Za-z0-9._\\-]+"><datalist id="others">${S.others.map(x=>`<option value="${e(x)}">`).join('')}</datalist></div><div><label for="a-name">Name on the page</label><input id="a-name" name="name" maxlength="60" required></div><div><label for="a-kind">Kind</label><select id="a-kind" name="kind"><option>Games</option><option selected>Apps</option><option>Websites and tools</option></select></div><div><button class="btn main">Add it</button></div>${say('a')}</form></section>
 <section><h2>GitHub key</h2><p class="dim">Save Point can only read, never change anything. The key stays on your server.</p><ol class="how"><li>Open <a class="link" href="${gh}" target="_blank" rel="noopener">GitHub’s new key page</a> and name the key Save Point.</li><li>Under Repository access, pick All repositories. New projects then work by themselves.</li><li>Under Permissions, add Contents, Issues and Pull requests. Leave all three on Read-only.</li><li>Press Generate token, copy it, and paste it here.</li></ol><form class="form" id="connect"><div><label for="token">New key</label><input id="token" type="password" autocomplete="off" spellcheck="false" placeholder="github_pat_…" ${S.preview?'disabled':''}></div><div><button class="btn main" ${S.preview?'disabled':''}>Connect</button></div>${S.preview?'<p class="dim">Off in the preview.</p>':say('k')}</form></section></div>`+foot()
}
function notes(){
 const l=S.notes.filter(n=>!!n.archived===archived);
 return `<div class="pad" style="max-width:940px"><div class="head"><h2>Notes</h2><button class="btn" id="arch">${archived?'Back to open notes':'Show archived'}</button></div>
 <form class="form" id="note"><div><label for="n-game">For</label><select id="n-game">${S.projects.map(p=>`<option value="${p.id}">${e(p.name)}</option>`).join('')}</select></div><div><label for="n-kind">Kind</label><select id="n-kind"><option>Idea</option><option>Playtest</option><option>Decision</option><option>Question</option></select></div><div><label for="n-body">Note</label><textarea class="box" id="n-body" rows="4" maxlength="4000" required></textarea></div><div><button class="btn main">Save note</button></div>${say('n')}</form>
 <div style="margin-top:26px">${l.map(n=>`<div class="note"><span class="dim small">${e(by(n.game)?.name||n.game)}, ${e(n.kind.toLowerCase())}, ${e(when(n.modified))}</span><p>${e(n.body)}</p><button class="quiet" data-copynote="${n.id}">Copy</button>${n.body.length<1500?`<a class="quiet" href="drift://new?name=${encodeURIComponent((by(n.game)?.name||'Note')+' '+n.kind.toLowerCase())}&text=${encodeURIComponent(n.body)}">Put in Drift</a>`:''}<button class="quiet" data-arch="${n.id}">${n.archived?'Bring back':'Archive'}</button></div>`).join('')||`<p class="dim">${archived?'No archived notes.':'No notes yet.'}</p>`}</div></div>`+foot()
}
function draw(top){
 if(!S)return;
 if(!['today','setup','notes'].includes(at)&&!by(at)||S.stream&&['setup','notes'].includes(at))at='today';
 $('#air').className='btn'+(S.stream?' air':'');$('#air').textContent=sure?'Sure? Show everything':S.stream?'On stream':'Go on stream';$('#air').setAttribute('aria-pressed',S.stream);
 $('#setup').hidden=$('#notes').hidden=S.stream;$('#air').hidden=!!S.guest;
 const stale=!S.preview&&S.checked&&Date.now()-Date.parse(S.checked)>S.every*3,m=!online?'Can’t reach your server. You see the last page it sent.':stale&&!S.stream?`GitHub was last read ${low(S.checked)}. Check the key in Settings.`:'';
 $('#alert').innerHTML=m?`<p class="bar2">${e(m)}</p>`:'';
 slots();const y=scrollY;$('#main').innerHTML=at==='today'?today():at==='setup'?settings():at==='notes'?notes():project(by(at));scrollTo(0,top?0:y)
}
const typing=()=>document.activeElement?.matches?.('textarea,input,select');
let turn=0;
async function poll(force){
 const n=++turn,mode=air;
 try{
  const r=await fetch('/api/state'+(mode?'?stream=1':''),{signal:AbortSignal.timeout(9000)});if(!r.ok)throw 0;const t=await r.text();
  if(n!==turn||mode!==air)return;
  const was=online;online=true;
  if(force||t!==seen||!was){const x=JSON.parse(t);if(force||!typing()){seen=t;S=x;draw()}}
 }catch{if(n!==turn)return;if(mode!==(S?.stream??mode)){S=null;seen='';$('#slots').innerHTML='';$('#main').innerHTML='<p class="pad">Can’t reach your server. Trying again.</p>'}else if(S){online=false;if(!typing())draw()}else $('#main').innerHTML='<p class="pad">Can’t reach your server. Trying again.</p>'}
}
async function post(to,body){try{const r=await fetch('/api/'+to,{method:'POST',headers:{'Content-Type':'application/json','X-Savepoint':to},body:JSON.stringify(body)});return r.status}catch{return 0}}
const saveAnswer=(id,answer,wait=0)=>{drafts[id]=answer;clearTimeout(sent.get(id));sent.set(id,setTimeout(async()=>{const s=await post('answer',{id,answer});
 if(s===200){S.answers[id]=answer;if(drafts[id]===answer)delete drafts[id]}else{online=s!==0&&online;$('#alert').innerHTML=`<p class="bar2">${s===409?'That question just changed on the board. Reload and answer the new one.':'Your answer isn’t saved yet. Keep this page open and try again.'}</p>`}},wait))};
async function copy(b,t,ok){let good=true;try{await navigator.clipboard.writeText(t)}catch{const x=document.createElement('textarea');x.value=t;document.body.append(x);x.select();good=document.execCommand('copy');x.remove()}b.textContent=good?ok:'Couldn’t copy here';return good}
document.addEventListener('click',async ev=>{
 if(ev.target.closest('#big'))return $('#big').close();if(ev.target.closest('dialog'))return;
 const b=ev.target.closest('button');if(!b||!S)return;const d=b.dataset;
 if(b.id==='air'){
  if(S.stream&&!sure){sure=true;draw();setTimeout(()=>{if(sure){sure=false;draw()}},4000);return}
  air=!S.stream;sure=false;box.set(air);
  // Clear the private page first, then load the other one.
  if(air){S={...S,stream:true,projects:[],answers:{},notes:[],words:[],others:[],pcs:null};seen='';$('#slots').innerHTML='';$('#main').innerHTML='<p class="pad">Getting the stream page…</p>'}
  if(!air&&new URLSearchParams(location.search).has('stream'))history.replaceState(null,'','/');
  drafts={};open={};setup={};at=['setup','notes'].includes(at)?'today':at;return poll(true)}
 if(d.go){at=d.go;shot=0;setup={};draw(true)}
 else if(d.ask){const a=mine({id:d.ask})===d.a?'':d.a;open[d.ask]=false;saveAnswer(d.ask,a);draw();document.querySelector(`[data-ask="${d.ask}"][data-a="${CSS.escape(d.a)}"]`)?.focus({preventScroll:true})}
 else if(d.own){open[d.own]=b.getAttribute('aria-expanded')!=='true';draw();document.querySelector(`[data-t="${d.own}"]`)?.focus()}
 else if(d.copy){const p=by(d.copy);if(await copy(b,`My answers for ${p.name}:\n${asks(p.id).filter(mine).map(a=>`- ${a.title} ${mine(a)}`).join('\n')}\n\nPut them on the board and carry on.`,'Copied. Paste it to the Lead')&&p.lead)window.open(p.lead,'_blank','noopener,noreferrer')}
 else if(d.pc){const p=S.pcs.list[d.pc],lead=S.projects.filter(x=>x.lead).sort((a,b)=>(b.saved||'').localeCompare(a.saved||''))[0]?.lead,go=d.say==='go',to=go?lead:p.chat||lead;
  const t=go?`The ${p.name} is free. Let it build beside this one until I say I need it back.`:`I need the ${p.name}${d.say==='now'?' now':' back'}. Save and push what's open there, wrap up, and finish that work on another PC.`;
  if(await copy(b,t,'Copied')){$('#pcsay').textContent=to?`Copied. Paste it in the chat that just opened.`:go?'Copied. Paste it to your Lead.':`Copied. Paste it to your Lead, or press “I need this PC” in T3 Code on the ${p.name}.`;if(to)window.open(to,'_blank','noopener,noreferrer')}}
 else if(b.id==='people'){open.people=!open.people;draw()}
 else if(d.week){open['week'+d.week]=!open['week'+d.week];draw()}
 else if(d.show)present(by(d.of),+d.show,b);
 else if(d.tab){open['tab'+d.of]=d.tab;draw();document.querySelector(`[data-tab="${d.tab}"]`)?.focus({preventScroll:true})}
 else if(d.edit){const same=at==='setup'&&open.edit===d.edit;at='setup';setup=d.why?{e:['Paste the link to this Lead’s chat once. Then every T3 Code button for it works.']}:{};open.edit=same?'':d.edit;draw();$('#edit')?.scrollIntoView({block:'center'})}
 else if(d.hide){if(await post('hide',{id:d.hide,hidden:d.off==='1'})===200)poll(true)}
 else if(b.id==='pick'){open.hide=!open.hide;draw()}
 else if(d.more){open['jobs'+d.more]=!open['jobs'+d.more];draw()}
 else if(d.big){const x=$('#big');x.innerHTML=`<img src="${e(d.big)}" alt="Larger picture. Click to close.">`;x.showModal()}
 else if(d.air){if(await post('project',{id:d.air,stream:d.on==='1'})===200)poll(true)}
 else if(d.drop){if(!open['drop'+d.drop]){open['drop'+d.drop]=true;draw()}else if(await post('project',{id:d.drop,removed:true})===200){delete open['drop'+d.drop];poll(true)}}
 else if(b.id==='savewords'){const w=$('#words').value.split('\n').map(x=>x.trim()).filter(Boolean),r=await post('words',{words:w});setup={w:r===200?['Saved.']:['Not saved. Keep each line under 80 letters.',1],...(r===200?{}:{words:$('#words').value})};poll(true)}
 else if(b.id==='arch'){archived=!archived;draw()}
 else if(d.copynote){const n=S.notes.find(x=>x.id===d.copynote);copy(b,`${n.kind} for ${by(n.game)?.name||n.game}: ${n.body}`,'Copied')}
 else if(d.arch){const n=S.notes.find(x=>x.id===d.arch);await post('note',{...n,archived:!n.archived});poll(true)}
});
document.addEventListener('submit',async ev=>{ev.preventDefault();const f=ev.target;
 if(f.id==='add'){const r=await post('project',{repo:$('#a-repo').value.trim(),name:$('#a-name').value,kind:$('#a-kind').value});setup={a:r===200?['Added. Its first reading takes up to two minutes.']:r===409?['That one is on the page already.',1]:['That didn’t work. Check the project’s name.',1]};poll(true)}
 if(f.id==='edit'){const links=$('#e-links').value.split('\n').filter(x=>x.trim()).map(x=>{const i=x.lastIndexOf('|');return {name:x.slice(0,Math.max(0,i)).trim(),url:x.slice(i+1).trim()}});
  const r=await post('project',{id:f.dataset.id,lead:$('#e-lead').value.trim(),links});if(r===200){setup={e:['Saved.']};poll(true)}else{f.querySelector('.say')?.remove();f.insertAdjacentHTML('beforeend','<p class="say bad" role="status">Not saved. The chat needs a T3 Code thread link. Each link needs a name, a | and an address that starts with https:// or drift://open.</p>')}}
 if(f.id==='note'){const r=await post('note',{game:$('#n-game').value,kind:$('#n-kind').value,body:$('#n-body').value,archived:false});if(r===201){setup={n:['Saved.']};archived=false;poll(true)}else{$('.say')?.remove();f.insertAdjacentHTML('beforeend','<p class="say bad" role="status">Not saved. Try again.</p>')}}
 if(f.id==='connect'){const i=$('#token'),token=i.value.trim();i.value='';setup={k:['Checking the key…']};draw();const r=await post('connect',{token});setup={k:r===200?['Connected.']:r===422?['GitHub didn’t accept that key, or it can’t see your projects.',1]:r===400?['That isn’t a GitHub key. It starts with github_pat_.',1]:r===409?['It’s busy reading. Try again in a moment.',1]:['Couldn’t connect. Try again.',1]};poll(true)}
});
document.addEventListener('input',ev=>{const id=ev.target.dataset?.t;if(!id)return;saveAnswer(id,ev.target.value,600);const x=$('#send');if(x)x.outerHTML=sendBar(x.dataset.only);slots()});
if(!matchMedia('(prefers-reduced-motion:reduce)').matches)setInterval(()=>{const l=document.querySelectorAll('.hero>img');if(l.length>1){shot++;l.forEach((x,i)=>x.classList.toggle('on',i===shot%l.length))}},9000);
setInterval(()=>poll(),20000);poll(true);
