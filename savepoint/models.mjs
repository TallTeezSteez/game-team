// Optional, only on the machine exporting models. No game or editor process is needed.
import fs from 'node:fs/promises';
import path from 'node:path';
import os from 'node:os';
import {execFile} from 'node:child_process';
import {createHash,generateKeyPairSync,createPrivateKey,createPublicKey,sign} from 'node:crypto';
import {promisify} from 'node:util';
import {fileURLToPath} from 'node:url';
import {saveFile,entries} from './library.mjs';

const script=fileURLToPath(new URL('./model-preview.py',import.meta.url));
export function blender(executable){
 return async source=>{
  const dir=await fs.mkdtemp(path.join(os.tmpdir(),'sp-model-')),target=path.join(dir,'preview.jpg');
  try{
   await promisify(execFile)(executable,['-b','-t','3','--factory-startup','--disable-autoexec','--python-exit-code','1','-P',script,'--',source,target],
    {windowsHide:true,timeout:90000});
   return await fs.readFile(target)
  }finally{await fs.rm(dir,{recursive:true,force:true})}
 }
}

// One key per game, outside the share. A filename alone never authorizes an upload.
export async function modelKey(file){
 if(!path.isAbsolute(file))throw Error('Use an absolute path for the private model key.');
 try{return createPrivateKey(await fs.readFile(file))}
 catch(e){if(e.code!=='ENOENT')throw e}
 const {privateKey}=generateKeyPairSync('ed25519');
 await fs.writeFile(file,privateKey.export({format:'pem',type:'pkcs8'}),{mode:0o600,flag:'wx'});
 return privateKey
}
export const publicKey=key=>createPublicKey(key).export({format:'der',type:'spki'}).toString('base64');
const minute=60000;
export function previews(render,key,now=Date.now){
 let next=0;
 const tried=new Map();
 return async (target,models)=>{
  const time=now();
  if(time<next)return;
  // Work through recent exports between batches. Give newer revisions priority.
  const present=new Map(models.map(m=>[m.file,m.stamp]));
  for(const [file,item] of tried)if(present.get(file)!==item.stamp)tried.delete(file);
  const candidates=models.filter(m=>time-m.time>=10000&&time-m.time<60*minute&&
   (tried.get(m.file)?.retry??0)<=time).sort((a,b)=>b.time-a.time);
  if(!candidates.length)return;
  await fs.mkdir(target,{recursive:true,mode:0o700});
  // JPEG encoders can add a new timestamp even when the source is unchanged.
  const files=await fs.readdir(target,{withFileTypes:true}),history=new Set(files.map(f=>f.name));
  // Give new models a turn before another edit of a recently shown one.
  const last=new Map();
  for(const x of entries(target,files).values()){
   if(x.category!=='screenshot'||!x.name.startsWith('Model preview - '))continue;
   const key=x.modelId||x.name.toLowerCase();
   last.set(key,Math.max(last.get(key)||0,x.time))
  }
  let model,marker,title,modelId,oldest=Infinity;
  for(const m of candidates){
   const done='.rendered-'+createHash('sha256').update(m.file+'\n'+m.stamp).digest('hex');
   if(history.has(done)){tried.set(m.file,{stamp:m.stamp,retry:Infinity});continue}
   const id=createHash('sha256').update(m.relative||m.file).digest('hex').slice(0,16);
   const name='Model preview - '+path.parse(m.file).name.replace(/^(?:SM|SK)_/i,'').replace(/_/g,' ').replace(/([a-z])([A-Z])/g,'$1 $2');
   const shown=last.get(id)??last.get(name.toLowerCase())??0;
   if(shown<oldest){model=m;marker=done;modelId=id;title=name;oldest=shown}
  }
  if(!model)return;
  const {file,stamp,current}=model;
  tried.set(file,{stamp,retry:time+10*minute});
  next=time+minute;
  if(!await current())return;
  const image=await render(file);
  if(!await current())return;
  const id=createHash('sha256').update(image).digest('hex');
  const duplicate=[...history].some(name=>name.startsWith(id+'-'));
  if(!await saveFile(target,title+'.jpg',image,'screenshot',time,modelId))throw Error('Invalid model preview');
  if(key){
   const proof=sign(null,Buffer.from(id),key).toString('base64url');
   await fs.writeFile(path.join(target,'.model-'+id+'-'+proof),'',{flag:'wx'}).catch(e=>{if(e.code!=='EEXIST')throw e})
  }
  await fs.writeFile(path.join(target,marker),'',{flag:'wx'}).catch(e=>{if(e.code!=='EEXIST')throw e});
  tried.set(file,{stamp,retry:Infinity});
  if(duplicate)return;
  next=time+5*minute;
  return true
 }
}
