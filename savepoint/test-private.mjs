// Made-up projects by the hundred: names, marks, links, pictures and boards change at random, and GitHub answers only now and then. After every
// reading nothing private may be on the page that viewers get, and nothing open may be missing. "node test-private.mjs 5000" looks longer.
import fs from 'node:fs';import os from 'node:os';import path from 'node:path';
import {readAll} from './boards.mjs';import {openStore,view} from './server.mjs';
let seed=1,words=0,bad=0,looks=0,shown=0;
const random=()=>{seed=(seed*1664525+1013904223)>>>0;return seed/2**32},maybe=x=>random()<x,pick=list=>list[Math.floor(random()*list.length)];
// Every text gets a word of its own, so it's found wherever it comes out.
const word=()=>'zq'+[...String(words++)].map(c=>'abcdefghij'[+c]).join('')+'x',site='https://github.com/Somebody/kit/issues/';
const ref=n=>pick([`#${n}`,`GH-${n}`,`Somebody/kit#${n}`,site+n,`[here](${site}${n})`,`[#${n}](${site}${n})`]),mark=on=>on?' (private)':'';
const png=Buffer.concat([Buffer.from('89504e470d0a1a0a0000000d49484452','hex'),Buffer.alloc(40)]),J=x=>Response.json(x),none=()=>new Response('',{status:404});
const from=+process.argv[3]||0,until=+process.argv[2]||150;
const wrong=(...x)=>{bad++;console.log(...x)};

