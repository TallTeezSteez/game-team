// The sounds of every game: find them, hear them side by side, and say which one should be different. Only for the owner, never on stream.
const SOUND_KINDS=[
 ['Voices',/^(?:say|voice|speech|line)$/,'voice voices talking speech dialogue line'],
 ['Music',/^(?:music|song|theme|stinger|score)$/,'music song theme soundtrack'],
 ['Footsteps',/^(?:step|steps|foot|footstep|footsteps|feet|walk|walking|boot|boots)$/,'walk walking footstep footsteps step running run boots feet'],
 ['Weapons and hits',/^(?:rifle|gun|pistol|shotgun|shot|shoot|fire1|bolt|round|reload|dry|case|hit|impact|arrow|bow|sword|knife|cannon|explosion|ricochet)$/,'gun guns gunshot gunfire weapon weapons shooting shot hit impact bullet reload'],
 ['Animals',/^(?:bear|wolf|deer|raven|crow|eagle|bird|birds|gull|hoof|teeth|dog|horse|moose|fox|owl|shark|whale|insect|insects)$/,'animal animals creature bird birds wildlife'],
 ['Doors, boxes and gear',/^(?:door|drawer|cabinet|lid|chest|crate|box|rummage|pack|bag|tarp|pick|zip|buckle|lock|key|gate|bottle|can)$/,'door doors open close container loot gear bag backpack item'],
 ['People',/^(?:breath|breathing|eat|drink|body|skin|cough|hurt|pain|grunt|heart|heartbeat|cloth|jump|land)$/,'person people player body breathing breath'],
 ['Work and building',/^(?:axe|saw|chop|tree|log|hammer|nail|dig|shovel|mine|build|glass|branch|craft)$/,'work tools tool building build wood crafting breaking'],
 ['Water',/^(?:river|surf|wave|waves|swim|ocean|sea|lake|creek|water|splash|underwater)$/,'water wave river sea'],
 ['Fire and cooking',/^(?:fire|campfire|flame|match|lighter|torch|stove|meat|cook|cooking|sizzle)$/,'fire burning flame cooking'],
 ['Weather and places',/^(?:wind|rain|storm|thunder|snow|wood|forest|cave|night|ambience|ambient)$/,'nature weather ambience background outside place'],
 ['Menus',/^(?:ui|menu|click|button|hover|notify|notification|open|close|confirm|error)$/,'menu interface button ui click']
];
const SOUND_SKIP=/^(?:sounds?|noises?|audio|effects?|sfx|the|a|an|of|for|on|in|and|like|some|all)$/;
// "walking" finds "walk", "doors" finds "door".
const soundStem=w=>w.length>5&&w.endsWith('ing')?w.slice(0,-3).replace(/([bdgmnpt])\1$/,'$1'):w.length>4&&/(?:sh|ch|x|ss)es$/.test(w)?w.slice(0,-2):w.length>3&&/[^s]s$/.test(w)?w.slice(0,-1):w.length>4&&w.endsWith('y')?w.slice(0,-1):w;
const soundWords=t=>String(t).toLowerCase().split(/[^a-z0-9]+/).filter(Boolean);
const soundKind=s=>{
 if(s.voice)return SOUND_KINDS[0];
 // The first word says the most: "step_wood" is a step, "fire_hiss" is a fire.
 for(const w of soundWords(s.name)){const k=SOUND_KINDS.find(k=>k[1].test(w));if(k)return k}
 return ['Other','','other']
};
const soundName=s=>{const t=s.name.replace(/^say_/,'').replace(/[_-]+/g,' ').trim();return t[0]?.toUpperCase()+t.slice(1)};
function findSounds(list,q){
 const want=soundWords(q).filter(w=>!SOUND_SKIP.test(w)).map(soundStem);if(!want.length)return list;
 const rated=list.map(s=>{
  const name=soundWords(s.name).map(soundStem),kind=soundWords(soundKind(s)[0]+' '+soundKind(s)[2]).map(soundStem),says=soundWords((s.says||'').replace(/\b(?:no|not|without) \w+/gi,'')+' '+(s.game||'')).map(soundStem);
  let n=0,all=true;for(const w of want){const hit=(l,v)=>l.some(x=>x===w||w.length>2&&x.startsWith(w)||x.length>3&&w.endsWith(x))?v:0,best=Math.max(hit(name,4),hit(kind,2),hit(says,1));all&&=!!best;n+=best}
  return [n,s,all]
 }).filter(x=>x[0]),whole=rated.filter(x=>x[2]);
 // Every word counts. Only when nothing has them all, some of them will do.
 return (whole.length?whole:rated).sort((a,b)=>b[0]-a[0]).map(x=>x[1])
}

