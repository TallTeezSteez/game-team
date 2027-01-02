import {createServer} from 'node:http';
import {randomUUID,createHash,createPublicKey,verify} from 'node:crypto';
import {DatabaseSync} from 'node:sqlite';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {readAll,works,key,chat,kindOf,nameOf as repoOf,numbering,reach,bare,word,MARK,MADE,WORDS} from './boards.mjs';
import {locate,readPage,readPicture,frameArt} from './pages.mjs';
import {library,MAX_FILE,galleryItems} from './library.mjs';
import {media} from './media.mjs';

const root=path.dirname(fileURLToPath(import.meta.url)),PORT=48172,EVERY=120000;
const own=path.resolve(process.env.SAVEPOINT_OWN||root),read=name=>fs.readFileSync(path.join(root,name));
// snapshot.json and art/ are the owner's own: their projects, a first reading and pictures. Without them the page starts empty.
export const shipped={zone:process.env.TZ||Intl.DateTimeFormat().resolvedOptions().timeZone,words:[],projects:[],feed:{projects:{}},...(fs.existsSync(path.join(own,'snapshot.json'))?JSON.parse(fs.readFileSync(path.join(own,'snapshot.json'),'utf8')):{})};
const KINDS=['Games','Apps','Websites and tools'],COLOURS=['#f0a35a','#a98bff','#43c7d9','#6fd08c','#e8d26a','#ff8f8f','#76dfba','#8cbeff'];
const REPO=/^(?:[A-Za-z0-9-]{1,40}\/)?[A-Za-z0-9._-]{1,100}$/;
export const link=x=>typeof x==='string'&&x.length<=600&&(/^https:\/\/[^\s"<>]+$/.test(x)||/^(?:drift|obsidian):\/\/(?:open|search)\?[^\s"<>]+$/.test(x));
const PICTURE=/^(?:\/art\/)?[a-z0-9-]+\.(?:webp|jpg|png)$/;
const text=(x,max)=>typeof x==='string'&&x.trim().length>0&&x.length<=max;
const projectId=repo=>'p'+key(repo.toLowerCase());

