// Pictures and sounds from a made-up GitHub: what comes in, what never does, and that the owner's requests stay with the owner.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import vm from 'node:vm';
import {createServer} from 'node:http';
import {createHash} from 'node:crypto';
import {media,kindOfFile,soundOf,asked} from './media.mjs';
import {library,galleryItems} from './library.mjs';
import {openStore,handler} from './server.mjs';

for(const [file,kind] of [['ArtSource/Sound/takes/bell.mp3','sound'],['audio/music/theme.ogg','sound'],['ArtSource/Blender/boat/look/01-side.jpg','screenshot'],['docs/reference/concept/a.png','reference'],
 ['Content/Sound/bell.wav'],['ArtSource/Sound/private/bell.mp3'],['ArtSource/Sound/spoiler_end.mp3'],['bell.mp3'],['ArtSource/Blender/boat/textures/wood.jpg'],['docs/showcase/1.jpg'],['docs/reference/plan.pdf'],['src/icon.png']])assert.equal(kindOfFile(file),kind,file);
assert.deepEqual([soundOf('a/step_sand.mp3'),soundOf('a/step_sand_b.mp3'),soundOf('a/SW_Hit_Wood_02.wav')].map(x=>x.name+' '+x.take),['step_sand A','step_sand B','hit_wood 02']);
assert.equal(soundOf('Sound/Voices/SW_Say_Hello.wav').voice,true);
assert.deepEqual(asked('[{"name":"Bell","says":"A bell","loop":true},{"name":5}]'),{bell:{says:'A bell',loop:true}});assert.deepEqual(asked('no'),{});