for(let round=from;round<until&&bad<20;round++){
 seed=round*7919+1;
 const boarded=maybe(.5),kind=pick(['Apps','Games']),many=maybe(.3),said=new Map(),hot=new Set();let now,secret=new Set(),known=new Set(),failing=0;
 // A new day on GitHub.
 const next=()=>{
  const s={issues:now?.issues.map(x=>({...x}))||[1,2,3,4,5,6].map(i=>({n:i+(many?200:0),w:word(),private:maybe(.35),open:maybe(.7),why:pick(['completed','not_planned'])})),pulls:now?.pulls.map(x=>({...x}))||[100,101,102,103,104].map(n=>({n,w:word(),refs:[],state:'open',draft:maybe(.3)}))};
  for(const x of s.issues){if(maybe(.3))x.w=word();if(maybe(.25))x.private=!x.private;if(maybe(.2))x.open=false}
  for(const x of s.pulls){if(!now||maybe(.4)){x.w=word();x.refs=maybe(.6)?[pick(s.issues).n]:[];x.link=x.refs.map(ref).join('');x.where=pick(['title','body','list'])}if(x.state==='open'&&maybe(.25))x.state=pick(['merged','closed'])}
  const all=[...s.issues,...s.pulls],line=k=>{const n=maybe(.45)?pick(all).n:0,w=word(),on=maybe(.12);return {k,n,w,on,text:`${w} thing${n?' for '+ref(n):''}${mark(on)}`}},lines=(k,n)=>Array.from({length:n},()=>line(k));
  s.about=maybe(.5)?line('description'):null;s.intro=line('intro');s.points=lines('point',4);s.log=lines('changelog',3);s.notes=lines('release note',3);s.release=line('release');s.plan=lines('milestone',2);s.goal=line('goal');s.steps=lines('step',2);s.asks=lines('question',2);
  s.jobs=s.issues.slice(0,3).map(x=>({k:'job',n:x.n,w:word(),on:maybe(.3),link:ref(x.n)}));s.done=[1,2].map(()=>{const n=pick(all).n;return {k:'finished',n,w:word(),on:maybe(.2),link:ref(n)}});
  s.pictures=now?.pictures.map(x=>({...x,private:maybe(.3)?!x.private:x.private}))||['docs/screen-0.png','docs/screen-1.png','docs/screen-2.png','icon-512.png'].map((f,i)=>({f,sha:(i+'abcdef'[round%6]+'e'+round%10).repeat(10),private:maybe(.3)}));
  s.hasLog=maybe(.4);s.saved=new Date(Date.now()+words*1000).toISOString();
  secret=new Set([...known,...s.issues.filter(x=>x.private).map(x=>x.n),...(boarded?[...s.jobs,...s.done].filter(x=>x.on).map(x=>x.n):[])]);belong(s);
  s.lines=[s.about,s.intro,...s.points,...s.log,...s.notes,s.release,...s.plan,s.goal,...s.steps,...s.asks,...s.jobs,...s.done].filter(Boolean);
  for(const x of [...all,...s.lines]){if(!said.has(x.w)&&(x.on||secret.has(x.n)))hot.add(x.w);said.set(x.w,x)}
  now=s
 };
 // A pull request that belongs to something private is private too.
 const belong=s=>{for(let i=0;i<2;i++)for(const x of s.pulls)if(x.refs.some(n=>secret.has(n)))secret.add(x.n)};
 const board=s=>`## Goal\nGoal for now: ${s.goal.text}\n${s.steps.map(x=>'- [ ] '+x.text).join('\n')}\n\n## Waiting on you\n${s.asks.map(x=>'- [ ] '+x.text+'?').join('\n')}\n\n## Doing now\n| Job | State | A | B | Chat |\n|---|---|---|---|---|\n${s.jobs.map(x=>`| ${x.w}${mark(x.on)} ${x.link} | working | | | |`).join('\n')}\n\n## Next\n1. None\n\n## Done\n| When | What | Link |\n|---|---|---|\n${s.done.map(x=>`| 2026-12-20 | ${x.w}${mark(x.on)} | ${x.link} |`).join('\n')}\n`;
 const readme=s=>`# Kit\n\n${s.intro.text}.\n\n## What it does\n${s.points.map(x=>`- **${x.w}:** thing${x.n?' for '+ref(x.n):''}${mark(x.on)}`).join('\n')}\n\n## Look\n${s.pictures.filter(x=>!x.private).map(x=>`![a](${x.f})`).join('\n')}\n\n## End (private)\n${s.pictures.filter(x=>x.private).map(x=>pick([`![a](${x.f})`,`<img src='${x.f}'>`,`| a | ![a](./${x.f}) |`])).join('\n')}\n`;
 const github=async url=>{
  const s=now,x=url.replace('https://api.github.com','').replace('/repos/Somebody/kit',''),page=+(x.match(/[?&]page=(\d+)/)?.[1]||1);
  if(!url.startsWith('https://api.github.com'))return none();
  if(x.startsWith('/user/repos'))return J([{name:'kit',pushed_at:s.saved}]);if(x==='')return J({pushed_at:s.saved,homepage:'',description:s.about?.text||'',default_branch:'main'});
  if(maybe(failing))return new Response('',{status:500});
  const main={number:900,title:'BOARD | kit',state:'open',body:board(s)},issue=x=>({number:x.n,title:x.w+mark(x.private),state:x.open?'open':'closed',state_reason:x.open?null:x.why,closed_at:'2026-12-21T01:00:00Z'});
  const pull=x=>({number:x.n,title:x.w+(x.refs.length&&x.where==='title'?' '+x.link:''),body:!x.refs.length||x.where==='title'?'':x.where==='list'?'Text.\n\nCloses #7777, '+x.link:'Fixes: '+x.link,draft:x.draft,created_at:'2026-12-20T01:00:00Z',merged_at:x.state==='merged'?'2026-12-22T01:00:00Z':null}),both=x=>({...pull(x),pull_request:{},state:x.state==='open'?'open':'closed',closed_at:'2026-12-22T01:00:00Z'});
  const open=s.pulls.filter(x=>x.state==='open'),closed=s.pulls.filter(x=>x.state!=='open');
  if(x==='/issues/900')return J(main);
  if(x.startsWith('/issues?state=open'))return J([...(boarded?[main]:[]),...(many?Array.from({length:130},(_,i)=>({number:1000+i,title:'Filler '+i,state:'open'})):[]),...s.issues.filter(x=>x.open).map(issue),...open.map(both)].slice(100*page-100,100*page));
  if(x.startsWith('/issues?state=closed'))return J(page===1?[...s.issues.filter(x=>!x.open).map(issue),...closed.map(both)]:[]);
  if(x.startsWith('/pulls?state=open'))return J(open.map(pull));if(x.startsWith('/pulls?state=closed'))return J(page===1?closed.map(pull):[]);
  if(x.startsWith('/releases'))return J([{name:s.release.text,tag_name:'v1',published_at:'2026-12-21T01:00:00Z',body:s.notes.map(x=>'- '+x.text).join('\n')}]);
  if(x.startsWith('/milestones'))return J(s.plan.map((x,i)=>({number:i+1,title:x.w+mark(x.on),description:x.text,state:'open'})));
  if(x==='/readme')return new Response(readme(s));
  if(x.startsWith('/git/trees/'))return J({tree:[...s.pictures.map(x=>({path:x.f,size:50000,type:'blob',sha:x.sha})),...(s.hasLog?[{path:'CHANGELOG.md',size:900,type:'blob',sha:'1'.repeat(40)}]:[])]});
  if(x==='/contents/CHANGELOG.md'&&s.hasLog)return new Response('# C\n\n## 1.0.0\n'+s.log.map(x=>'- '+x.text).join('\n'));
  return /\.png$/.test(x)?new Response(png):x.startsWith('/contents/')?none():J([])
 };
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'sp-private-')),db=openStore(path.join(dir,'a.db'),dir),options={zone:'UTC',owner:'Somebody',savePicture(){}},air=()=>JSON.stringify(view(db,true)).toLowerCase();
 // The page finds the project by itself first, so it has its own ID here.
 now={saved:new Date().toISOString()};db.saveFeed(await readAll([],{projects:{}},'t',options,github));db.auto({on:true});now=undefined;
 const id=db.projects().find(x=>x.repo?.endsWith('kit')).id;db.project({id,stream:true});let feed={projects:{}};
 for(let step=0;step<5;step++){
  next();failing=maybe(.5)?.15:0;feed=await readAll([{id,name:'Kit',kind,repo:'kit'}],feed,'t',options,github);db.saveFeed(feed);looks++;
  const got=feed.projects[id],out=air(),at=`round ${round}, step ${step}, ${kind}${boarded?' with a board':''}:`;
  // After a full reading: what is private now or was at an earlier full one. In between: what was private from its first day on.
  if(got.whole){known=new Set(secret);for(const [w,x] of said)x.on||known.has(x.n)?hot.add(w):hot.delete(w)}
  for(const [w,x] of said)if(out.includes(w)){shown++;if(hot.has(w))wrong('On stream,',at,x.k||(x.refs?'pull request':'issue'),x.text||w)}
  if(!got.problems.about)for(const x of now.pictures)if(x.private&&out.includes(`${id}-${x.sha.slice(0,12)}`))wrong('Picture on stream,',at,x.f);
  if(got.whole&&!boarded&&!many)for(const x of now.issues)if(x.open&&!got.quiet.includes(x.n)&&!out.includes(x.w)&&!known.has(x.n))wrong('Missing,',at,x.w);
  // The owner hides a job by hand: all that names it goes at once.
  const mine=view(db,false).projects.find(x=>x.id===id),job=(mine.board||mine.bench)?.jobs?.find(x=>!x.hidden&&!x.secret&&x.issue);
  if(job&&maybe(.2)){
   db.hide({id:job.id,hidden:true});secret.add(job.issue);known.add(job.issue);belong(now);if(!got.whole||failing)continue;
   const left=air();for(const x of [...now.lines,...now.issues,...now.pulls])if(secret.has(x.n)&&left.includes(x.w))wrong('On stream after hiding,',at,x.k||(x.refs?'pull request':'issue'),x.text||x.w)
  }
 }
 // Windows only removes files that nobody has open.
 db.close();fs.rmSync(dir,{recursive:true,force:true})
}
if(bad||shown<looks){console.log(`${bad} wrong in ${looks} readings, ${shown} lines shown`);process.exit(1)}
console.log(`Passed: nothing private on stream in ${looks} readings of made-up projects, ${shown} open lines there`);
