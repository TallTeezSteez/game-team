// Run on the PC that makes the art. The destination is a private folder Save Point can read.
import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {setTimeout as wait} from 'node:timers/promises';
import {saveFile,MAX_FILE} from './library.mjs';

const folders=new Map([
 ['reference','reference'],['references','reference'],['sourceart','reference'],['artsource/conceptart','reference'],
 ['docs/showcase','screenshot'],['screenshots','screenshot'],['game/saved/screenshots','screenshot'],
 ['saved/screenshots','screenshot'],['localevidence','screenshot'],['production/evidence','screenshot']
]);
const skip=/^\.|(?:^|[^a-z0-9])(?:private|spoilers?)(?:$|[^a-z0-9])|^(?:caches?|__pycache__|node_modules|site-packages|intermediate|deriveddatacache|binaries|temp|tmp|thumbnails)$/i;
function category(name,folder){
 if(/\.pdf$/i.test(name))return 'document';
 if(!/\.(?:png|webp|jpe?g)$/i.test(name))return;
 if(/^(?:game[-_ ]?)?(?:logo|title(?:[-_ ]?screen)?)$/i.test(path.parse(name).name))return 'title';
 return folder
}

// Never index a half-written capture. saveFile checks the header, size and extension too.
function finished(data,name){
 if(/\.png$/i.test(name))return data.subarray(-8,-4).toString()==='IEND';
 if(/\.webp$/i.test(name))return data.length>=12&&data.readUInt32LE(4)+8===data.length;
 if(/\.pdf$/i.test(name))return data.subarray(-1024).includes('%%EOF');
 return data.subarray(-2).toString('hex')==='ffd9'
}
const stamp=s=>[s.ino,s.size,s.mtimeMs,s.ctimeMs].join(':');
export function collector(source,destination,save=saveFile,preview){
 const root=path.resolve(source),target=path.resolve(destination),known=new Map();
 const inside=path.relative(root,target);
 if(!path.isAbsolute(inside)&&!/^\.\.([\\/]|$)/.test(inside))throw Error('Choose a gallery folder outside the game.');
 return async function scan(){
  const base=await fs.realpath(root),seen=new Set(),models=[],result={saved:0,failed:0};
  if((await fs.lstat(root)).isSymbolicLink())throw Error('Choose the game folder itself.');
  async function visit(dir,prefix='',folder){
   for(const entry of await fs.readdir(dir,{withFileTypes:true})){
    const name=entry.name,file=path.join(dir,name);
    if(skip.test(name)||entry.isSymbolicLink())continue;
    try{
     if(entry.isDirectory()){
      const key=prefix+name.toLowerCase(),kind=folder||folders.get(key);
      if(!kind&&![...folders.keys()].some(k=>k.startsWith(key+'/')))continue;
      if(!path.relative(file,await fs.realpath(file)))await visit(file,key+'/',kind);
      continue
     }
     if(!entry.isFile()||prefix&&!folder)continue;
     if(preview&&/^(localevidence|sourceart)\//.test(prefix)&&/\.fbx$/i.test(name)){
      const stat=await fs.lstat(file);
      if(stat.isFile()&&stat.size&&stat.size<=160*1024*1024)models.push({file,relative:path.relative(base,file).split(path.sep).join('/'),time:stat.mtimeMs,stamp:stamp(stat),
       current:async()=>!path.relative(file,await fs.realpath(file))&&stamp(await fs.lstat(file))===stamp(stat)});
      continue
     }
     const kind=category(name,folder);if(!kind)continue;
     const stat=await fs.lstat(file);
     if(!stat.isFile()||!stat.size||stat.size>MAX_FILE)continue;
     seen.add(file);
     if(known.get(file)===stamp(stat)||path.relative(file,await fs.realpath(file)))continue;
     const data=await fs.readFile(file);
     if(stat.size!==data.length||stamp(await fs.lstat(file))!==stamp(stat))continue;
     if(finished(data,name)&&await save(target,name,data,kind,stat.mtimeMs))result.saved++;
     // Incomplete and invalid files need another look only when their bytes change.
     known.set(file,stamp(stat))
    }catch{result.failed++} // Keep the other folders going. Retry this one next time.
   }
  }
  await visit(base);
  for(const file of known.keys())if(!seen.has(file))known.delete(file);
  try{if(await preview?.(target,models))result.saved++}catch{result.failed++}
  return result
 }
}
if(process.argv[1]&&path.resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 const [source,destination,flag,...extra]=process.argv.slice(2);
 if(!source||!destination||flag&&flag!=='--watch'||extra.length&&(![2,3].includes(extra.length)||extra[0]!=='--blender'||!path.isAbsolute(extra[1])))
  throw Error('Use node collect.mjs <game folder> <gallery folder> [--watch [--blender <absolute Blender path> [private key path]]]');
 const {previews,blender,modelKey,publicKey}=extra.length?await import('./models.mjs'):{};
 const key=extra[2]?await modelKey(extra[2]):null;
 if(key)console.log('Public model key for Save Point:',publicKey(key));
 const scan=collector(source,destination,saveFile,extra.length?previews(blender(extra[1]),key):null);
 do{
  try{
   const {saved,failed}=await scan();
   if(saved||!flag)console.log('Gallery files saved or already there:',saved);
   if(failed)throw Error('Could not read or save '+failed+' items.')
  }catch(e){if(!flag)throw e;console.error('Gallery unavailable. Trying again in 12 seconds.')}
  if(flag)await wait(12000)
 }while(flag)
}