// Playing. Every take is brought to about the same loudness here: the louder one always seems better, and the game sets its own levels anyway.
const soundData=new Map();let soundBox,soundNow=null,soundTurn=0;
async function soundLoad(src){
 if(soundData.has(src)){const x=soundData.get(src);soundData.delete(src);soundData.set(src,x);return x}
 const r=await fetch(src);if(!r.ok)throw Error('missing');
 const buffer=await soundBox.decodeAudioData(await r.arrayBuffer()),step=Math.max(1,Math.floor(buffer.sampleRate/50)),l=buffer.getChannelData(0),parts=[];let peak=0;
 for(let i=0;i<l.length;i+=step){let sum=0;const end=Math.min(l.length,i+step);for(let k=i;k<end;k++){sum+=l[k]*l[k];peak=Math.max(peak,Math.abs(l[k]))}parts.push(Math.sqrt(sum/(end-i)))}
 // Only its loud parts count, so silence between steps doesn't make the steps louder.
 const loud=[...parts].sort((a,b)=>b-a).slice(0,Math.max(1,Math.ceil(parts.length/4))),level=Math.sqrt(loud.reduce((n,x)=>n+x*x,0)/loud.length);
 const x={buffer,gain:Math.min(.12/(level||1),.95/(peak||1),8),parts};soundData.set(src,x);
 if(soundData.size>16)soundData.delete(soundData.keys().next().value);
 return x
}
function soundStop(){soundTurn++;const n=soundNow;soundNow=null;if(n?.node){n.node.onended=null;try{n.node.stop()}catch{}}soundPaint()}
// Resolves when it's over. False: something else was started, or it was stopped.
async function soundPlay(src,loop){
 soundStop();const turn=soundTurn;soundNow={src,wait:true};soundPaint();
 try{
  soundBox??=new AudioContext();if(soundBox.state==='suspended')await soundBox.resume();
  const x=await soundLoad(src);if(turn!==soundTurn)return false;
  const node=soundBox.createBufferSource(),gain=soundBox.createGain();node.buffer=x.buffer;node.loop=!!loop;gain.gain.value=x.gain;node.connect(gain).connect(soundBox.destination);
  soundNow={src,node};soundPaint();
  return await new Promise(done=>{node.onended=()=>{if(turn===soundTurn){soundNow=null;soundPaint()}done(turn===soundTurn)};node.start()})
 }catch{if(turn===soundTurn){soundNow={src,bad:true};soundPaint()}return false}
}
function soundPaint(){
 for(const b of document.querySelectorAll('[data-hear]')){
  const on=soundNow?.src===b.dataset.hear;b.classList.toggle('on',on&&!soundNow.bad);b.classList.toggle('bad',on&&!!soundNow.bad);b.setAttribute('aria-pressed',on&&!soundNow.bad);
  b.title=on&&soundNow.bad?'This one didn’t load. Press to try again.':''
 }
}
// Leaving the sounds stops them: a looping river must not go on behind another page.
const soundLeave=()=>{if(soundNow)soundStop()};