const dir=fs.mkdtempSync(path.join(os.tmpdir(),'sp-media-'));fs.mkdirSync(path.join(dir,'pictures'));
const mp3=x=>Buffer.from('ID3'+x),jpg=x=>Buffer.concat([Buffer.from([0xff,0xd8,0xff]),Buffer.from(x)]),sha=b=>createHash('sha1').update(b).digest('hex'),seen=[];
const git={play:{'ArtSource/Sound/takes/bell.mp3':mp3('one'),'ArtSource/Sound/takes/bell_b.mp3':mp3('two'),'ArtSource/Sound/sounds.json':Buffer.from('[{"name":"bell","says":"A small bell"}]'),'ArtSource/Blender/boat/look/01-side.jpg':jpg('boat'),'ArtSource/Sound/takes/fake.mp3':Buffer.from('<html>'),'ArtSource/Sound/takes/huge.mp3':mp3('x'.repeat(5000))}};
let elsewhere=false,broken='';const notes=new Map();
const request=async(url,o={})=>{
 const u=new URL(url);seen.push([url,o.headers?.Authorization]);const ok=x=>new Response(typeof x==='string'||Buffer.isBuffer(x)?x:JSON.stringify(x),{status:200});
 if(u.hostname==='media.githubusercontent.com'){const [,branch,...f]=u.pathname.split('/');const file=decodeURIComponent(f.join("/"));return file===broken?new Response("",{status:404}):ok(git[decodeURIComponent(branch)][file])}
 if(u.hostname!=='api.github.com')throw Error('went to '+u.hostname);
 const p=decodeURIComponent(u.pathname.replace('/repos/studio/game',''));
 const head=b=>sha(Buffer.from(Object.entries(git[b]).map(([k,v])=>k+sha(v)).join())),named=h=>Object.keys(git).find(b=>head(b)===h);
 if(p==='/branches')return ok(Object.keys(git).map(name=>({name,commit:{sha:head(name)}})));
 if(p==='/activity')return ok([{ref:'refs/heads/job/bell'}]);
 if(p.startsWith('/git/trees/'))return ok({tree:Object.entries(git[named(p.split('/')[3])]).map(([path,v])=>({type:'blob',path,sha:sha(v),size:131}))});
 if(notes.has(p.split('/')[3]))return ok(notes.get(p.split('/')[3]));
 if(p.startsWith('/git/blobs/'))return ok(Object.values(git).flatMap(Object.values).find(v=>sha(v)===p.split('/')[3]));
 if(p==='/commits')return ok([{commit:{committer:{date:named(u.searchParams.get('sha'))==='play'?'2026-01-02T00:00:00Z':'2026-01-09T00:00:00Z'}}}]);
 if(p.startsWith('/contents/')){const b=named(u.searchParams.get('ref'));return ok({download_url:`https://${elsewhere?'example.com':'media.githubusercontent.com'}/${encodeURIComponent(b)}/${p.slice(10)}?token=short`})}
 return new Response('',{status:404})
};
const files=library(dir),feed=media(dir,files,{request,limits:{branches:9,files:50,day:1e6,picture:4000,sound:4000}}),db=openStore(path.join(dir,'savepoint.db'),path.join(dir,'pictures'));
db.project({name:'Game',kind:'Games',repo:'studio/game'});const id=db.projects()[0].id;let turn=0;
const read=()=>feed.read(db.projects(),{projects:{[id]:{ok:true,saved:String(++turn)}}},'key',()=>'studio/game');
const own=createServer(handler({db,dir,url:'https://test.example.ts.net:8443',owner:'me@example.com',viewers:['you@example.com'],files,feed}));
try{
 elsewhere=true;await read();assert.equal(files.list(id).size,0);assert(!seen.some(x=>x[0].includes('example.com')),'only from where GitHub keeps files');
 elsewhere=false;broken='ArtSource/Sound/takes/bell_b.mp3';await read();assert.equal(feed.sounds(id)[0].takes.length,1);
 broken='';await read();
 const first=feed.sounds(id);assert.deepEqual(first.map(x=>[x.name,x.says,x.takes.map(t=>t.take).join('')]),[['bell','A small bell','AB']],'neither a page that isn’t a sound nor a file that is too big');
 assert.deepEqual(galleryItems(files.list(id)).filter(x=>x.category!=='sound').map(x=>[x.name,x.time]),[['Boat 01 side',Date.parse('2026-01-02T00:00:00Z')]]);
 assert(seen.filter(x=>x[0].includes('media.')).every(x=>!x[1]),'the key only goes to GitHub itself');assert(seen.some(x=>x[1]));
 // Nothing new: nothing comes down again, also after a restart.
 let n=seen.length;await media(dir,files,{request}).read(db.projects(),{projects:{[id]:{ok:true,saved:'x'}}},'key',()=>'studio/game');assert(seen.slice(n).every(x=>!x[0].includes('media.')&&!x[0].includes('/trees/')));
 // A worker replaced a take. The one from before can still be heard.
 git['job/bell']={...git.play,'ArtSource/Sound/takes/bell.mp3':mp3('three')};await read();
 const now=feed.sounds(id)[0];assert.deepEqual(now.takes.map(t=>[t.take,!!t.old]),[['A',false],['B',false],['A',true]]);

 // One that a collector brought already doesn't come again. Git LFS leaves its mark, and that is enough.
 const art=jpg('collected'),wolf='ArtSource/Blender/animals/look/wolf/trot.jpg';await files.save(id,'Collected.jpg',art,'screenshot',1);
 git.play={...git.play,[wolf]:art,'Screenshots/camp-01.jpg':jpg('camp')};notes.set(sha(art),'version https://git-lfs.github.com/spec/v1\noid sha256:'+createHash('sha256').update(art).digest('hex')+'\nsize 9\n');
 n=seen.length;await read();assert(!seen.slice(n).some(x=>x[0].includes('media.')&&x[0].includes('trot')));assert([...files.list(id).values()].some(x=>x.name==='Camp 01'));
 // The newest game goes first, the day has an end, and the page knows that more is waiting.
 {
  const other=fs.mkdtempSync(path.join(os.tmpdir(),'sp-day-')),lib=library(other);let day='2026-01-01';const m=media(other,lib,{request,today:()=>day,limits:{branches:9,files:50,day:1,picture:4000,sound:4000}});
  const two=[{id:'old',kind:'Games',repo:'x'},{id:'new',kind:'Games',repo:'x'}],now={projects:{old:{ok:true,saved:'2026-01-01'},new:{ok:true,saved:'2026-01-02'}}},go=()=>m.read(two,now,'key',()=>'studio/game');
  await go();assert.equal(lib.list('old').size,0);const some=lib.list('new').size;assert(some>0);assert(m.waits('new','2026-01-02'));await go();assert.equal(lib.list('new').size,some);
  for(let i=2;i<9;i++){day='2026-01-0'+i;await go()}assert(lib.list('old').size>0);assert(!m.waits('new','2026-01-02'));fs.rmSync(other,{recursive:true})
 }

 await new Promise(ok=>own.listen(0,'127.0.0.1',ok));const base='http://127.0.0.1:'+own.address().port,as=who=>({'Tailscale-User-Login':who,Origin:'https://test.example.ts.net:8443','Content-Type':'application/json'});
 db.saveFeed({checked:'',projects:{[id]:{ok:true,saved:'2026-01-09T00:00:00Z'}}});db.project({id,stream:true});
 const state=async(s='',who='me@example.com')=>(await fetch(base+'/api/state'+s,{headers:as(who)})).json(),post=async(to,x,who='me@example.com')=>(await fetch(base+'/api/'+to,{method:'POST',headers:{...as(who),'X-Savepoint':to},body:JSON.stringify(x)})).status;
 let bell=(await state()).projects[0].sounds[0];assert.equal(bell.name,'bell');assert.equal((await state()).projects[0].media.length,3,'a sound is no picture');
 const r=await fetch(base+bell.takes[0].src,{headers:as('me@example.com')});assert.equal(r.headers.get('content-type'),'audio/mpeg');
 const want={id:bell.id,want:true,words:' Deeper ',pick:bell.takes[1].src};
 assert.equal(await post('sound',want),200);assert.equal(await post('sound',{...want,id:'0'.repeat(16)}),409);assert.equal(await post('sound',{...want,pick:'/library/x'}),400);assert.equal(await post('sound',{...want,words:5}),400);assert.equal(await post('sound',want,'you@example.com'),403);
 assert.deepEqual((await state()).projects[0].sounds[0].wish,{want:true,words:'Deeper',pick:bell.takes[1].src});
 assert.equal(await post('asked',{sounds:[{id:bell.id,sent:'Deeper'}]}),200);assert.equal(await post('asked',{sounds:[{id:'0'.repeat(16),sent:'x'}]}),409);assert.equal(await post('asked',{}),400);
 assert.equal((await state()).projects[0].sounds[0].wish.sent,'Deeper');
 // Somebody builds along: the owner sees who, viewers only that it's a team.
 assert.equal(await post('project',{id,with:[' Robin ','Kim','Kim']}),200);assert.deepEqual((await state()).projects[0].with,['Robin','Kim']);for(const x of ['Robin',[''],['x'.repeat(41)],Array(13).fill('a')])assert.equal(await post('project',{id,with:x}),400);
 // Viewers get no sound, no name of one and no request, on stream or signed in.
 const hash=bell.takes[0].src.split('/').pop();await post('project',{id,approve:hash,show:true});
 for(const x of [await state('?stream=1'),await state('','you@example.com')]){assert.equal(x.projects.length,1);assert.equal(x.projects[0].shared,true);assert.doesNotMatch(JSON.stringify(x),/bell|Deeper|"sounds"|Robin|Kim|"with"/i)}
 assert.equal((await fetch(base+bell.takes[0].src,{headers:as('you@example.com')})).status,404);
 assert.equal(await post('sound',{id:bell.id,want:false,words:'',pick:''}),200);assert(!(await state()).projects[0].sounds[0].wish);

 // Finding them, and the message for the Lead.
 const ui=vm.createContext({document:{addEventListener(){},querySelector:()=>({}),querySelectorAll:()=>[]},addEventListener(){},location:{search:''},URLSearchParams,matchMedia:()=>({matches:true}),setInterval(){},setTimeout,clearTimeout,AbortSignal,fetch:()=>new Promise(()=>{})});
 for(const x of ['factory.js','sounds.js','app.js'])vm.runInContext(fs.readFileSync(new URL('./'+x,import.meta.url),'utf8'),ui);
 const list=[['step_sand','Boots on sand, no gun'],['rifle_shot','A loud bang'],['door_open','A heavy door'],['wind_trees','Wind through a forest']].map(([name,says],i)=>({id:'i'+i,name,says,time:1,path:'Sound/'+name+'.mp3',takes:[{src:'s'+i,take:'A',path:'Sound/'+name+'.mp3',time:1},{src:'t'+i,take:'B',path:'Sound/'+name+'_b.mp3',time:1}]}));
 ui.list=list;const find=q=>Array.from(vm.runInContext(`findSounds(list,${JSON.stringify(q)})`,ui),x=>x.name);
 assert.deepEqual(find('walking noises'),['step_sand']);assert.deepEqual(find('Gunshots'),['rifle_shot']);assert.deepEqual(find('doors'),['door_open']);assert.deepEqual(find('windy forest'),['wind_trees']);assert.deepEqual(find('zebra'),[]);assert.equal(find('sounds').length,4);
 list[0].wish={want:true,words:'Slower <b>',pick:'t0'};list[0].says='<img src=x>';
 const html=vm.runInContext(`S={zone:'UTC',answers:{},projects:[{id:'g',name:'Game',kind:'Games',sounds:list}]};open['wish i0']=true;open.tray=['s1','gone'];soundPage()+soundsOf(by('g'))`,ui);
 assert.match(html,/1 sound request for Game, not sent yet/);assert.doesNotMatch(html,/<img src=x>|Slower <b>/);assert.match(html,/Play in a row/);
 assert.equal(vm.runInContext('wishText(list[0])',ui),'Make a different one. Slower <b>\n  Closest so far: take B, step_sand_b.mp3');
 assert.equal(vm.runInContext("S.stream=true;soundsOf(by('g'))",ui),'');
}finally{own.close();db.close();fs.rmSync(dir,{recursive:true})}
console.log('Passed: pictures and sounds from GitHub, requests, and nothing of them for viewers');