export function openStore(file,folder=''){
 const db=new DatabaseSync(file);
 // feed row 1 and the notes belong to the first Savepoint and stay as they are, so going back always works.
 db.exec(`PRAGMA busy_timeout=4000; PRAGMA journal_mode=WAL;
 CREATE TABLE IF NOT EXISTS feed(id INTEGER PRIMARY KEY, data TEXT NOT NULL);
 CREATE TABLE IF NOT EXISTS notes(id TEXT PRIMARY KEY, game TEXT NOT NULL, kind TEXT NOT NULL, body TEXT NOT NULL, archived INTEGER NOT NULL, revision INTEGER NOT NULL, modified TEXT NOT NULL);
 CREATE TABLE IF NOT EXISTS answers(id TEXT PRIMARY KEY, project TEXT NOT NULL, question TEXT NOT NULL, answer TEXT NOT NULL, modified TEXT NOT NULL);
 CREATE TABLE IF NOT EXISTS sent(id TEXT PRIMARY KEY, answer TEXT NOT NULL, at TEXT NOT NULL);
 CREATE TABLE IF NOT EXISTS sounds(id TEXT PRIMARY KEY, project TEXT NOT NULL, data TEXT NOT NULL);
 CREATE TABLE IF NOT EXISTS settings(id INTEGER PRIMARY KEY, data TEXT NOT NULL)`);
 const row=(table,id,other)=>{const x=db.prepare(`SELECT data FROM ${table} WHERE id=?`).get(id);return x?JSON.parse(x.data):structuredClone(other)};
 const put=(table,id,data)=>db.prepare(`INSERT INTO ${table} VALUES (?,?) ON CONFLICT(id) DO UPDATE SET data=excluded.data`).run(id,JSON.stringify(data));
 const store={
  feed:()=>row('feed',2,shipped.feed),
  saveFeed(x){
   const s=store.settings(),before=store.feed(),kept=carry(s,store.projects(),before,x);let changed=kept!==s;
   for(const [id,d] of Object.entries(x.projects)){
    const old=before.projects[id]?.gid;
    if(old&&d.gid&&d.gid!==old){kept.projects[id]={...kept.projects[id],stream:false,shared:[]};changed=true}
   }
   if(changed)store.saveSettings(kept);put('feed',2,x);store.remember()
  },
  // Writes down which work on GitHub each hidden thing is about, with the full name of its project. So it stays hidden under any name, in every
  // project, and also when its own project is taken off the page.
  remember(){
   const s=store.settings();if(!s.hidden.length)return;const is=workOf(store.projects(),store.feed(),s),work={...s.work},title=titlesOf(store.projects(),store.feed()),label={...s.label};
   for(const id of s.hidden){const l=[...new Set([...(work[id]||[]),...(is.get(id)||[])])];if(l.length)work[id]=l;if(title.has(id))label[id]=title.get(id)}
   if(JSON.stringify([work,label])!==JSON.stringify([s.work||{},s.label||{}]))store.saveSettings({...s,work,label})
  },
  settings:()=>row('settings',1,{words:shipped.words,hidden:[],projects:{}}),saveSettings:x=>put('settings',1,x),
  projects(){
   const mine=store.settings().projects,ids=new Set(shipped.projects.map(p=>p.id));
   return [...shipped.projects.map(p=>({...p,...mine[p.id]})),...Object.entries(mine).filter(([id])=>!ids.has(id)).map(([id,p])=>({...p,id,added:true}))]
    .filter(p=>!p.removed).sort((a,b)=>KINDS.indexOf(a.kind)-KINDS.indexOf(b.kind))
  },
  notes:()=>db.prepare('SELECT * FROM notes ORDER BY modified DESC').all(),
  answers:()=>Object.fromEntries(db.prepare('SELECT id,answer FROM answers').all().map(x=>[x.id,x.answer])),
  // Which answers were copied for the Lead, and when. Another answer after that counts as not sent.
  sent:()=>Object.fromEntries(db.prepare('SELECT id,answer,at FROM sent').all().map(x=>[x.id,{answer:x.answer,at:x.at}])),
  send(x){
   const l=x?.answers;if(!Array.isArray(l)||!l.length||l.length>100||!l.every(a=>/^[0-9a-f]{16}$/.test(a?.id)&&text(a.answer,4000)))return 400;
   const there=new Set(questions(store).map(q=>q.id));if(!l.every(a=>there.has(a.id)))return 409;
   const at=new Date().toISOString();for(const a of l)db.prepare('INSERT INTO sent VALUES (?,?,?) ON CONFLICT(id) DO UPDATE SET answer=excluded.answer,at=excluded.at').run(a.id,a.answer,at);return 200
  },
  // What the owner wants with a sound: another one, in their words, or only this take of it. "sent" is what was last copied for the Lead.
  wishes:()=>Object.fromEntries(db.prepare('SELECT id,data FROM sounds').all().map(x=>[x.id,JSON.parse(x.data)])),
  sound(x,there){
   const s=there.find(s=>s.id===x?.id);if(!s)return 409;
   if(typeof x.want!=='boolean'||typeof x.words!=='string'||x.words.length>1000||typeof x.pick!=='string'||x.pick&&!s.takes.some(t=>t.src===x.pick))return 400;
   if(!x.want&&!x.pick){db.prepare('DELETE FROM sounds WHERE id=?').run(s.id);return 200}
   const was=store.wishes()[s.id];
   db.prepare('INSERT INTO sounds VALUES (?,?,?) ON CONFLICT(id) DO UPDATE SET data=excluded.data').run(s.id,s.project,JSON.stringify({want:x.want,words:x.want?x.words.trim():'',pick:x.pick,...(was?.sent&&{sent:was.sent,at:was.at})}));return 200
  },
  asked(x){
   const l=x?.sounds;if(!Array.isArray(l)||!l.length||l.length>200||!l.every(s=>/^[0-9a-f]{16}$/.test(s?.id)&&text(s.sent,1400)))return 400;
   const now=store.wishes(),at=new Date().toISOString();if(!l.every(s=>now[s.id]))return 409;
   for(const s of l)db.prepare('UPDATE sounds SET data=? WHERE id=?').run(JSON.stringify({...now[s.id],sent:s.sent,at}),s.id);return 200
  },
  // Every answer with its question, the newest first.
  said:()=>db.prepare('SELECT id,project,question,answer,modified FROM answers ORDER BY modified DESC').all(),
  note(x){
   if(!store.projects().some(p=>p.id===x?.game)||!['Idea','Decision','Playtest','Question'].includes(x.kind)||!text(x.body,4000)||typeof x.archived!=='boolean')return 400;
   const vals=[x.game,x.kind,x.body.trim(),Number(x.archived),new Date().toISOString()];
   if(x.id===undefined){db.prepare('INSERT INTO notes(game,kind,body,archived,modified,id,revision) VALUES (?,?,?,?,?,?,1)').run(...vals,randomUUID());return 201}
   if(typeof x.id!=='string'||!Number.isSafeInteger(x.revision))return 400;
   return db.prepare('UPDATE notes SET game=?,kind=?,body=?,archived=?,modified=?,revision=revision+1 WHERE id=? AND revision=?').run(...vals,x.id,x.revision).changes?200:409
  },
  answer(x){
   if(!/^[0-9a-f]{16}$/.test(x?.id)||typeof x.answer!=='string'||x.answer.length>4000)return 400;
   if(!x.answer.trim()){db.prepare('DELETE FROM answers WHERE id=?').run(x.id);return 200}
   const ask=questions(store).find(q=>q.id===x.id);if(!ask)return 409;
   db.prepare('INSERT INTO answers VALUES (?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET answer=excluded.answer,modified=excluded.modified').run(x.id,ask.project,ask.title,x.answer,new Date().toISOString());return 200
  },
  hide(x){
   if(!/^[0-9a-f]{16}$/.test(x?.id)||typeof x.hidden!=='boolean')return 400;
   const s=store.settings(),set=new Set(s.hidden);
   // Something that isn't on the page anymore: all that was hidden together with it is let go.
   if(x.left===true&&!x.hidden){for(const id of together(s).find(l=>l.includes(x.id))||[])set.delete(id);store.saveSettings(kept(s,set));return 200}
   // A job's issue goes along: once it's finished it may come back under the issue's own name.
   const ids=[x.id],f=store.feed().projects;for(const p of store.projects())for(const j of [...(f[p.id]?.board?.jobs||[]),...(f[p.id]?.todo||[])])if(j.issue&&idOf(p,j.title)===x.id)ids.push(key(p.id,'issue',String(j.issue)));
   // Which project it belongs to, so what is hidden in one leaves the others as they are.
   const at=x.hidden&&ownerOf(store.projects(),f)(x.id);
   const by={...s.by};if(x.hidden){for(const id of ids)set.add(id);if(ids[1])by[ids[0]]=ids.slice(1)}else show(set,by,ids);
   store.saveSettings(kept({...s,by,where:{...s.where,...(at&&Object.fromEntries(ids.map(id=>[id,at])))}},set));store.remember();
   // What is hidden now goes before what was shown earlier. And showing one line always works: whatever else hides it, also a question that isn't on
   // the board anymore, no longer counts for this one.
   const now=store.settings(),net=netOf(store.projects(),store.feed(),now),open={...now.open};
   if(x.hidden)for(const id of ids)for(const n of now.work?.[id]||[])delete open[net.full.again(n)];
   else for(const n of net.nodes(x.id))for(const seed of net.behind(n))open[seed]=[...new Set([...(open[seed]||[]),n])];
   store.saveSettings({...now,open:Object.fromEntries(Object.entries(open).filter(([seed])=>net.hand.has(seed)))});return 200
  },
  words(x){
   if(!Array.isArray(x?.words)||x.words.length>200||!x.words.every(w=>text(w,80)))return 400;
   const s=store.settings();s.words=[...new Set(x.words.map(w=>w.trim()))];store.saveSettings(s);return 200
  },
  project(x,automatic=false){
   const s=store.settings(),known=store.projects().find(p=>p.id===x?.id);
   if(x?.id===undefined){
    if(!text(x?.name,60)||!KINDS.includes(x.kind)||!REPO.test(x.repo||'')||/(^|\/)\.+$/.test(x.repo))return 400;
    // Also under a name it had before, or got since.
    const feed=store.feed(),owner=shipped.owner||feed.owner||'',site=numbering(feed,store.projects(),owner).first;
    if(store.projects().some(p=>p.repo&&site(repoOf(p,owner))===site(repoOf(x,owner))))return 409;
    const back=shipped.projects.find(p=>p.repo?.toLowerCase()===x.repo.toLowerCase());
    // A new project stays off the stream until the owner turns it on.
    s.skip=(s.skip||[]).filter(n=>n!==x.repo.toLowerCase());
    s.projects[back?.id||projectId(x.repo)]={name:x.name.trim(),kind:x.kind,automatic,repo:x.repo,line:text(x.line,140)?x.line.trim():'',typed:true,stream:false,...(back?{}:{c:COLOURS[store.projects().length%COLOURS.length]})};
   }else{
    if(!known)return 400;
    const change={};
    if(x.approve!==undefined){
     if(!/^[a-f0-9]{64}$/.test(x.approve)||typeof x.show!=='boolean')return 400;
     const shared=new Set(known.shared||[]);if(x.show)shared.add(x.approve);else shared.delete(x.approve);
     change.shared=[...shared];
     const withheld=new Set(known.withheld||[]);if(x.show)withheld.delete(x.approve);else withheld.add(x.approve);
     change.withheld=[...withheld]
    }
    if(typeof x.stream==='boolean')change.stream=x.stream;
    if(x.removed===true){change.removed=true;if(known.repo)s.skip=[...new Set([...(s.skip||[]),known.repo.toLowerCase()])]}
    if(x.name!==undefined){if(!text(x.name,60))return 400;change.name=x.name.trim()}
    if(x.kind!==undefined){if(!KINDS.includes(x.kind))return 400;change.kind=x.kind;change.automatic=false}
    if(x.line!==undefined){if(typeof x.line!=='string'||x.line.length>140)return 400;change.line=x.line.trim();change.typed=true}
    // Pictures: find them by itself or not, which one comes first, and which ones stay off the page.
    if(typeof x.find==='boolean')change.find=x.find;
    if(x.first!==undefined||x.off!==undefined){
     const n=x.first??x.off;if(!PICTURE.test(n||''))return 400;
     if(x.first)change.first=n;else if((known.mine||[]).includes(n)){change.mine=known.mine.filter(m=>m!==n)}else{const l=new Set(known.off||[]);l.delete(n)||l.add(n);change.off=[...l].slice(-60)}
     // The cover is always a picture you can see.
     if(x.first)change.off=(known.off||[]).filter(m=>m!==n)
    }
    if(x.lead!==undefined){if(x.lead!==''&&!chat(x.lead))return 400;change.lead=x.lead}
    if(x.links!==undefined){if(!Array.isArray(x.links)||x.links.length>12||!x.links.every(l=>text(l?.name,60)&&link(l.url)))return 400;change.links=x.links.map(l=>({name:l.name.trim(),url:l.url}))}
    // Who builds this with the owner. Names never go to viewers.
    if(x.with!==undefined){if(!Array.isArray(x.with)||x.with.length>12||!x.with.every(n=>text(n,40)))return 400;change.with=[...new Set(x.with.map(n=>n.trim()))]}
    if(!Object.keys(change).length)return 400;
    s.projects[x.id]={...s.projects[x.id],...change};if(change.removed&&known.added)delete s.projects[x.id];
   }
   store.saveSettings(s);return 200
  },
  // A picture the owner gave. The page makes it small first.
  picture(x){
   const p=store.projects().find(p=>p.id===x?.id),data=typeof x?.data==='string'&&/^[A-Za-z0-9+/]+=*$/.test(x.data)?Buffer.from(x.data,'base64'):null,kind=data&&kindOf(data);
   if(!p||!kind||!folder||(p.mine||[]).length>11)return 400;
   const name=`own-${createHash('sha256').update(p.id).update(data).digest('hex').slice(0,16)}.${kind}`;fs.writeFileSync(path.join(folder,name),data);
   const s=store.settings();s.projects[p.id]={...s.projects[p.id],mine:[...(p.mine||[]).filter(m=>m!==name),name],first:name};store.saveSettings(s);return 200
  },
  // Puts a new GitHub project on the page by itself: only when the owner wants that, only fresh ones, and never one they took off.
  auto(x){if(typeof x?.on!=='boolean')return 400;const s=store.settings();s.auto=x.on;store.saveSettings(s);if(x.on)store.addNew();return 200},
  discover(feed){
   const s=store.settings();if(!(s.auto??shipped.auto))return [];
   const owner=shipped.owner||feed.owner||'',short=x=>x?.toLowerCase().startsWith(owner.toLowerCase()+'/')?x.slice(owner.length+1).toLowerCase():x?.toLowerCase();
   const projects=store.projects(),have=new Set([...(s.skip||[]),...(shipped.skip||[]),...[...shipped.projects,...projects].map(p=>p.repo)].filter(Boolean).map(short));
   // One that only got another name on GitHub isn't a new one.
   const mine=x=>x.slice(owner.length+1);for(const g of feed.called||[]){const l=g.filter(x=>x.startsWith(owner.toLowerCase()+'/')).map(mine);if(l.some(x=>have.has(x)))for(const x of l)have.add(x)}
   // A private game can be here before its repo. Only join them when both its title and ID agree, with no other match on either side.
   const found=feed.found||[],compact=x=>x?.toLowerCase().replace(/[\s._-]+/g,''),local=new Map();
   for(const p of projects)if(!p.repo&&!p.automatic&&p.kind==='Games'&&p.stream===false){
    const n=compact(p.name);
    if(!n||n!==compact(p.id)||projects.some(q=>q!==p&&[q.name,q.id,short(q.repo)].some(x=>compact(x)===n)))continue;
    if(found.filter(f=>compact(f.repo)===n).length===1)local.set(n,p)
   }
   return found.filter(f=>!have.has(short(f.repo))&&!have.has(short(feed.ids?.[f.id]))&&Date.now()-Date.parse(f.saved)<60*864e5&&REPO.test(f.repo))
    .map(f=>{
     const p=local.get(compact(f.repo));if(p)return {...p,repo:f.repo,attach:true};
     return {id:projectId(f.repo),name:f.repo.replace(/[-_.]+/g,' ').trim().replace(/\b[a-z]/g,c=>c.toUpperCase()).slice(0,60)||f.repo,kind:f.game?'Games':'Apps',repo:f.repo}
    })
  },
  addNew(){
   const feed=store.feed();
   for(const {id,attach,...p} of store.discover(feed)){
    if(!attach){store.project(p,true);continue}
    const s=store.settings();s.projects[id]={...s.projects[id],repo:p.repo};store.saveSettings(s)
   }
   // A game may get its board or its team after its first save. A kind chosen by hand always wins.
   const s=store.settings();let changed=false;
   for(const [id,p] of Object.entries(s.projects))if(p.automatic&&p.kind==='Apps'){
    const d=feed.projects[id];
    if(d?.board?.game||d?.gameTeam||feed.found?.some(f=>f.game&&f.repo===p.repo)){p.kind='Games';changed=true}
   }
   if(changed)store.saveSettings(s)
  },
  close:()=>db.close()
 };
 store.remember();return store
}
// The settings with these hidden things, and for each the project it is in, as far as it's known.
const kept=(s,hidden)=>{const list=[...hidden].slice(-2000),only=m=>Object.fromEntries(list.filter(id=>m?.[id]).map(id=>[id,m[id]]));return {...s,hidden:list,where:only(s.where),by:only(s.by),work:only(s.work),label:only(s.label)}};
// The hidden IDs in groups: a name, its issue, and the names it had before.
const together=s=>{let all=[];for(const id of s.hidden){const l=[id,...(s.by?.[id]||[]).filter(x=>s.hidden.includes(x))],same=all.filter(g=>g.some(x=>l.includes(x)));all=[...all.filter(g=>!same.includes(g)),[...new Set([...same.flat(),...l])]]}return all};
// "by" says for a hidden name what it's hidden by: its issue, or the name it had before. Showing it again shows all the names of that issue,
// and the names from before too, once nothing else is hidden by them. So nothing stays behind that keeps other work off the stream.
function show(hidden,by,ids){
 const out=[...ids,...[...hidden].filter(id=>by[id]?.some(x=>ids.includes(x)))];
 for(const id of out){hidden.delete(id);for(const x of by[id]||[])if(hidden.has(x)&&![...hidden].some(o=>by[o]?.includes(x)))out.push(x)}
}
// The numbers that each thing the owner can hide is about, by its ID: all that its line names, in any column.
const workOf=(projects,feed,set)=>{
 const owner=shipped.owner||feed.owner||'',full=numbering(feed,projects,owner,set.skip),out=new Map(),add=(id,l)=>{if(l.length)out.set(id,[...(out.get(id)||[]),...l])},seen=new Set();
 for(const p of projects)if(p.repo)for(const d of [feed.projects[p.id],feed.projects[p.id]?.safe])if(d){
  const num=x=>{const y=full(p,x);seen.add(y);return y};
  for(const x of [...(d.board?.jobs||[]),...(d.board?.asks||[])])add(idOf(p,x.title),[x.issue,...(x.of||[])].filter(Boolean).map(num));
  for(const x of d.todo||[])if(x.issue)add(idOf(p,x.title),[num(x.issue)]);
  for(const x of [...(d.history||[]),...(d.board?.done||[])])if(x[2])add(idOf(p,x[0]),[num(x[2])]);
  for(const x of [...(d.pulls||[]),...(d.drafts||[])])num(x.number);for(const x of d.changes||[])if(x[2])num(x[2]);for(const x of (d.links||[]).flat(2))num(x)
 }
 for(const p of projects)if(p.repo){const start=full.first(repoOf(p,owner))+'#';for(const x of seen)if(x.startsWith(start))for(const kind of ['issue','pull'])add(key(p.id,kind,x.slice(start.length)),[x])}
 return out
};
// Everything that can be hidden and what it names: work on GitHub as "somebody/kit#12", a question or a job without an issue as "@" and its ID. Tells for
// each whether something hidden by hand is behind it. "extra" says what else has to stay away.
const netOf=(projects,feed,set,extra=()=>false)=>{
 const owner=shipped.owner||feed.owner||'',full=numbering(feed,projects,owner,set.skip),again=x=>x[0]==='@'?x:full.again(x),ids=new Map(),list=[],first=new Set();
 const hand=new Set((set.hidden||[]).flatMap(id=>set.work?.[id]||[]).map(again)),open=new Map();for(const [seed,l] of Object.entries(set.open||{}))open.set(again(seed),[...(open.get(again(seed))||[]),...l.map(again)]);
 const node=(p,x,ask)=>x.issue&&!ask?full(p,x.issue):'@'+idOf(p,x.title);
 for(const p of projects)for(const d of [feed.projects[p.id],feed.projects[p.id]?.safe])if(d){
  const put=(at,...more)=>{const l=more.map(l=>(l||[]).filter(Boolean).map(x=>full(p,x)));list.push([at,...l]);if(l.flat().some(x=>extra(p,x)))first.add(at)},name=(id,at)=>ids.set(id,(ids.get(id)||new Set()).add(at));
  if(p.repo){
   for(const [n,...more] of d.links||[])put(full(p,n),...more);for(const x of [...(d.changes||[]),...(d.history||[])])if(x[2])put(full(p,x[2]),x[3]);
   for(const x of [...(d.pulls||[]),...(d.drafts||[])]){put(full(p,x.number),x.refs);name(key(p.id,'pull',String(x.number)),full(p,x.number))}
  }
  for(const [l,ask] of [[d.board?.jobs],[d.todo],[d.board?.asks,true]])for(const x of l||[]){const at=node(p,x,ask);put(at,ask?[x.issue,...(x.of||[])]:x.of);name(idOf(p,x.title),at)}
 }
 let all;const names=new Map();for(const [at,...l] of list)names.set(at,[...(names.get(at)||[]),...l.flat()]);
 return {full,hand,node,open:x=>!!open.get(x)?.includes(x),nodes:id=>[...(ids.get(id)||[])],
  has:x=>(all??=[...open].filter(([seed])=>hand.has(seed)).reduce((out,[seed,but])=>{for(const x of reach(list,[seed],but))out.add(x);return out},reach(list,[...first,...[...hand].filter(x=>!open.has(x))]))).has(x),
  behind:at=>{const seen=new Set([at]);for(const x of seen)for(const y of names.get(x)||[])seen.add(y);return [...seen].filter(x=>hand.has(x))}}
};
// The words of everything that can be hidden, by its ID.
const titlesOf=(projects,feed)=>{
 const out=new Map(),add=(id,t)=>{if(t&&!out.has(id))out.set(id,String(t).replace(MARK,'').trim().slice(0,140))};
 for(const p of projects){const d=feed.projects[p.id]||{},b=d.board;
  for(const x of [...(b?.jobs||[]),...(b?.asks||[]),...(d.todo||[])]){add(idOf(p,x.title),x.title);if(x.issue)add(key(p.id,'issue',String(x.issue)),x.title)}
  for(const x of [...(d.pulls||[]),...(d.drafts||[])])add(key(p.id,'pull',String(x.number)),x.title);
  for(const x of [...(d.history||[]),...(b?.done||[])]){add(idOf(p,x[0]),x[0]);if(x[2])add(key(p.id,'issue',String(x[2])),x[0])}}
 return out
};
// Finds the project of something hidden: every ID is made from its project and a title or a number.
const ownerOf=(projects,feed)=>{
 const all=new Map();
 for(const p of projects){
  const d=feed[p.id]||{},b=d.board,add=x=>all.set(x,p.id);
  for(const x of [...(b?.jobs||[]),...(b?.asks||[]),...(d.todo||[])]){add(idOf(p,x.title));if(x.issue)add(key(p.id,'issue',String(x.issue)))}
  for(const x of [...(d.history||[]),...(b?.done||[])]){add(idOf(p,x[0]));if(x[2])add(key(p.id,'issue',String(x[2])))}
  for(const x of [...[...(d.pulls||[]),...(d.drafts||[])].map(x=>x.number),...(d.changes||[]).map(x=>x[2])])if(x)add(key(p.id,'pull',String(x)))
 }
 return id=>all.get(id)
};
// Something hidden stays hidden under a new title. With an issue it's known by that. Without one, whatever is new on that list stays hidden
// too until the owner shows it: rather one too many than a secret on stream.
export function carry(set,projects,was,now){
 const hidden=new Set(set.hidden),where={...set.where},by={...set.by},link=(id,...more)=>by[id]=[...new Set([...(by[id]||[]),...more.filter(x=>x!==id)])],issue=(p,n)=>key(p.id,'issue',String(n)),names=list=>new Set(list.map(x=>x.title));
 const first=ownerOf(projects,was.projects||{});for(const id of hidden)if(!where[id]&&first(id))where[id]=first(id);
 for(const p of projects){
  const before=new Set(hidden),a=was.projects?.[p.id],b=now.projects?.[p.id];let lost=false;
  for(const part of ['jobs','asks']){
   const old=a?.board?.[part]||[],fresh=b?.board?.[part]||[],left=names(fresh),there=names(old);
   const gone=old.filter(x=>!left.has(x.title)&&(hidden.has(idOf(p,x.title))||part==='jobs'&&x.issue&&hidden.has(issue(p,x.issue))));
   for(const x of fresh){const from=there.has(x.title)?[]:gone.filter(g=>!g.issue||g.issue===x.issue);if(from.length){hidden.add(idOf(p,x.title));link(idOf(p,x.title),...from.map(g=>idOf(p,g.title)))}}
   // A hidden job that has an issue by now is known by it from here on.
   if(part==='jobs'){for(const x of [...old,...fresh])if(x.issue&&hidden.has(idOf(p,x.title))){hidden.add(issue(p,x.issue));link(idOf(p,x.title),issue(p,x.issue))}lost=gone.some(g=>!g.issue);
    // One with an issue, and no finished row has its number or its name: any new row without a number can be it.
    const had=names((a?.board?.done||[]).map(x=>({title:x[0]}))),rows=(b?.board?.done||[]).filter(x=>!had.has(x[0]));
    if(gone.some(g=>g.issue&&!fresh.some(x=>x.issue===g.issue)&&!rows.some(x=>bare(x[0])===bare(g.title)||[x[2],...(x[3]||[])].includes(g.issue))))for(const x of rows)if(!x[2])hidden.add(idOf(p,x[0]))}
  }
  // An open issue of a project without a board: the same, by its number.
  for(const x of [...(a?.todo||[]),...(b?.todo||[])])if(x.issue&&hidden.has(idOf(p,x.title))){hidden.add(issue(p,x.issue));link(idOf(p,x.title),issue(p,x.issue))}
  // The same for finished work. A hidden job that left the board without an issue may be any of what is new there, so all of that waits for the owner.
  const old=new Set((a?.history||[]).map(x=>x[0])),done=b?.history||[],fresh=done.filter(x=>!old.has(x[0]));
  if(lost&&a?.history&&!fresh.some(x=>hidden.has(idOf(p,x[0]))))for(const x of fresh)hidden.add(idOf(p,x[0]));
  for(const x of done)if(x[2]&&hidden.has(idOf(p,x[0])))hidden.add(issue(p,x[2]));
  for(const id of hidden)if(!before.has(id))where[id]=p.id;
 }
 return hidden.size>set.hidden.length||Object.keys(where).length>Object.keys(set.where||{}).length||JSON.stringify(by)!==JSON.stringify(set.by||{})?kept({...set,where,by},hidden):set
}
const idOf=(p,title)=>key(p.id,title);
const questions=db=>{const f=db.feed();return db.projects().filter(p=>f.projects[p.id]?.absent!==2).flatMap(p=>(f.projects[p.id]?.board?.asks||[]).map(a=>({...a,id:idOf(p,a.title),project:p.id})))};

