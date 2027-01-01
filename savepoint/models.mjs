// Optional, only on the machine exporting models. No game or editor process is needed.
import fs from 'node:fs/promises';
import path from 'node:path';
import os from 'node:os';
import {execFile} from 'node:child_process';
import {createHash,generateKeyPairSync,createPrivateKey,createPublicKey,sign} from 'node:crypto';
import {promisify} from 'node:util';
import {fileURLToPath} from 'node:url';
import {saveFile} from './library.mjs';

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
  const history=new Set(await fs.readdir(target));
  let model,marker;
  for(const m of candidates){
   marker='.rendered-'+createHash('sha256').update(m.file+'\n'+m.stamp).digest('hex');
   if(!history.has(marker)){model=m;break}
   tried.set(m.file,{stamp:m.stamp,retry:Infinity})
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
  const title=path.parse(file).name.replace(/^(?:SM|SK)_/i,'').replace(/_/g,' ').replace(/([a-z])([A-Z])/g,'$1 $2');
  if(!await saveFile(target,'Model preview - '+title+'.jpg',image,'screenshot',time))throw Error('Invalid model preview');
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