const allSounds=only=>S.projects.filter(p=>!only||p.id===only).flatMap(p=>(p.sounds||[]).map(s=>({...s,pid:p.id,game:p.name})));
const soundBy=id=>allSounds().find(s=>s.id===id);
// What the owner wants, with what was typed a moment ago.
const wishes={},wishTimers=new Map(),wishOf=s=>wishes[s.id]??s.wish??null;
const takeOf=(s,src)=>s.takes.find(t=>t.src===src);
const fileOf=x=>x.split('/').at(-1);
function wishText(s){
 const w=wishOf(s);if(!w)return '';const t=takeOf(s,w.pick),l=[];
 if(w.want)l.push(`Make a different one.${w.words.trim()?' '+w.words.trim():''}`);
 if(t)l.push(`${w.want?'Closest so far':'Use only this take'}: take ${t.take}, ${fileOf(t.path)}`);
 return l.join('\n  ')
}
const wishSent=s=>!!s.wish?.sent&&s.wish.sent===wishText(s),wishNews=s=>wishSent(s)&&s.takes.some(t=>t.time>Date.parse(s.wish.at));
function saveWish(s,change,wait=0){
 const w={want:false,words:'',pick:'',...wishOf(s),...change};wishes[s.id]=w;clearTimeout(wishTimers.get(s.id));
 return new Promise(done=>wishTimers.set(s.id,setTimeout(async()=>{
  wishTimers.delete(s.id);const r=await post('sound',{id:s.id,want:w.want,words:w.words,pick:w.pick});
  if(r===200){for(const p of S.projects)for(const x of p.sounds||[])if(x.id===s.id){if(w.want||w.pick)x.wish={...x.wish,...w,words:w.words.trim()};else delete x.wish}if(wishes[s.id]===w)delete wishes[s.id]}
  else $('#alert').innerHTML='<p class="bar2">What you asked for isn’t saved yet. Keep this page open and try again.</p>';
  done(r)
 },wait)))
}
function soundBar(pid){
 const p=by(pid),l=allSounds(pid).filter(wishOf),wait=l.filter(s=>!wishSent(s));if(!l.length)return '';
 const many=wait.length===1?'it':'them';
 return `<div class="send ${wait.length?'':'done'}" data-wishes="${e(pid)}"><div><b>${wait.length?`${count(wait.length,'sound request')} for ${e(p.name)}, not sent yet`:`${count(l.length,'sound request')} for ${e(p.name)} copied`}</b><span>${wait.length?`The Lead can’t see ${many} until you paste ${many} in ${p.lead?'the chat that opens':e(p.name)+'’s chat in T3 Code'}.`:'New takes show up here by themselves once the team has pushed them.'}</span></div><button class="btn ${wait.length?'main':''}" data-sendsounds="${e(pid)}">${wait.length?p.lead?'Copy and open the Lead’s chat':'Copy my requests':'Copy again'}</button></div>`
}
const soundTray=()=>(open.tray||[]).map(src=>{const s=allSounds().find(s=>takeOf(s,src));return s&&{src,s,take:takeOf(s,src)}}).filter(Boolean);
const PLAY='<svg viewBox="0 0 24 24" aria-hidden="true"><path class="p" d="M8 5v14l11-7z"/><path class="s" d="M7 6h10v12H7z"/></svg>';
const takeName=t=>t.take+(t.old?', earlier':'');
function soundRow(s,where){
 const w=wishOf(s),more=!!open['wish '+s.id],tray=new Set(open.tray||[]),one=s.takes[0],name=soundName(s),many=s.takes.length>1;
 const state=!w?'':wishNews(s)?'<i class="new">New takes are here</i>':wishSent(s)?'<i class="new wait">Asked for</i>':'<i class="new wait">Not sent yet</i>';
 return `<li class="sound ${w?'asked':''}" id="s-${s.id}"><button class="hear big" data-hear="${e(one.src)}" ${s.loop?'data-loop="1"':''} aria-label="Play ${e(name)}">${PLAY}</button>
 <div class="what"><b>${e(name)}${state}</b><span class="dim">${where?e(s.game)+' · ':''}${s.says?e(s.says):e(fileOf(s.path))}</span></div>
 <div class="takes">${many?s.takes.map(t=>`<button class="hear take ${w?.pick===t.src?'chosen':''}" data-hear="${e(t.src)}" ${s.loop?'data-loop="1"':''} aria-label="Play ${e(name)}, take ${e(takeName(t))}">${PLAY}${e(takeName(t))}</button>`).join(''):''}</div>
 <div class="do"><button class="btn sm" data-tray="${e(s.id)}" aria-pressed="${s.takes.every(t=>tray.has(t.src))}">${s.takes.every(t=>tray.has(t.src))?'✓ Comparing':'Compare'}</button><button class="btn sm" data-wish="${s.id}" aria-expanded="${more}">${w?'Your request':'Change it'}</button></div>
 ${more?`<div class="wish">${many?`<div><b>Is one of these the one?</b><div class="picks">${s.takes.map(t=>`<button class="btn sm ${w?.pick===t.src?'main':''}" data-wpick="${s.id}" data-src="${e(t.src)}" aria-pressed="${w?.pick===t.src}">Take ${e(takeName(t))}</button>`).join('')}</div></div>`:''}
 <div>${many?'<b>Or a new one</b>':''}<div class="picks"><button class="btn sm ${w?.want?'main':''}" data-wnew="${s.id}" aria-pressed="${!!w?.want}">Make a different one</button></div></div>
 ${w?.want?`<textarea class="box" rows="2" maxlength="1000" data-w="${s.id}" aria-label="How ${e(name)} should sound" placeholder="How should it sound? For example: heavier boots, slower, less crunch.">${e(w.words)}</textarea>`:''}
 <p class="dim small">${w?`${w.want?'The sound you have stays in the game until you pick a new one.':'The others stay on file, the game just stops using them.'} <button class="quiet" data-wdrop="${s.id}">Forget this request</button>`:many?'Right now the game mixes these takes, so it doesn’t sound the same every time.':'Nothing changes until you ask for it.'} <span class="path">${e(s.path)}</span></p></div>`:''}</li>`
}
function soundTrayBar(){
 const l=soundTray();if(!l.length)return '';
 return `<div class="tray" role="region" aria-label="Compare sounds"><div><b>Compare</b><span class="dim small">Same loudness, so you judge the sound itself</span></div><div class="chips">${l.map(({src,s,take})=>`<span><button class="hear take" data-hear="${e(src)}" ${s.loop?'data-loop="1"':''}>${PLAY}${e(soundName(s))}${s.takes.length>1?' '+e(takeName(take)):''}</button><button class="x" data-untray="${e(src)}" aria-label="Take ${e(soundName(s))} out">×</button></span>`).join('')}</div><div class="row"><button class="btn sm main" id="tray-all">Play in a row</button><button class="btn sm" id="tray-clear">Clear</button></div></div>`
}
// The list below the search box. It's drawn alone while you type.
function soundList(){
 const at=open.soundGame&&by(open.soundGame)?.sounds?open.soundGame:'',all=allSounds(at),games=new Set(all.map(s=>s.pid)).size,found=findSounds(all,open.soundSearch||'');
 if(!found.length)return `<p class="dim none">Nothing sounds like “${e(open.soundSearch)}”. Try one plain word, like steps, door, rain or gun.</p>`;
 const row=s=>soundRow(s,games>1);
 if(soundWords(open.soundSearch||'').length)return `<p class="dim small">${count(found.length,'sound')} found</p><ul class="sounds">${found.map(row).join('')}</ul>`;
 const kinds=new Map();for(const k of [...SOUND_KINDS.map(k=>k[0]),'Other'])kinds.set(k,[]);for(const s of found)kinds.get(soundKind(s)[0]).push(s);
 return [...kinds].filter(x=>x[1].length).map(([k,l])=>`<section class="kind"><h3 class="sub">${e(k)} <span>${l.length}</span></h3><ul class="sounds">${l.map(row).join('')}</ul></section>`).join('')
}
function soundPage(){
 const games=S.projects.filter(p=>p.sounds?.length),at=games.some(p=>p.id===open.soundGame)?open.soundGame:'';
 const top='<div class="pad sound-top"><h1>Sounds</h1>';
 if(!games.length)return top+'<p class="dim">No sounds yet. Once a team pushes sounds to GitHub, in a folder called Sound, Audio, Voices or Music, they show up here by themselves.</p></div>'+foot();
 return `${top}<p class="dim">Everything the teams made. Play them, compare them, and ask for a different one.</p>
 <div class="seek"><input type="search" id="sound-search" value="${e(open.soundSearch||'')}" placeholder="Find a sound: walking, door, rain, gun…" aria-label="Find a sound" autocomplete="off" spellcheck="false"></div>
 ${games.length>1?`<div class="filters">${[['','All games',allSounds().length],...games.map(p=>[p.id,p.name,p.sounds.length])].map(([id,n,c])=>`<button data-soundgame="${e(id)}" aria-pressed="${id===at}">${e(n)} <span>${c}</span></button>`).join('')}</div>`:''}
 <div id="sound-bars">${games.map(p=>soundBar(p.id)).join('')}</div></div>
 <div class="pad sound-list" id="sound-list">${soundList()}</div>${soundTrayBar()}${foot()}`
}
// On a game's own page: the newest few, and the way to all of them.
function soundsOf(p){
 const l=allSounds(p.id);if(S.stream||!l.length)return '';
 const some=[...l].sort((a,b)=>!!wishOf(b)-!!wishOf(a)||b.time-a.time).slice(0,6);
 return `<section class="pad" id="at-sounds"><div class="head"><h2>Sounds</h2><button class="btn" data-sounds="${e(p.id)}">${l.length>some.length?`All ${l.length} sounds`:'Search and compare'}</button></div>${soundBar(p.id)}<ul class="sounds">${some.map(s=>soundRow(s)).join('')}</ul></section>${soundTrayBar()}`
}
const soundBars=()=>{for(const x of document.querySelectorAll('[data-wishes]'))x.outerHTML=soundBar(x.dataset.wishes)};
// Gives true when the click was for a sound.
async function soundClick(b,d){
 const again=q=>{draw();document.querySelector(q)?.focus({preventScroll:true})};
 if(d.hear){if(soundNow?.src===d.hear&&!soundNow.bad)soundStop();else soundPlay(d.hear,d.loop);return true}
 if(d.sounds!==undefined){move(()=>{at='sounds';open.factory='';open.soundGame=d.sounds;open.soundSearch='';fresher()});return true}
 if(d.soundgame!==undefined){open.soundGame=d.soundgame;again(`[data-soundgame="${d.soundgame}"]`);return true}
 if(d.tray){const s=soundBy(d.tray),l=open.tray||[],all=s.takes.every(t=>l.includes(t.src));open.tray=all?l.filter(x=>!takeOf(s,x)):[...new Set([...l,...s.takes.map(t=>t.src)])];again(`[data-tray="${d.tray}"]`);return true}
 if(d.untray){open.tray=(open.tray||[]).filter(x=>x!==d.untray);if(soundNow?.src===d.untray)soundStop();draw();return true}
 if(b.id==='tray-clear'){open.tray=[];soundStop();draw();return true}
 if(b.id==='tray-all'){(async()=>{for(const x of soundTray())if(!await soundPlay(x.src))return})();return true}
 if(d.wish){open['wish '+d.wish]=!open['wish '+d.wish];again(`[data-wish="${d.wish}"]`);return true}
 if(d.wpick){const s=soundBy(d.wpick),on=wishOf(s)?.pick===d.src;saveWish(s,{pick:on?'':d.src});again(`[data-wpick="${d.wpick}"][data-src="${d.src}"]`);return true}
 if(d.wnew){const s=soundBy(d.wnew),on=!wishOf(s)?.want;saveWish(s,{want:on});again(on?`[data-w="${d.wnew}"]`:`[data-wnew="${d.wnew}"]`);return true}
 if(d.wdrop){const s=soundBy(d.wdrop);open['wish '+d.wdrop]=false;saveWish(s,{want:false,words:'',pick:''});again(`[data-wish="${d.wdrop}"]`);return true}
 if(d.sendsounds){
  const p=by(d.sendsounds),all=allSounds(p.id).filter(wishOf),wait=all.filter(s=>!wishSent(s)),l=wait.length?wait:all,sent=l.map(s=>({id:s.id,sent:wishText(s)})),anew=l.some(s=>wishOf(s).want);
  if(await copy(b,`Sound requests for ${p.name}:\n${l.map(s=>`- ${s.name} (${s.path}${s.takes.length>1?`, ${s.takes.length} takes`:''})\n  ${wishText(s)}`).join('\n')}\n\n${anew?'For each different one, make 2 or 3 new takes and push them beside the old ones, so I can compare them in Save Point. Keep the old sound in the game until I pick.':'Use just those takes in the game. Keep the other files.'}`,'Copied')){
   if(p.lead)globalThis.open(p.lead,'_blank','noopener,noreferrer');
   for(const s of l)if(wishes[s.id])await saveWish(s,{});
   if(await post('asked',{sounds:sent})===200)poll(true)
  }
  return true
 }
}
document.addEventListener('input',ev=>{
 const x=ev.target;
 if(x.id==='sound-search'){open.soundSearch=x.value;$('#sound-list').innerHTML=soundList();soundPaint()}
 else if(x.dataset?.w){const s=soundBy(x.dataset.w);if(s){saveWish(s,{words:x.value},600);soundBars()}}
});
