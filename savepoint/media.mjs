// Pictures and sounds the team pushed to GitHub, from every computer that builds. Each file comes down once and stays in the private library.
// What lies only on a build PC still needs collect.mjs there.
import fs from 'node:fs';
import path from 'node:path';
import {randomUUID} from 'node:crypto';
import {reader} from './boards.mjs';
import {placeOf} from './collect.mjs';

const MB=1024*1024,SOUND=/\.(?:mp3|wav|ogg|m4a|flac)$/i,IN=/(?:^|\/)(?:sounds?|audio|music|voices?|sfx)(?:\/|$)/i;
// Big files count against GitHub's free allowance, which the game's own PCs need too. So a day and a month have an end.
export const LIMITS={branches:30,files:200,day:300*MB,month:2048*MB,picture:8*MB,sound:12*MB};
export function kindOfFile(file){
 if(SOUND.test(file))return IN.test(path.posix.dirname(file))&&!/^content\//i.test(file)&&placeOf(file,true)?'sound':undefined;
 // The page shows docs/showcase already.
 const kind=/^docs\/showcase\//i.test(file)?undefined:placeOf(file);return kind==='document'?undefined:kind
}
// "takes/step_gravel_b.mp3" is another take of "step_gravel".
export function soundOf(file){
 const stem=path.posix.basename(file).replace(/\.[^.]+$/,''),base=stem.replace(/^SW_(?:[A-Z]{2}_)?/,''),m=/^(.+)_([b-z]|\d{1,2})$/.exec(base);
 return {name:(m?m[1]:base).toLowerCase(),take:m?m[2].toUpperCase():'A',voice:/(?:^|\/)voices?\//i.test(file)||/^say_/i.test(base)}
}
// The list with what was asked for: [{"name":"river","says":"...","loop":true}].
export function asked(text){
 try{
  const list=JSON.parse(text),out={};
  for(const x of Array.isArray(list)?list:[])if(typeof x?.name==='string'&&x.name.length<80)out[x.name.toLowerCase()]={says:typeof x.says==='string'?x.says.slice(0,400):'',...(x.loop===true&&{loop:true})};
  return out
 }catch{return {}}
}
// "weapons/look/01-rifle.jpg" is called "Weapons 01 rifle", "animals/look/wolf/trot.jpg" is "Animals wolf trot".
const title=file=>{
 const parts=file.replace(/\.[^./]+$/,'').split('/'),at=parts.findLastIndex((x,i)=>i&&i<parts.length-1&&/^(?:look|pictures|screenshots)$/i.test(x)),t=(at<0?[parts.at(-1)]:[...(/^screenshots$/i.test(parts[at])?[]:[parts[at-1]]),...parts.slice(at+1)]).join(' ').replace(/[-_\s]+/g,' ').trim();
 return t[0]?.toUpperCase()+t.slice(1)
};
async function readOne(p,repo,was,{get,files,request,budget,limits}){
 const now={...was,heads:{...was.heads},blobs:{...was.blobs},sounds:{...was.sounds},asked:{...was.asked},tries:{...was.tries}},base='/repos/'+repo;
 const all=new Map();
 for(let page=1;page<=5;page++){const l=await get(`${base}/branches?per_page=100&page=${page}`);for(const b of l)all.set(b.name,b.commit.sha);if(l.length<100)break}
 // The newest work first. Without that list the main branches still come.
 const pushed=await get(`${base}/activity?per_page=100`).then(l=>l.map(x=>String(x.ref||'').replace(/^refs\/heads\//,'')),()=>[...all.keys()].filter(x=>/^job\//.test(x)));
 const order=[...new Set([...pushed,'play','main','master'])].filter(x=>all.has(x)).slice(0,limits.branches);
 for(const name of Object.keys(now.heads))if(!all.has(name))delete now.heads[name];
 let whole=true;
 for(const name of order){
  const sha=all.get(name);if(now.heads[name]===sha)continue;
  const tree=(await get(`${base}/git/trees/${sha}?recursive=1`)).tree||[],dates=new Map();
  for(const f of tree)if(f.type==='blob'&&/(?:^|\/)sounds\.json$/i.test(f.path)&&IN.test(path.posix.dirname(f.path))&&f.size<MB&&!now.blobs[f.sha]){
   Object.assign(now.asked,asked(await get(`${base}/git/blobs/${f.sha}`,'text')));now.blobs[f.sha]=1
  }
  // What Git LFS keeps elsewhere leaves a note here with the file's own mark. One that is in the library already, from a collector, needn't come again.
  const have=files.list(p.id),noted=async f=>f.size<300?/oid sha256:([a-f0-9]{64})/.exec(await get(`${base}/git/blobs/${f.sha}`,'text').catch(()=>''))?.[1]:'';
  const wanted=tree.filter(f=>f.type==='blob'&&!now.blobs[f.sha]).map(f=>({...f,kind:kindOfFile(f.path)})).filter(f=>f.kind);
  let left=true;
  const when=async dir=>{
   if(!dates.has(dir))dates.set(dir,get(`${base}/commits?sha=${sha}&path=${encodeURIComponent(dir)}&per_page=1`).then(l=>Date.parse(l[0]?.commit?.committer?.date)||Date.now(),()=>Date.now()));
   return dates.get(dir)
  };
  const one=async f=>{
   if(now.blobs[f.sha])return;
   const mark=await noted(f);
   if(mark&&have.has(mark)){now.blobs[f.sha]=1;if(f.kind==='sound')now.sounds[mark]={path:f.path,...soundOf(f.path),time:have.get(mark).time};return}
   if(budget.files<=0||budget.bytes<=0){left=false;return}
   budget.files--;
   const at=await get(`${base}/contents/${f.path.split('/').map(encodeURIComponent).join('/')}?ref=${sha}`),most=f.kind==='sound'?limits.sound:limits.picture;
   const from=new URL(at.download_url);
   // The link has its own short pass in it. The owner's key never goes along, and only to where GitHub keeps files.
   if(from.protocol!=='https:'||!['raw.githubusercontent.com','media.githubusercontent.com'].includes(from.hostname))throw Error('address');
   const r=await request(from.href,{redirect:'error',signal:AbortSignal.timeout(60000)});
   if(!r.ok)throw Error('network');
   if(+r.headers.get('content-length')>most){now.blobs[f.sha]=1;await r.body?.cancel?.();return}
   const data=Buffer.from(await r.arrayBuffer());budget.bytes-=data.length;
   if(data.length>most){now.blobs[f.sha]=1;return}
   const time=await when(path.posix.dirname(f.path)),id=await files.keep(p.id,title(f.path)+path.extname(f.path),data,f.kind,time);
   now.blobs[f.sha]=1;
   if(id&&f.kind==='sound')now.sounds[id]={path:f.path,...soundOf(f.path),time}
  };
  // A few at a time. One that fails is tried again at the next turn.
  const queue=[...wanted],hands=Array.from({length:4},async()=>{for(let f;(f=queue.shift());)try{await one(f);delete now.tries[f.sha]}catch(e){
   if(['busy','access'].includes(e.message))throw e;
   // One that never comes must not hold up the rest for good.
   if((now.tries[f.sha]=(now.tries[f.sha]||0)+1)<5)left=false;else now.blobs[f.sha]=1
  }});
  await Promise.all(hands);
  // Which files are the newest version: what this branch has now, unless a newer branch said so before.
  if(left)now.heads[name]=sha;else whole=false;
  if(budget.files<=0||budget.bytes<=0){whole=false;break}
 }
 return {now,whole}
}
export function media(dir,files,{request=fetch,limits=LIMITS,today=()=>new Date().toISOString().slice(0,10)}={}){
 const file=path.join(dir,'media.json');let state={projects:{}},running=false;
 try{const x=JSON.parse(fs.readFileSync(file,'utf8'));if(x?.projects)state=x}catch{}
 const save=()=>{const tmp=path.join(dir,randomUUID()+'.part');fs.writeFileSync(tmp,JSON.stringify(state),{mode:0o600});fs.renameSync(tmp,file)};
 return {
  async read(projects,feed,token,nameOf){
   if(running||!token)return;
   running=true;
   try{
    const day=today(),used=state.used||={};for(const k of Object.keys(used))if(k!==day&&k!==day.slice(0,7))delete used[k];
    const get=reader(token,request,new Map()),budget={files:limits.files,bytes:Math.min(limits.day-(used[day]||0),(limits.month||Infinity)-(used[day.slice(0,7)]||0))};
    // What was worked on last comes first.
    const order=[...projects].sort((a,b)=>String(feed.projects?.[b.id]?.saved||'').localeCompare(String(feed.projects?.[a.id]?.saved||'')));
    for(const p of order){
     const d=feed.projects?.[p.id];if(p.kind!=='Games'||!p.repo||!d?.ok)continue;
     const repo=nameOf(p),was=state.projects[p.id]?.repo===repo?state.projects[p.id]:{repo};
     if(was.saved===d.saved||budget.files<=0||budget.bytes<=0)continue;
     const before=budget.bytes;
     try{const {now,whole}=await readOne(p,repo,was,{get,files,request,budget,limits});state.projects[p.id]={...now,...(whole&&{saved:d.saved})}}
     catch(e){console.warn('Pictures and sounds from GitHub will be tried again:',p.id,e.message);if(e.message==='busy')break}
     finally{for(const k of [day,day.slice(0,7)])used[k]=(used[k]||0)+before-budget.bytes;state.full=budget.bytes<=0;save()}
    }
   }finally{running=false}
  },
  // True: this one has more on GitHub, and it waits for the next day or month.
  waits:(id,saved)=>!!state.full&&!!state.projects[id]&&state.projects[id].saved!==saved,
  // Each sound once, with its takes. A take that was replaced stays, as an older one.
  sounds(id){
   const s=state.projects[id];if(!s?.sounds)return [];
   const have=files.list(id),out=new Map(),newest=new Map();
   const all=Object.entries(s.sounds).filter(([hash])=>have.has(hash)).sort((a,b)=>b[1].time-a[1].time);
   for(const [hash,x] of all){
    const key=path.posix.dirname(x.path).toLowerCase()+'/'+x.name,old=newest.has(x.path);newest.set(x.path,1);
    if(!out.has(key))out.set(key,{key,name:x.name,voice:x.voice,time:x.time,path:x.path,...s.asked?.[x.name],takes:[]});
    out.get(key).takes.push({src:'/library/'+id+'/'+hash,take:x.take,path:x.path,time:x.time,...(old&&{old:true})})
   }
   for(const x of out.values())x.takes.sort((a,b)=>!!a.old-!!b.old||a.take.localeCompare(b.take,'en',{numeric:true}));
   return [...out.values()].sort((a,b)=>a.name.localeCompare(b.name))
  }
 }
}
