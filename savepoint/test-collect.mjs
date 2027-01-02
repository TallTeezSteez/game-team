// Exercise the collector with temporary folders, including an unavailable gallery.
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import {collector} from './collect.mjs';
import {MAX_FILE,saveFile,library,galleryItems} from './library.mjs';
import {modelKey,publicKey,previews} from './models.mjs';
import {DatabaseSync} from 'node:sqlite';
import {activeAgents,publishAgents} from './agents.mjs';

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
 await put('LocalEvidence/Tools/Lib/site-packages/extras/sample.png');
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
 assert.equal((await fs.readdir(folder)).length,before+1,'reconnect without duplication');
 // Pictures a game takes of itself, a model's own pictures, concept art beside the plan, and all of that in the work copies of other builders.
 {
  const main=path.join(home,'main'),copy=path.join(home,'Worktrees','water'),secret=path.join(home,'Worktrees','private-ending'),into=path.join(home,'more'),seen=[];
  const add=async(dir,name)=>{const file=path.join(dir,name);await fs.mkdir(path.dirname(file),{recursive:true});await fs.writeFile(file,png)};
  for(const x of ['docs/reference/concept/Crash','Saved/Runs/20270101-201500-look/River','Saved/Runs/20270101-201500-look-2/Ridge','ArtSource/Blender/plane/look/Cabin','ArtSource/Blender/plane/pictures/Wing'])await add(main,x+'.png');
  for(const x of ['Saved/Runs/20270101-201500-start/Boot','Saved/Other/No','ArtSource/Blender/plane/textures/Skin','docs/other/No','Saved/Runs/20270101-look/spoiler/End'])await add(main,x+'.png');
  for(const x of ['Saved/Runs/20270101-210000-look/Rain','docs/reference/concept/Crash copy','logo'])await add(copy,x+'.png');
  await add(secret,'Saved/Screenshots/End.png');
  for(const [name,dir] of [['water',copy],['private',secret],['gone',path.join(home,'Worktrees','gone')]]){const at=path.join(main,'.git','worktrees',name);await fs.mkdir(at,{recursive:true});await fs.writeFile(path.join(at,'gitdir'),path.join(dir,'.git')+'\n')}
  const look=collector(main,into,async(dir,name,data,kind)=>{seen.push(name+' '+kind);return true});
  assert.equal((await look()).failed,0);
  assert.deepEqual(seen.sort(),['Cabin.png screenshot','Crash.png reference','Rain.png screenshot','Ridge.png screenshot','River.png screenshot','Wing.png screenshot']);
  assert.equal((await look()).saved,0)
 }
 const key=await modelKey(path.join(home,'game.pem')),exports=path.join(home,'models'),rendered=[];
 const mesh=await put('LocalEvidence/SM_Wheel.fbx','v1');
 await put('SourceArt/spoiler/Plot.fbx');await put('LocalEvidence/private.fbx');await put('References/Old.fbx');
 let now=Date.now()+20000;
 const render=async f=>{rendered.push(path.basename(f));return Buffer.from([255,216,255,rendered.length,255,217])};
 const watch=()=>collector(root,exports,async()=>false,previews(render,key,()=>now)),tick=watch();
 assert.equal((await tick()).saved,1);
 await fs.writeFile(mesh,'new version');
 now+=299999;assert.equal((await tick()).saved,0);
 now++;assert.equal((await tick()).saved,1);
 assert.equal((await watch()()).saved,0,'restart skips unchanged models');
 assert.deepEqual(rendered,['SM_Wheel.fbx','SM_Wheel.fbx']);
 await fs.writeFile(mesh,'same visible model, exported again');
 const again=collector(root,exports,async()=>false,previews(async()=>Buffer.from('ffd8ff02ffd9','hex'),key,()=>now));
 assert.equal((await again()).saved,0,'identical renders do not count as new pictures');
 const files=library(home),repo='studio/game',projects=[{id:'game',repo:'game'}];
 const sync=async modelKey=>{
  await fs.writeFile(path.join(home,'library.json'),JSON.stringify({[repo]:{folder:exports,modelKey}}));
  await files.sync(projects,'Studio');
  return files.models('game',repo)
 };
 await saveFile(exports,'Model preview - Other.jpg',Buffer.from('ffd8ffabffd9','hex'),'screenshot');
 assert.equal(await sync(),undefined);
 assert.equal((await sync(publicKey(key))).size,2,'a matching name does not grant approval');
 assert.equal(files.list('game').size,3);
 const wheel='Model preview - Wheel',visible=()=>galleryItems(files.list('game'));
 assert.equal(visible().length,2,'one current preview per model, archive keeps both renders');
 assert.equal(visible().find(x=>x.name===wheel).time,now);
 await saveFile(exports,wheel+'.jpg',Buffer.from('ffd8ffbbffd9','hex'),'screenshot',now-400000);
 await sync(publicKey(key));
 assert.equal(visible().length,2,'an older preview without a source ID is folded in');
 const second=await put('SourceArt/cart/SM_Wheel.fbx','another wheel');
 await fs.writeFile(mesh,'latest version');
 await fs.utimes(second,new Date(now-30000),new Date(now-30000));
 await fs.utimes(mesh,new Date(now-20000),new Date(now-20000));
 now+=300000;
 const paths=[],rotate=collector(root,exports,async()=>false,previews(async f=>{paths.push(f);return render(f)},key,()=>now));
 await rotate();now+=300000;await rotate();
 // The collector resolves the game root, including macOS's /var → /private/var.
 assert.deepEqual(paths,[await fs.realpath(second),await fs.realpath(mesh)],'unseen models go before repeat exports');
 await sync(publicKey(key));
 assert.equal(visible().filter(x=>x.name===wheel).length,2,'different sources with the same label stay separate');
 const gate='Model preview - Gate',looks=['ffd8ffc1ffd9','ffd8ffc2ffd9','ffd8ffc1ffd9'];
 for(const [i,look] of looks.entries()){
  await saveFile(exports,gate+'.jpg',Buffer.from(look,'hex'),'screenshot',now+i,'a'.repeat(16));
  await sync(publicKey(key));
  const shown=visible().filter(x=>x.name===gate);
  assert.equal(shown.length,1);
  assert.equal((await fs.readFile(shown[0].file)).toString('hex'),look,'a model changed back shows its current look')
 }
 const file=path.join(home,'fixture.sqlite'),db=new DatabaseSync(file);
 db.exec(`CREATE TABLE projection_projects(project_id,workspace_root,deleted_at,archived_at);
 CREATE TABLE orchestration_v2_projection_threads(project_id,thread_id,deleted_at,archived_at);
 CREATE TABLE orchestration_v2_projection_subagents(thread_id,subagent_id,child_thread_id,status,completed_at);
 CREATE TABLE orchestration_v2_projection_metadata(projection_name,updated_at);
 INSERT INTO orchestration_v2_projection_threads VALUES(1,'lead',null,null),(1,'old',null,1),(2,'other',null,null);
 INSERT INTO orchestration_v2_projection_subagents VALUES('lead','repeat','worker1','running',null),
 ('lead','finished',null,'completed',1),('lead','queued',null,'starting',null),
 ('other','private',null,'running',null),('old','archived',null,'running',null)`);
 db.prepare('INSERT INTO projection_projects VALUES(1,?,null,null),(2,?,null,null)').run(root,home);
 db.prepare('INSERT INTO orchestration_v2_projection_metadata VALUES(?,?)').run('thread-projections',new Date().toISOString());
 const add=db.prepare("INSERT INTO orchestration_v2_projection_subagents VALUES('lead',?,?,'running',null)");
 for(let i=0;i<7;i++)add.run('agent'+i,i?'worker'+i:null);
 try{
  assert.equal(activeAgents(root,file),7);
  assert.equal(activeAgents(exports,file),undefined);
  db.exec("UPDATE orchestration_v2_projection_metadata SET updated_at='2001-01-01'");
  assert.equal(activeAgents(root,file),undefined);
  db.exec("UPDATE orchestration_v2_projection_subagents SET status='completed'");
  assert.equal(activeAgents(root,file),0)
 }finally{db.close()}
 const count=async()=>{await sync(publicKey(key));return files.agents('game',repo)};
 await publishAgents(exports,key,7);assert.equal(await count(),7);
 assert.equal(files.agents('game','studio/other'),undefined);
 await publishAgents(exports,key,0);assert.equal(await count(),0);
 await publishAgents(exports,key,7,Date.now()-60000);assert.equal(await count(),undefined);
 await publishAgents(exports,await modelKey(path.join(home,'other.pem')),5);assert.equal(await count(),undefined);
 await publishAgents(exports,key,7);
 assert.equal((await sync(publicKey(await modelKey(path.join(home,'other.pem'))))).size,0);
 assert.equal(files.agents('game',repo),undefined);
 assert.equal(files.models('game','studio/other'),undefined)
}finally{await fs.rm(home,{recursive:true,force:true})}
console.log('Passed: gallery collection, filtering, changed files and reconnection');
