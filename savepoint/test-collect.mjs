// Exercise the collector with temporary folders, including an unavailable gallery.
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import {collector} from './collect.mjs';
import {MAX_FILE,saveFile} from './library.mjs';

const home=await fs.mkdtemp(path.join(os.tmpdir(),'sp-collect-')),root=path.join(home,'game'),folder=path.join(home,'gallery');
const png=await fs.readFile(new URL('./icon-192.png',import.meta.url)),larger=await fs.readFile(new URL('./icon-512.png',import.meta.url));
async function put(name,data=png){
 const file=path.join(root,name);
 await fs.mkdir(path.dirname(file),{recursive:true});await fs.writeFile(file,data);return file
}
try{
 const pending=png.subarray(0,-8);
 await put('Overview.pdf','%PDF-1.4\n%%EOF\n');
 await put('References/people/Pose.PNG');await put('SourceArt/Character.jpg',Buffer.from('ffd8ff01ffd9','hex'));
 await put('logo.png');await put('Screenshots/Loading.png',pending);
 for(const name of ['Game/Saved/Screenshots/Windows/Walk','Saved/Screenshots/Run','LocalEvidence/Jump','Production/Evidence/Climb','docs/showcase/Look'])await put(name+'.png');
 for(const name of ['unknown','Archive/Old','docs/Notes','References/.draft','SourceArt/cache/Old','References/(private)/Ending','Screenshots/Ending (spoiler)','LocalEvidence/Private/Map'])await put(name+'.png');
 await put('References/fake.png',Buffer.from('0000000049454e4400000000','hex'));
 await fs.truncate(await put('Screenshots/large.png'),MAX_FILE+1);
 await fs.symlink(path.join(root,'Archive'),path.join(root,'References','redirect'),'junction');
 const output=[],store=async(dir,name,data,kind,time)=>{
  if(!await saveFile(dir,name,data,kind,time))return false;
  output.push([name,kind]);return true
 };
 assert.throws(()=>collector(root,path.join(root,'References')));
 const scan=collector(root,folder,store);
 assert.deepEqual(await scan(),{saved:9,failed:0});
 assert.deepEqual(output.sort(),[
  ['Overview.pdf','document'],['Pose.PNG','reference'],['Character.jpg','reference'],['logo.png','title'],
  ...['Walk','Run','Jump','Climb','Look'].map(name=>[name+'.png','screenshot'])
 ].sort());
 assert.deepEqual(await scan(),{saved:0,failed:0});
 const before=(await fs.readdir(folder)).length;
 await put('References/people/Pose.PNG',larger);await put('Screenshots/Loading.png',png);
 assert.deepEqual(await scan(),{saved:2,failed:0});
 assert.equal((await fs.readdir(folder)).length,before+1,'keep both versions, once each');
 let online=false;
 const retry=collector(root,folder,(...args)=>{if(!online)throw Error('Offline');return store(...args)});
 assert((await retry()).failed>0);online=true;assert.deepEqual(await retry(),{saved:10,failed:0});
 assert.equal((await fs.readdir(folder)).length,before+1,'reconnect without duplication')
}finally{await fs.rm(home,{recursive:true,force:true})}
console.log('Passed: gallery collection, filtering, changed files and reconnection');
