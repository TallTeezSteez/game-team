// Private gallery. The full path stays here. An approval follows the bytes, never the file name.
import fs from 'node:fs';
import path from 'node:path';
import {createHash,randomUUID,createPublicKey,verify} from 'node:crypto';
const io=fs.promises;
export const MAX_FILE=32*1024*1024;
const types={jpg:'image/jpeg',jpeg:'image/jpeg',png:'image/png',webp:'image/webp',pdf:'application/pdf',mp3:'audio/mpeg',wav:'audio/wav',ogg:'audio/ogg',m4a:'audio/mp4',flac:'audio/flac'};
export const SOUNDS=['mp3','wav','ogg','m4a','flac'];
const digest=b=>createHash('sha256').update(b).digest('hex');
function valid(b,ext){
 if(!b?.length||b.length>MAX_FILE)return false;
 const head=b.subarray(0,12);
 if(ext==='pdf')return head.toString().startsWith('%PDF-');
 if(ext==='png')return head.toString('hex').startsWith('89504e470d0a1a0a');
 if(ext==='webp')return head.toString().startsWith('RIFF')&&head.toString('ascii',8)==='WEBP';
 if(ext==='mp3')return head.toString().startsWith('ID3')||head[0]===0xff&&(head[1]&0xe0)===0xe0;
 if(ext==='wav')return head.toString().startsWith('RIFF')&&head.toString('ascii',8)==='WAVE';
 if(ext==='ogg')return head.toString().startsWith('OggS');
 if(ext==='flac')return head.toString().startsWith('fLaC');
 if(ext==='m4a')return head.toString('ascii',4,8)==='ftyp';
 return (ext==='jpg'||ext==='jpeg')&&head.toString('hex').startsWith('ffd8ff')
}
const pattern=/^([a-f0-9]{64})-(reference|screenshot|document|title|sound)-(\d{1,15})-(?:([a-f0-9]{16})~(?=Model preview - ))?(.{1,80})\.(png|jpe?g|webp|pdf|mp3|wav|ogg|m4a|flac)$/;
export function entries(dir,files){
 const items=new Map();
 for(const f of files){
  const match=f.isFile()&&pattern.exec(f.name);if(!match)continue;
  const [,id,category,time,modelId,name,ext]=match;if((category==='document')!==(ext==='pdf')||(category==='sound')!==SOUNDS.includes(ext))continue;
  items.set(id,{id,category,time:+time,modelId,name,ext,file:path.join(dir,f.name)})
 }
 return items
}
// Keep the archive intact. Older collectors only recorded a display name, so
// retire their previews as soon as a newer render for that name is available.
export function galleryItems(files){
 const seen=new Set(),names=new Set();
 return [...files.values()].sort((a,b)=>b.time-a.time||a.name.localeCompare(b.name)||a.id.localeCompare(b.id)).filter(x=>{
  if(x.category!=='screenshot'||x.ext!=='jpg'||!x.name.startsWith('Model preview - '))return true;
  const name=x.name.toLowerCase();
  if(x.modelId?seen.has(x.modelId):names.has(name))return false;
  names.add(name);
  if(x.modelId)seen.add(x.modelId);
  return true
 })
}
// A model changed back to an earlier look is current again, so its render takes the new time.
const returned=(old,x)=>!!x.modelId&&old.modelId===x.modelId&&Math.floor(x.time)>old.time;
export async function saveFile(dir,name,bytes,category,time=Date.now(),modelId){
 const ext=path.extname(name).slice(1).toLowerCase();
 if(!valid(bytes,ext)||!['reference','screenshot','title','document','sound'].includes(category)||(category==='sound')!==SOUNDS.includes(ext)||!Number.isFinite(time))return false;
 if(ext==='pdf')category='document';else if(category==='document')return false;
 const title=path.parse(name).name.replace(/[\x00-\x1f<>:"/\\|?*]/g,' ').trim().slice(0,80)||'Untitled';
 const id=digest(bytes);
 await io.mkdir(dir,{recursive:true,mode:0o700});
 const old=entries(dir,await io.readdir(dir,{withFileTypes:true})).get(id);
 if(old&&!returned(old,{modelId,time}))return true;
 const tag=modelId&&/^[a-f0-9]{16}$/.test(modelId)?modelId+'~':'';
 const file=path.join(dir,[id,category,Math.max(0,Math.floor(time)),tag+title].join('-')+'.'+ext);
 if(old){await io.rename(old.file,file);return true}
 const tmp=path.join(dir,randomUUID()+'.part');
 await io.writeFile(tmp,bytes,{flag:'wx',mode:0o600});
 try{await io.rename(tmp,file)}finally{await io.unlink(tmp).catch(()=>{})}
 return true
}
async function read(x){
 const stat=await io.lstat(x.file);
 if(!stat.isFile()||stat.size>MAX_FILE)return;
 const data=await io.readFile(x.file);
 if(valid(data,x.ext)&&digest(data)===x.id)return {data,type:types[x.ext]}
}
async function readAgents(source,key){
 const file=path.join(source,'.agents'),stat=await io.lstat(file);
 if(!stat.isFile()||stat.size>128)return;
 const match=/^(agents:(\d{13}):(\d{1,6})):([\w-]{86})$/.exec(await io.readFile(file,'utf8'));
 if(match&&verify(null,Buffer.from(match[1]),key,Buffer.from(match[4],'base64url')))
  return {time:+match[2],count:+match[3]}
}
export function library(dir){
 const folder=id=>path.join(dir,'library',id);
 const models=new Map();
 function list(id){
  try{return entries(folder(id),fs.readdirSync(folder(id),{withFileTypes:true}))}
  catch{return new Map()}
 }
 // Reading a slow or disconnected shared drive must never hold up the page.
 let running=false;
 async function sync(projects,owner){
  if(running)return;
  running=true;
  try{
   const config=JSON.parse((await io.readFile(path.join(dir,'library.json'),'utf8')).replace(/^\uFEFF/,''));
   for(const p of projects){
    if(!p.repo)continue;
    const repo=(p.repo.includes('/')?p.repo:owner+'/'+p.repo).toLowerCase(),setting=config[repo];
    const source=typeof setting==='string'?setting:setting?.folder;
    if(models.get(p.id)?.key!==setting?.modelKey||models.get(p.id)?.repo!==repo)models.delete(p.id);
    if(typeof source!=='string'||!path.isAbsolute(source))continue;
    try{
     const local=list(p.id),names=await io.readdir(source,{withFileTypes:true}),files=entries(source,names);
     for(const x of files.values())if(!local.has(x.id)||returned(local.get(x.id),x)){
      const got=await read(x);if(got)await saveFile(folder(p.id),x.name+'.'+x.ext,got.data,x.category,x.time,x.modelId)
     }
     if(setting.modelKey){
      const key=createPublicKey({key:Buffer.from(setting.modelKey,'base64'),type:'spki',format:'der'});
      if(key.asymmetricKeyType!=='ed25519')continue;
      const verified=new Map(),prior=models.get(p.id)?.verified;
      for(const f of names){
       const m=f.isFile()&&/^\.model-([a-f0-9]{64})-([\w-]{86})$/.exec(f.name);
       if(!m||files.get(m[1])?.category!=='screenshot')continue;
       const [,id,proof]=m;
       if(prior?.get(id)===proof||verify(null,Buffer.from(id),key,Buffer.from(proof,'base64url')))verified.set(id,proof)
      }
      const agents=names.some(f=>f.name==='.agents')?await readAgents(source,key).catch(()=>undefined):undefined;
      models.set(p.id,{key:setting.modelKey,repo,verified,agents})
     }
    }catch(e){console.warn('Gallery will retry a shared folder:',e.code)}
   }
  }catch(e){models.clear();if(e.code!=='ENOENT')console.warn('Check the gallery folder settings:',e.code)}
  finally{running=false}
 }
 return {sync,list,models:(id,repo)=>models.get(id)?.repo===repo?models.get(id)?.verified:undefined,
  agents(id,repo){
   const reading=models.get(id),a=reading?.agents;
   if(a&&reading.repo===repo&&Math.abs(Date.now()-a.time)<45000)return a.count
  },
  save:(id,...args)=>saveFile(folder(id),...args),
  // The same, and tells which file it became.
  keep:async(id,name,data,...args)=>await saveFile(folder(id),name,data,...args)?digest(data):undefined,
  async get(id,hash){const item=list(id).get(hash);if(item)try{return await read(item)}catch{return}}
 }
}