// An older Save Point kept GitHub's description as the owner's line, and nobody can tell anymore who wrote it. So a line from then is only shown to the
// owner, on "Edit this page", until they say it's theirs.
const unsaid=p=>!!(p.added&&p.line&&!p.typed);

// Everything the page shows. On stream, hidden things are left out here, so they never reach the browser.
export function view(db,stream,{preview=false,guest=false,local=false,build='',pictures=()=>true,page=()=>null,files,sounds,waits}={}){
 const feed=db.feed(),owner=shipped.owner||feed.owner||'',set=db.settings(),hidden=new Set(set.hidden),words=set.words.map(w=>w.toLowerCase());
 // The parts of one line are looked at together, and signs don't matter: "Mr. Black" is found where a sentence was cut after "Mr".
 const flat=words.map(word),clear=(...x)=>{if(!stream)return true;const t=x.filter(Boolean).join(' ');return !MARK.test(t)&&!words.some((w,i)=>t.toLowerCase().includes(w)||flat[i].length>2&&word(t).includes(flat[i]))};
 const off=(p,kind,n)=>n!==undefined&&hidden.has(key(p.id,kind,String(n)));
 // Is anything hidden in this project? What was hidden before this page wrote down where could be in any.
 const found=ownerOf(db.projects(),feed.projects),any=new Map();let lost=false;
 for(const id of set.hidden){const at=set.where?.[id]||found(id);if(at)any.set(at,true);else lost=true}
 // A pull request goes with its own switch, and with the job it belongs to. A commit could be any of what is hidden there: it has no number.
 // So does a pull request that names that one, and every line anywhere that names one of them, also in another project: "somebody/kit#12".
 // Viewers get nothing about the work of another project of the owner's that isn't on stream, isn't on the page, or wasn't fully read: nobody knows then
 // what is private there.
 const everyone=db.projects(),names=numbering(feed,everyone,owner,set.skip),site=p=>names.first(repoOf(p,owner)),fine=new Set(),not=new Set();
 for(const p of everyone)if(p.repo){const d=feed.projects[p.id];(p.stream===false||!clear(p.name)||!d||d.ok===false||d.whole===false?not:fine).add(site(p))}
 const unsure=(p,x)=>{const at=x.slice(0,x.lastIndexOf('#'));return stream&&at!==site(p)&&(!fine.has(at)||not.has(at))},net=netOf(everyone,feed,set,unsure);
 const gone=(p,n)=>{if(!n)return false;const x=net.full(p,n);return net.has(x)||(off(p,'issue',n)||off(p,'pull',n))&&!net.open(x)||unsure(p,x)};
 // What has a number of its own goes by that: the net knows what it names. Anything else goes by the numbers in it.
 // The names of hidden issues, for finished work and commits that have no number.
 const called=new Map(),same=(p,t)=>{if(!stream||!hidden.size)return false;if(!called.has(p.id))called.set(p.id,new Set(Object.entries(feed.projects[p.id]?.titles||{}).filter(([n])=>gone(p,+n)).map(x=>x[1])));return called.get(p.id).has(bare(t))};
 const mine=(p,n,all)=>n?gone(p,n):(all||[]).some(x=>gone(p,x));
 // While GitHub answers only in part, viewers get the words of the last full reading.
 const seen=p=>{const d=feed.projects[p.id]||{};return stream&&d.whole===false?{...Object.fromEntries(Object.entries(d).filter(([k])=>!WORDS.includes(k))),...d.safe}:d};
 const items=(p,list,jobs)=>(list||[]).map(({issue,chat,assignment,of,all,...x})=>({...x,...(stream?{}:{issue,chat,assignment}),open:clear(all),id:idOf(p,x.title),hidden:hidden.has(idOf(p,x.title))||(jobs&&issue?gone(p,issue):net.has(net.node(p,{issue,...x},!jobs)))})).filter(x=>!stream||!x.hidden&&!x.secret&&x.open&&clear(x.title,x.detail)&&(x.options||[]).every(o=>clear(o))).map(({open,...x})=>x);
 const pairs=list=>(list||[]).filter(x=>clear(x[0],x[1])).map(x=>stream?x.slice(0,2):x);
 // News, points, steps and milestones that name something hidden go with it. The numbers themselves never leave.
 const free=(p,n)=>!stream||!mine(p,0,n),told=(p,l)=>pairs((l||[]).filter(x=>free(p,x[2])).map(x=>x.slice(0,2))),plan=(p,l)=>(l||[]).filter(x=>free(p,x.of)&&clear(x.title,x.can)).map(({of,...x})=>x);
 const projects=everyone.filter(p=>feed.projects[p.id]?.absent!==2&&(!stream||p.stream!==false&&clear(p.name))).map(p=>{
  const d=seen(p),b=d.board,asks=items(p,b?.asks);
  const agents=p.kind==='Games'?files?.agents?.(p.id,repoOf(p,owner)):undefined;
  // Keep the board's original wording and the linked issue excerpts off stream.
  if(!stream&&b?.context)asks.forEach((a,i)=>{a.context=b.context[i];a.waiting=b.waiting});
  const approved=new Set(p.shared||[]),models=files?.models?.(p.id,repoOf(p,owner)),withheld=new Set(p.withheld||[]);
  for(const id of models?.keys()||[])if(!withheld.has(id))approved.add(id);
  // Hiding the latest preview must not bring an older version back on stream.
  const media=files?galleryItems(files.list(p.id)).filter(x=>x.category!=='sound'&&(!stream||x.ext!=='pdf'&&approved.has(x.id)&&clear(x.name)))
   .map(x=>({src:'/library/'+p.id+'/'+x.id,category:x.category,time:x.time,...(models?.has(x.id)&&{model:true}),
    ...(!stream&&{name:x.name,id:x.id,approved:approved.has(x.id),canShare:x.ext!=='pdf'&&!MARK.test(x.name)&&!words.some(w=>x.name.toLowerCase().includes(w)||word(w).length>2&&word(x.name).includes(word(w)))})})):[];
  const titleArt=media.find(x=>x.category==='title')?.src;
  // The owner's own pictures, then what was found. The last word is the owner's: which one is first, and which ones aren't shown.
  const all=[...new Set([...(p.mine||[]),...(p.find===false?[]:d.pictures||[])].filter(pictures).map(x=>'/pictures/'+x).concat((p.pics||[]).map(x=>`/art/${x}.webp`),p.find===false?[]:(d.gallery||[]).filter(pictures).map(x=>'/pictures/'+x)))],nameOf=x=>x.replace('/pictures/','');
  const pics=all.filter(x=>!(p.off||[]).includes(nameOf(x))).sort((a,b)=>(nameOf(b)===p.first)-(nameOf(a)===p.first)).slice(0,8),icon=d.icon&&pictures(d.icon)?'/pictures/'+d.icon:'';
  // Without a board the same bench is filled from GitHub: open work, finished work that waits for a look, and the open list.
  const asPull=x=>({id:key(p.id,'pull',String(x.number)),title:x.title,hidden:mine(p,x.number,x.refs),secret:MARK.test(x.title),...(stream?{}:{pull:x.number})}),todo=!b&&items(p,(d.todo||[]).map(({busy,...x})=>({...x,state:busy?'open':'hold',secret:MARK.test(x.title)})),true);
  const bench=!b&&(d.ok||[d.drafts,d.pulls,d.todo,d.history].some(x=>x?.length))&&{jobs:[...(d.drafts||[]).map(x=>({...asPull(x),state:'open'})),...(d.pulls||[]).map(x=>({...asPull(x),state:'sent'})),...todo].filter(x=>!stream||!x.hidden&&!x.secret&&clear(x.title))};
  return {id:p.id,name:p.name,kind:p.kind,c:p.c,media,titleArt,line:[!unsaid(p)&&p.line,free(p,d.about?.lineOf)&&d.about?.line].find(x=>x&&clear(x))||'',pics,icon,saved:d.saved,releases:(d.releases||(d.release?[d.release]:[])).filter(x=>clear(x.name)&&clear(x.tag)&&free(p,x.of)).map(({of,...x})=>x),about:d.about&&{intro:clear(d.about.intro)&&free(p,d.about.of)?d.about.intro:'',points:told(p,d.about.points)},...(bench&&{bench}),days:[...new Set(Object.values(d.people||{}).flat())].sort(),...(!stream||guest?{people:d.people||{}}:{}),
   ...(Number.isInteger(agents)&&{agents}),...(p.with?.length&&{shared:true}),...(!stream&&{with:p.with||[],...(waits?.(p.id,d.saved)&&{waits:true})}),
   pulls:(d.pulls||[]).map(x=>({...x,id:key(p.id,'pull',String(x.number)),hidden:mine(p,x.number,x.refs)})).filter(x=>!stream||!x.hidden&&clear(x.title)).map(x=>stream?{id:x.id,title:x.title,since:x.since}:x),
   changes:pairs((d.changes||[]).filter(x=>!stream||!mine(p,x[2],x[3])&&(x[2]||!same(p,x[0]))&&(x[2]&&d.made===MADE||!lost&&!any.has(p.id)))),news:told(p,d.news),milestones:plan(p,d.milestones),
   board:b&&{focus:clear(b.focus)&&free(p,b.of)?b.focus:'',...(b.session&&{session:b.session}),paused:b.paused,steps:plan(p,b.steps),asks,jobs:items(p,b.jobs,true),updated:b.updated},history:pairs((d.history||b?.done||[]).filter(x=>!stream||!hidden.has(idOf(p,x[0]))&&!gone(p,x[2])&&(x[2]||!same(p,x[0]))&&(!x[3]||!mine(p,x[2],x[3])&&(x[2]||!lost&&!any.has(p.id))))),
   ...(stream?{}:{stream:p.stream!==false,repo:p.repo&&(p.repo.includes('/')?p.repo:owner+'/'+p.repo),issue:b?.issue,lead:p.lead||b?.lead||'',ownLead:p.lead||'',links:(p.links||[]).map(l=>({...l,...(page(l.url)&&{page:true})})),ok:!!d.ok,problems:d.problems||{},home:d.home||'',ownLine:unsaid(p)?'':p.line||'',...(unsaid(p)&&{oldLine:p.line}),find:p.find!==false,gallery:all.map(x=>({src:x,name:nameOf(x),mine:(p.mine||[]).includes(nameOf(x)),off:(p.off||[]).includes(nameOf(x))}))})}
 });
 // What is still hidden, but isn't on the page with an eye of its own anymore. Settings has a way back for each.
 const eyes=stream?null:new Set(projects.flatMap(p=>[...(p.board?.jobs||[]),...(p.board?.asks||[]),...(p.bench?.jobs||[]),...p.pulls].map(x=>x.id))),left=stream?[]:together(set).filter(l=>!l.some(id=>eyes.has(id))).map(l=>({id:l[0],title:l.map(id=>set.label?.[id]).find(Boolean)||'',from:projects.find(p=>l.some(id=>set.where?.[id]===p.id))?.name||''}));
 const shown=new Set(projects.flatMap(p=>p.board?.asks||[]).map(a=>a.id)),options=new Set(projects.flatMap(p=>p.board?.asks||[]).flatMap(a=>a.options.map(o=>a.id+o)));
 const answers=Object.fromEntries(Object.entries(db.answers()).filter(([id,a])=>shown.has(id)&&(!stream||options.has(id+a))));
 // For the owner only: what was copied for the Lead, and the last answers whose question has left the board.
 const sent=stream?{}:db.sent(),past=stream?[]:db.said().filter(x=>!shown.has(x.id));
 // Sounds can give a story away, and nobody can read that off a file. So they never go to viewers.
 if(!stream&&sounds){const wishes=db.wishes();for(const p of projects){const l=sounds(p.id);if(l.length)p.sounds=l.map(({project,...s})=>({...s,...(wishes[s.id]&&{wish:wishes[s.id]})}))}}
 if(!stream)for(const p of projects)p.told=past.filter(x=>x.project===p.id).slice(0,5).map(x=>({question:x.question,answer:x.answer,at:x.modified,copied:sent[x.id]?.answer.trim()===x.answer.trim()}));
 const known=new Set(shipped.projects.map(p=>p.repo).concat(db.projects().map(p=>p.repo)).filter(Boolean).map(x=>x.toLowerCase()));
 const away=new Set(shipped.projects.filter(p=>p.repo&&!db.projects().some(x=>x.id===p.id)).map(p=>p.repo.toLowerCase()));
 return {stream,guest,preview,local,build,checked:feed.checked,every:EVERY,zone:shipped.zone,projects,answers,
  ...(stream?{}:{sent:Object.fromEntries(Object.entries(sent).filter(([id])=>shown.has(id))),me:owner,pcs:{...feed.pcs,...(feed.pcs?.repo&&{repo:feed.pcs.repo.includes('/')?feed.pcs.repo:owner+'/'+feed.pcs.repo})},words:set.words,left,auto:!!(set.auto??shipped.auto),notes:db.notes(),others:(feed.others||[]).filter(x=>(!known.has(x.toLowerCase())||away.has(x.toLowerCase()))&&!everyone.some(p=>p.repo&&site(p)===names.first(repoOf({repo:x},owner))))})}
}
const TYPES={'.webp':'image/webp','.jpg':'image/jpeg','.png':'image/png','.svg':'image/svg+xml','.ico':'image/x-icon'};
// Signed in with Cloudflare Access: every request brings a note signed by Cloudflare. Gives the e-mail address in it, or nothing.
export function accessCheck({team,aud},request=fetch){
 const site=`https://${team}.cloudflareaccess.com`;let keys=new Map(),read=0;
 const part=x=>JSON.parse(Buffer.from(x,'base64url'));
 return async token=>{
  try{
   const [head,body,sign,more]=String(token||'').split('.');if(!sign||more!==undefined)return;
   const {alg,kid}=part(head),x=part(body),now=Date.now()/1000;if(alg!=='RS256')return;
   if(!keys.has(kid)&&Date.now()-read>3e4||Date.now()-read>36e5){read=Date.now();const r=await request(site+'/cdn-cgi/access/certs',{signal:AbortSignal.timeout(8000)});if(r.ok)keys=new Map((await r.json()).keys.map(k=>[k.kid,createPublicKey({key:k,format:'jwk'})]))}
   if(!keys.has(kid)||!verify('RSA-SHA256',Buffer.from(head+'.'+body),keys.get(kid),Buffer.from(sign,'base64url')))return;
   if(x.iss!==site||![x.aud].flat().includes(aud)||!(x.exp>now)||x.nbf>now+60||typeof x.email!=='string')return;
   return x.email.toLowerCase()
  }catch{}
 }
}
const CODE=['server.mjs','boards.mjs','pages.mjs','library.mjs','media.mjs','collect.mjs','app.js','sounds.js','factory.js','present.js','template.html','cheat-sheet.html'];
// Changes when the page itself is a newer one, so an open page loads again by itself.
export const build=()=>createHash('sha256').update(CODE.map(x=>fs.existsSync(path.join(root,x))?read(x):'').join('\n')).digest('hex').slice(0,12);
// local: only this PC, no sign-in. access: signed in with Cloudflare Access, else with Tailscale. viewers: other sign-ins that get the stream page and can't change anything.
export function handler({db,owner,url,dir,viewers=[],preview=false,local=false,access,connect,recheck,notes='',files=library(dir),feed=media(dir,files)}){
 const open=preview||local,signed=!open&&access&&/^[a-z0-9-]+$/.test(access.team||'')&&/^[0-9a-f]{64}$/.test(access.aud||'');
 if(!open&&(!owner||!(signed?/^https:\/\/[a-z0-9.-]+$/:/^https:\/\/[a-z0-9.-]+\.ts\.net(?::\d{1,5})?$/).test(url||'')))throw Error('Configure the private URL and owner first.');
 const mail=signed&&(typeof access.check==='function'?access.check:accessCheck(access)),version=build();
 const page=read('template.html'),app=read('app.js'),factory=read('factory.js'),show=read('present.js'),hear=read('sounds.js'),icons=Object.fromEntries(['icon-192.png','icon-512.png'].map(x=>['/'+x,read(x)]));
 const fonts=Object.fromEntries(['figtree.woff2','pixelify-sans.woff2'].map(x=>'fonts/'+x).filter(x=>fs.existsSync(path.join(root,x))).map(x=>['/'+x,read(x)]));
 const manifest={name:'Save Point',short_name:'Save Point',id:'/',start_url:'/',display:'standalone',background_color:'#12111f',theme_color:'#17152a',icons:[192,512].map(n=>({src:`/icon-${n}.png`,sizes:`${n}x${n}`,type:'image/png',purpose:'any maskable'}))};
 // Pages that also work by a double-click, so their script is inside them.
 const whole=Object.fromEntries(['cheat-sheet'].filter(x=>fs.existsSync(path.join(root,x+'.html'))).map(x=>['/'+x,read(x+'.html')]));
 // A browser counts Windows line ends as normal ones before it checks a script.
 const hash=x=>[...x.toString().replace(/\r\n?/g,'\n').matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m=>`'sha256-${createHash('sha256').update(m[1]).digest('base64')}'`).join(' ');
 const sounds=id=>feed.sounds(id).map(({key:k,...s})=>({...s,id:key(id,'sound',k),project:id}));
 const art=new Set(fs.existsSync(path.join(own,'art'))?fs.readdirSync(path.join(own,'art')):[]),folder=path.join(dir,'pictures');
 const writes={note:'note',answer:'answer',hide:'hide',words:'words',project:'project',sent:'send',picture:'picture',auto:'auto',sound:'sound',asked:'asked'};
 return async(req,res)=>{
  function reply(status=200,data={},type='application/json; charset=utf-8',script="'self'",cache='private, no-store'){
   res.writeHead(status,{'Content-Type':type,'Cache-Control':cache,'Referrer-Policy':'no-referrer','X-Content-Type-Options':'nosniff','X-Frame-Options':'DENY',
   'Content-Security-Policy':`default-src 'none'; script-src ${script}; style-src 'unsafe-inline'; img-src 'self' data:; font-src 'self'; connect-src 'self'; manifest-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'`});
   res.end(typeof data==='string'||Buffer.isBuffer(data)?data:JSON.stringify(data))
  }
  try{
   if(req.socket.remoteAddress!=='127.0.0.1')return reply(403);
   const alone=open,who=alone?undefined:mail?await mail(req.headers['cf-access-jwt-assertion']):req.headers['tailscale-user-login']?.toLowerCase();
   if(alone&&req.headers.host!=='127.0.0.1:'+PORT)return reply(403);
   const guest=!alone&&who!==owner.toLowerCase();
   if(guest&&(!who||!viewers.some(v=>v.toLowerCase()===who)))return reply(403);
   if(req.headers.origin&&req.headers.origin!==url)return reply(403);
   const at=req.url.split('?')[0];
   if(req.method==='GET'){
    if(at==='/')return reply(200,page,'text/html; charset=utf-8');
    if(at==='/app.webmanifest')return reply(200,manifest,'application/manifest+json');
    if(Object.hasOwn(icons,at))return reply(200,icons[at],'image/png',undefined,'private, max-age=86400');
    if(Object.hasOwn(fonts,at))return reply(200,fonts[at],'font/woff2',undefined,'private, max-age=604800');
    if(at==='/app.js')return reply(200,app,'text/javascript; charset=utf-8');
    if(at==='/factory.js')return reply(200,factory,'text/javascript; charset=utf-8');
    if(at==='/sounds.js')return reply(200,hear,'text/javascript; charset=utf-8');
    if(at==='/present.js')return reply(200,show,'text/javascript; charset=utf-8');
    if(Object.hasOwn(whole,at))return reply(200,whole[at],'text/html; charset=utf-8',hash(whole[at]));
    if(at==='/api/state')return reply(200,view(db,guest||req.url.endsWith('?stream=1'),{preview,guest,local,files,sounds,waits:feed.waits,build:version,pictures:x=>fs.existsSync(path.join(folder,x)),page:u=>!guest&&locate(notes,u)}));
    const asset=at.match(/^\/library\/([\w-]+)\/([a-f0-9]{64})$/);
    if(asset){
     const [,project,hash]=asset;
     const allowed=()=>guest?view(db,true,{guest,files}).projects.some(p=>p.id===project&&p.media.some(x=>x.src===at)):db.projects().some(p=>p.id===project);
     if(!allowed())return reply(404);
     const got=await files.get(project,hash);
     if(!got||guest&&!allowed())return reply(404);
     if(got.type==='application/pdf')res.setHeader('Content-Disposition','inline; filename="reference.pdf"');
     return reply(200,got.data,got.type)
    }
    // A page from the owner's notes: /api/page/<project>/<which link>, and its pictures below that. Never for a viewer.
    const [,id,n,picture]=at.match(/^\/api\/page\/([\w-]+)\/(\d{1,2})(?:\/([\w-]{1,80}))?$/)||[];
    if(id&&!guest){
     const links=db.projects().find(p=>p.id===id)?.links||[],file=locate(notes,links[n]?.url);if(!file)return reply(404);
     if(picture){const x=readPicture(file,picture);return x?reply(200,x.data,x.type,undefined,'private, max-age=86400'):reply(404)}
     const x=readPage(file),art=x.board?[]:links.flatMap((l,i)=>{const f=locate(notes,l.url);return f&&f!==file?frameArt(f).map(([name,pic])=>[name,`/api/page/${id}/${i}/${pic}`]):[]});
     return reply(200,{...x,art})
    }
    const [,where,name]=at.match(/^\/(art|pictures)\/([a-z0-9-]+\.(?:webp|jpg|png|svg|ico))$/)||[];
    // A viewer gets the pictures their own page shows, and the cheat sheet's.
    if(where&&guest&&!view(db,true,{guest,pictures:x=>fs.existsSync(path.join(folder,x))}).projects.some(p=>p.pics.includes(at)||p.icon===at)&&!(where==='art'&&/^(style|world|cam)-/.test(name)&&!shipped.projects.some(p=>p.pics?.includes(name.slice(0,-5)))))return reply(404);
    if(where==='art'&&art.has(name))return reply(200,fs.readFileSync(path.join(own,'art',name)),TYPES[path.extname(name)],undefined,'private, max-age=86400');
    if(where==='pictures'&&fs.existsSync(path.join(folder,name)))return reply(200,fs.readFileSync(path.join(folder,name)),TYPES[path.extname(name)],undefined,'private, max-age=86400');
    return reply(404)
   }
   const action=at.slice(5);if(guest)return reply(403);
   if(req.method==='POST'&&at==='/api/import'){
    if(req.headers.origin!==url||req.headers['x-savepoint']!=='import')return reply(403);
    const id=req.headers['x-project'],category=req.headers['x-category'];
    if(!db.projects().some(p=>p.id===id)||category==='sound')return reply(400);
    let name;try{name=decodeURIComponent(req.headers['x-name']||'')}catch{return reply(400)}
    const chunks=[];let size=0;
    for await(const chunk of req){size+=chunk.length;if(size>MAX_FILE)return reply(413);chunks.push(chunk)}
    return reply(await files.save(id,name,Buffer.concat(chunks),category)?201:400)
   }
   if(req.method!=='POST'||!at.startsWith('/api/')||!(Object.hasOwn(writes,action)||['connect','check'].includes(action)))return reply(405);
   if(req.headers.origin!==url||req.headers['content-type']!=='application/json'||req.headers['x-savepoint']!==action)return reply(403);
   let body='';req.setEncoding('utf8');
   for await(const chunk of req){body+=chunk;if(body.length>(action==='picture'?4e6:24576))return reply(413)}
   try{body=JSON.parse(body)}catch{return reply(400)}
   // Reads GitHub now instead of at the next turn.
   if(action==='check')return preview||!recheck?reply(403):reply(await recheck());
   if(action==='connect'){
    if(preview||!connect)return reply(403);
    if(typeof body?.token!=='string'||!/^github_pat_[A-Za-z0-9_]{30,240}$/.test(body.token))return reply(400);
    return reply(await connect(body.token))
   }
   if(action==='sound')return reply(db.sound(body,db.projects().flatMap(p=>sounds(p.id))));
   return reply(db[writes[action]](body))
  }catch(e){console.error('Request failed:',e.message);return res.headersSent?res.end():reply(500)}
 }
}
if(process.argv[1]&&path.resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 const preview=process.argv.includes('--preview'),local=process.argv.includes('--local');
 const dir=path.resolve(process.env.SAVEPOINT_DATA||path.join(root,preview?'preview-data':'data'));
 fs.mkdirSync(path.join(dir,'pictures'),{recursive:true,mode:0o700});
 const config=preview||local?{url:'http://127.0.0.1:'+PORT,owner:''}:JSON.parse(fs.readFileSync(path.join(dir,'settings.json'),'utf8').replace(/^\uFEFF/,''));
 const notes=process.env.SAVEPOINT_NOTES||path.join(dir,'notes');
 const db=openStore(path.join(dir,'savepoint.db'),path.join(dir,'pictures')),file=path.join(dir,'github.token');
 const savePicture=(name,data)=>fs.writeFileSync(path.join(dir,'pictures',name),data);
 const fresh=(token,feed)=>readAll(db.projects(),feed,token,{zone:shipped.zone,owner:shipped.owner,discover:db.discover,gallery:shipped.gallery,savePicture,hasPicture:name=>fs.existsSync(path.join(dir,'pictures',name))});
 let generation=0,busy=false,timer;
 async function connect(token){
  if(busy)return 409;busy=true;
  try{
   const old=db.feed();for(const p of Object.values(old.projects))p.complete=false;
   const data=await fresh(token,old);
   if(!await works(token,db.projects(),data))return 422;
   const tmp=path.join(dir,randomUUID()+'.tmp');fs.writeFileSync(tmp,token,{mode:0o600,flag:'wx'});fs.renameSync(tmp,file);
   generation++;db.saveFeed(data);db.addNew();return 200
  }finally{busy=false}
 }
 // One reading at a time, whoever asks for it.
 let reading;const refresh=()=>reading??=readNow().finally(()=>{reading=null});
 const recheck=async()=>{if(Date.now()-Date.parse(db.feed().checked||0)>1e4)await refresh();return 200};
 async function readNow(){
  clearTimeout(timer);
  try{
   const mine=generation,token=fs.existsSync(file)?fs.readFileSync(file,'utf8').trim():'';
   if(token&&!preview){const data=await fresh(token,db.feed());if(generation===mine){db.saveFeed(data);db.addNew()}
    console.log(data.checked,Object.entries(data.projects).map(([k,d])=>k+' '+(d.ok?Object.entries(d.problems).map(x=>x.join(':')).join(',')||'ok':d.problems.repo)).join(' | '))}
  }catch(e){console.error('Refresh failed, keeping the saved data:',e.message)}
  timer=setTimeout(refresh,EVERY);timer.unref();
  // Pictures and sounds can take minutes. The page doesn't wait for them.
  if(!preview&&fs.existsSync(file)){const feed=db.feed(),owner=shipped.owner||feed.owner||'';pushed.read(db.projects(),feed,fs.readFileSync(file,'utf8').trim(),p=>repoOf(p,owner)).catch(e=>console.error('Pictures and sounds will be tried again:',e.message))}
 }
 const files=library(dir),pushed=media(dir,files),sync=()=>files.sync(db.projects(),shipped.owner||db.feed().owner);
 if(!preview){sync();setInterval(sync,15000).unref()}
 const server=createServer({requestTimeout:60000,headersTimeout:10000},handler({db,owner:config.owner?.trim(),url:config.url,viewers:config.viewers,access:config.access,dir,preview,local,connect,recheck,notes,files,feed:pushed}));
 server.listen(PORT,'127.0.0.1',()=>{console.log('Savepoint is listening on loopback. Open '+config.url);refresh()});
 // Newer files in this folder: stop, and whoever started this starts the new one.
 if(process.env.SAVEPOINT_RESTART){let first='',was='';const look=()=>[...CODE,'snapshot.json'].map(x=>{try{return fs.statSync(path.join(root,x)).mtimeMs}catch{return 0}}).join();first=was=look();setInterval(()=>{const now=look();if(now!==first&&now===was){console.log('Newer files, starting again');db.close();process.exit(75)}was=now},6000).unref()}
}
