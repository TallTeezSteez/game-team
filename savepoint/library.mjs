// Private gallery. The full path stays here. An approval follows the bytes, never the file name.
import fs from 'node:fs';
import path from 'node:path';
import {createHash,randomUUID} from 'node:crypto';
const io=fs.promises;
export const MAX_FILE=32*1024*1024;
const types={jpg:'image/jpeg',jpeg:'image/jpeg',png:'image/png',webp:'image/webp',pdf:'application/pdf'};
const digest=b=>createHash('sha256').update(b).digest('hex');
function valid(b,ext){
 if(!b?.length||b.length>MAX_FILE)return false;
 const head=b.subarray(0,12);
 if(ext==='pdf')return head.toString().startsWith('%PDF-');
 if(ext==='png')return head.toString('hex').startsWith('89504e470d0a1a0a');
 if(ext==='webp')return head.toString().startsWith('RIFF')&&head.toString('ascii',8)==='WEBP';
 return (ext==='jpg'||ext==='jpeg')&&head.toString('hex').startsWith('ffd8ff')
}
const pattern=/^([a-f0-9]{64})-(reference|screenshot|document|title)-(\d{1,15})-(.{1,80})\.(png|jpe?g|webp|pdf)$/;
function entries(dir,files){
 const items=new Map();
 for(const f of files){
  const match=f.isFile()&&pattern.exec(f.name);if(!match)continue;
  const [,id,category,time,name,ext]=match;if((category==='document')!==(ext==='pdf'))continue;
  items.set(id,{id,category,time:+time,name,ext,file:path.join(dir,f.name)})
 }
 return items
}
export async function saveFile(dir,name,bytes,category,time=Date.now()){
 const ext=path.extname(name).slice(1).toLowerCase();
 if(!valid(bytes,ext)||!['reference','screenshot','title','document'].includes(category)||!Number.isFinite(time))return false;
 if(ext==='pdf')category='document';else if(category==='document')return false;
 const title=path.parse(name).name.replace(/[\x00-\x1f<>:"/\\|?*]/g,' ').trim().slice(0,80)||'Untitled';
 const id=digest(bytes);
 await io.mkdir(dir,{recursive:true,mode:0o700});
 if(entries(dir,await io.readdir(dir,{withFileTypes:true})).has(id))return true;
 const file=path.join(dir,[id,category,Math.max(0,Math.floor(time)),title].join('-')+'.'+ext);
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
export function library(dir){
 const folder=id=>path.join(dir,'library',id);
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
    const source=config[(p.repo.includes('/')?p.repo:owner+'/'+p.repo).toLowerCase()];
    if(typeof source!=='string'||!path.isAbsolute(source))continue;
    try{
     const local=list(p.id),files=entries(source,await io.readdir(source,{withFileTypes:true}));
     for(const x of files.values())if(!local.has(x.id)){
      const got=await read(x);if(got)await saveFile(folder(p.id),x.name+'.'+x.ext,got.data,x.category,x.time)
     }
    }catch(e){console.warn('Gallery will retry a shared folder:',e.code)}
   }
  }catch(e){if(e.code!=='ENOENT')console.warn('Check the gallery folder settings:',e.code)}
  finally{running=false}
 }
 return {sync,list,
  save:(id,...args)=>saveFile(folder(id),...args),
  async get(id,hash){const item=list(id).get(hash);if(item)try{return await read(item)}catch{return}}
 }
}
