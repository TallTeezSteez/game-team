// Made-up projects by the hundred, always two that name each other's work: names, marks, links, pictures and boards change at random, and GitHub
// answers only now and then. After every reading nothing private may be on the page that viewers get, and nothing open may be missing.
// "node test-private.mjs 5000" looks longer.
import fs from 'node:fs';import os from 'node:os';import path from 'node:path';
import {readAll} from './boards.mjs';import {openStore,view} from './server.mjs';
let seed=1,words=0,bad=0,looks=0,shown=0,opened=0;
const random=()=>{seed=(seed*1664525+1013904223)>>>0;return seed/2**32},maybe=x=>random()<x,pick=list=>list[Math.floor(random()*list.length)],times=(n,fn)=>Array.from({length:n},(_,i)=>fn(i));
// Every text gets a word of its own, so it's found wherever it comes out.
const word=()=>'zq'+[...String(words++)].map(c=>'abcdefghij'[+c]).join('')+'x',mark=on=>on?pick([' (private)',' **(spoiler)**',' (*private*)']):'';
const png=Buffer.concat([Buffer.from('89504e470d0a1a0a0000000d49484452','hex'),Buffer.alloc(40)]),J=x=>Response.json(x),none=()=>new Response('',{status:404});
const from=+process.argv[3]||0,until=+process.argv[2]||100,wrong=(...x)=>{bad++;console.log(...x)};
// Every name a project has had on GitHub.
const called={};
// An issue or a pull request is "kit#12" here. In a text of its own project it's written in more ways than in another one's.
const ref=(key,at)=>{
 const [repo,n]=key.split('#'),name=pick(called[repo]),site=`https://github.com/Somebody/${name}/issues/${n}`,away=[`_Somebody/${name}#${n}_`,`Somebody/${name}#${n}`,site,`[here](${site})`,`<${site}>`,`**[#${n}](${site}#issuecomment-5)**`];
 return pick(repo===at?[`#${n}`,`**#${n}**`,`GH-${n}`,`_#${n}_`,`__see #${n}__`,`~~#${n}~~`,`(see #${n})`,`[#${n}](../issues/${n})`,...away]:away)
};
// What a line says: its word, and behind it, under it or above it the work it names.
const near=(x,at)=>x.key?pick([` for ${ref(x.key,at)}`,` for ${ref(x.key,at)}`,`\n  and ${ref(x.key,at)}`,`\n  - part of ${ref(x.key,at)}`]):'',line=(x,at)=>`${x.w} thing${mark(x.on)}${near(x,at)}`,flat=(x,at)=>`${x.w} thing${x.key?' for '+ref(x.key,at):''}${mark(x.on)}`;

for(let round=from;round<until&&bad<20;round++){
 seed=round*7919+1;
 called.kit=['kit'];called.den=['den'];const names=['kit','den'],all=Object.fromEntries(names.map(name=>[name,{name,boarded:maybe(.5),kind:pick(['Apps','Games']),many:maybe(.2),bare:maybe(.3)}]));
 const seen=new Set(),told=new Set(),wait=new Map(),said=new Map(),hot=new Set(),known=new Set(),links=new Map();let failing=0,down='',served=new Set(),p1=false;
 // All that is private with these marks: a pull request that names something private is private too, and one that names that one, and so on.
 const spread=(marks,ties)=>{const out=new Set(marks);for(let size=-1;size<out.size;){size=out.size;for(const [key,list] of ties)if(list.some(x=>out.has(x)))out.add(key)}return out};
 // A new day on GitHub. Files only change when something is saved.
 const next=()=>{
  for(const p of Object.values(all)){
   const old=p.now,s=p.now={issues:old?.issues.map(x=>({...x}))||times(6,i=>({key:p.name+'#'+(i+1+(p.many?200:0)),w:word(),private:maybe(.3),open:maybe(.7),why:pick(['completed','not_planned'])})),pulls:old?.pulls.map(x=>({...x}))||times(4,i=>({key:p.name+'#'+(100+i),w:word(),state:'open',draft:maybe(.3)}))};
   for(const x of s.issues){if(maybe(.3))x.w=word();if(maybe(.25))x.private=!x.private;if(maybe(.2))x.open=false}
   for(const x of s.pulls)if(x.state==='open'&&maybe(.25))x.state=pick(['merged','closed'])
  }
  for(const name of names)if(p1&&maybe(.12))called[name].push(name+'-'+called[name].length);p1=true;
  const keys=Object.values(all).flatMap(p=>[...p.now.issues,...p.now.pulls].map(x=>x.key));
  for(const p of Object.values(all)){
   const old=p.old,s=p.now,saved=!old||maybe(.6),make=k=>({k,key:maybe(.4)?pick(keys):'',w:word(),on:maybe(.12)}),lines=(k,n)=>times(n,()=>make(k)),keep=(name,fn)=>s[name]=saved||!old?fn():old[name];
   for(const x of s.pulls)if(!x.how||maybe(.4)){
    x.w=word();x.names=maybe(.6)?[pick(keys.filter(k=>k!==x.key))]:[];x.how=pick(['title','Closes: ','Text.\n\nCloses #7777, ','Fixes:\n- ','Resolves **','Part of ']);x.text=x.names.map(k=>ref(k,p.name)).join('')
   }
   // Some issues name another one in their title.
   for(const x of s.issues)if(!x.names||maybe(.1)){x.w=word();x.names=maybe(.12)?[pick(keys.filter(k=>k!==x.key))]:[];x.text=x.names.map(k=>' '+ref(k,p.name)).join('')}
   s.about=old&&maybe(.5)?{...old.about,on:old.about.on||maybe(.3)}:make('description');keep('intro',()=>make('intro'));keep('points',()=>lines('point',4));keep('log',()=>lines('changelog',3));keep('hasLog',()=>maybe(.4));
   keep('topic',()=>make('heading'));s.release=make('release');s.tag=make('tag');if(!s.tag.key.startsWith(p.name))s.tag.key='';s.notes=lines('release note',3);s.plan=lines('milestone',2);s.goal=make('goal');s.steps=lines('step',2);s.asks=lines('question',2);
   s.jobs=s.issues.slice(0,3).map((x,i)=>old&&maybe(.5)?{...old.jobs[i],on:old.jobs[i].on?maybe(.5):maybe(.3)}:{k:'job',key:x.key,w:word(),on:maybe(.2),where:pick([0,0,1,2,3]),link:ref(x.key,p.name),also:maybe(.25)?pick(keys):''});for(const x of s.jobs)if(x.also)x.alsoText??=' '+ref(x.also,p.name);
   s.done=times(2,()=>{const key=pick(keys);const x=maybe(.2)&&pick(s.issues);return x&&!x.text?{k:'finished',key:x.key,w:x.w,on:false,link:'main',loose:true}:{k:'finished',key,w:word(),on:maybe(.2),link:ref(key,p.name)}});
   keep('pictures',()=>old?.pictures.map(x=>({...x,private:maybe(.3)?!x.private:x.private}))||['docs/screen-0.png','docs/screen-1.png','docs/screen-2.png','icon-512.png'].map((f,i)=>({f,sha:(i+'abcdef'[round%6]+'e'+p.name.length).repeat(10),private:maybe(.3)})));
   s.saved=saved?new Date(Date.now()+words*1000).toISOString():old.saved;s.readme=saved?readme(p):old.readme;s.board=board(p);p.old=s;
   s.lines=[...(p.bare?[]:[s.about]),s.intro,...s.points,...(s.hasLog?s.log:[]),...s.notes,s.release,s.tag,...s.plan,s.goal,...s.steps,...s.asks,...s.jobs,...s.done];
   s.marks=new Set([...s.issues.filter(x=>x.private),...(p.boarded?[...s.jobs,...s.done].filter(x=>x.on):[])].flatMap(x=>[x.key,x.also]).filter(Boolean));s.ties=[...s.pulls,...s.issues].map(x=>[x.key,x.names]);if(p.boarded)s.ties.push(...s.jobs.filter(x=>x.also&&x.where<2).map(x=>[x.key,[x.also]]))
  }
  const secret=spread(new Set([...known,...Object.values(all).flatMap(p=>[...p.now.marks])]),[...links,...Object.values(all).flatMap(p=>p.now.ties)]);
  for(const p of Object.values(all))for(const x of [...p.now.issues,...p.now.pulls,...p.now.lines]){if(!said.has(x.w)){if(x.on&&x.k!=='job')told.add(x.w);wait.set(x.w,new Set([x.key,x.also].filter(Boolean).map(k=>k.split('#')[0])))}if(!said.has(x.w)&&(x.on||secret.has(x.key)||secret.has(x.also)))hot.add(x.w);said.set(x.w,{...x,p})}
 };
 const cell=(x,at)=>x.where===at?' '+x.link:'';
 const board=({name,now:s})=>`## Goal\nGoal for now: ${flat(s.goal,name)}\n${s.steps.map(x=>'- [ ] '+line(x,name)).join('\n')}\n\n## Waiting on you\n${s.asks.map(x=>'- [ ] '+line(x,name).replace(' thing',' thing?')).join('\n')}\n\n## Doing now\n| Job | State | Next step | Branch | Chat |\n|---|---|---|---|---|\n${s.jobs.map(x=>`| ${x.w}${mark(x.on)}${cell(x,0)} | working${cell(x,1)} | go on${cell(x,2)}${x.alsoText||''} | main${cell(x,3)} | |`).join('\n')}\n\n## Next\n1. None\n\n## Done\n| When | What | Link |\n|---|---|---|\n${s.done.map(x=>`| 2026-12-20 | ${x.w}${mark(x.on)} | ${x.link} |`).join('\n')}\n`;
 const readme=({name,now:s})=>`# Kit\n\n${flat(s.intro,name)}.\n\n## ${flat(s.topic,name)}\n${s.points.map(x=>`- **${x.w}:** thing${mark(x.on)}${near(x,name)}`).join('\n')}\n\n## Look\n${s.pictures.filter(x=>!x.private).map(x=>`![a](${x.f})`).join('\n')}\n\n## End (private)\n${s.pictures.filter(x=>x.private).map(x=>pick([`![a](${x.f})`,`<img src='${x.f}'>`,`| a | ![a](./${x.f}) |`])).join('\n')}\n`;
 const github=async url=>{
  if(!url.startsWith('https://api.github.com'))return none();
  if(url.includes('/user/repos'))return J(names.map((name,i)=>({id:71+i,name:called[name].at(-1),pushed_at:all[name].now.saved,description:text(all[name])})));
  const name=url.match(/\/repos\/Somebody\/(\w+)/)?.[1],p=all[name];if(!p)return none();
  const s=p.now,x=url.split('/repos/Somebody/'+name)[1],page=+(x.match(/[?&]page=(\d+)/)?.[1]||1),num=x=>+x.key.split('#')[1];
  if(x==='')return down===name?new Response('',{status:500}):J({id:71+names.indexOf(name),full_name:'Somebody/'+called[name].at(-1),pushed_at:s.saved,homepage:'',description:text(p),default_branch:'main'});
  if(maybe(failing))return new Response('',{status:500});
  const main={number:900,title:'BOARD | kit',state:'open',body:s.board},issue=x=>({number:num(x),title:x.w+mark(x.private)+x.text,state:x.open?'open':'closed',state_reason:x.open?null:x.why,closed_at:'2026-12-21T01:00:00Z'});
  const pull=x=>({number:num(x),title:x.w+(x.how==='title'?' '+x.text:''),body:!x.text||x.how==='title'?'':x.how+x.text+(x.how.endsWith('**')?'**':''),draft:x.draft,created_at:'2026-12-20T01:00:00Z',merged_at:x.state==='merged'?'2026-12-22T01:00:00Z':null}),both=x=>({...pull(x),pull_request:{},state:x.state==='open'?'open':'closed',closed_at:'2026-12-22T01:00:00Z'});
  const open=s.pulls.filter(x=>x.state==='open'),closed=s.pulls.filter(x=>x.state!=='open');
  if(x==='/issues/900'){if(p.boarded)served.add(name);return p.boarded?J(main):none()}
  if(x.startsWith('/issues?state=open')){if(page===1&&p.boarded)served.add(name);return J([...(p.boarded?[main]:[]),...(p.many?times(130,i=>({number:1000+i,title:'Filler '+i,state:'open'})):[]),...s.issues.filter(x=>x.open).map(issue),...open.map(both)].slice(100*page-100,100*page))}
  if(x.startsWith('/issues?state=closed'))return J(page===1?[...s.issues.filter(x=>!x.open).map(issue),...closed.map(both)]:[]);
  if(x.startsWith('/pulls?state=open'))return J(open.map(pull));if(x.startsWith('/pulls?state=closed'))return J(page===1?closed.map(pull):[]);
  if(x.startsWith('/releases'))return J([{name:flat(s.release,name),tag_name:`v1.2.0-${s.tag.w}${s.tag.key?'-GH-'+num(s.tag):''}${s.tag.on?'(private)':''}`,published_at:'2026-12-21T01:00:00Z',body:s.notes.map(x=>'- '+line(x,name)).join('\n')}]);
  if(x.startsWith('/milestones'))return J(s.plan.map((x,i)=>({number:i+1,title:x.w+mark(x.on),description:x.key?'For '+ref(x.key,name):'',state:'open'})));
  if(x==='/readme')return new Response(s.readme);
  if(x.startsWith('/git/trees/'))return J({tree:[...s.pictures.map(x=>({path:x.f,size:50000,type:'blob',sha:x.sha})),...(s.hasLog?[{path:'CHANGELOG.md',size:900,type:'blob',sha:'1'.repeat(40)}]:[])]});
  if(x==='/contents/CHANGELOG.md'&&s.hasLog)return new Response('# C\n\n## 1.0.0\n'+s.log.map(x=>'- '+line(x,name)).join('\n'));
  return /\.png$/.test(x)?new Response(png):x.startsWith('/contents/')?none():J([])
 };
 // Some projects have nothing but an address there, so the page takes the first sentence of the README.
 const text=p=>p.bare?'https://example.com':p.now.about.text??=flat(p.now.about,p.name);
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'sp-private-')),db=openStore(path.join(dir,'a.db'),dir),options={zone:'UTC',owner:'Somebody',savePicture(){},known:new Map()},air=()=>JSON.stringify(view(db,true)).toLowerCase();
 // The page finds the projects by itself, and the owner puts them on stream.
 next();db.saveFeed(await readAll([],{projects:{}},'t',options,github));db.auto({on:true});
 for(const p of Object.values(all)){p.id=db.projects().find(x=>x.repo===p.name).id;db.project({id:p.id,stream:true})}
 for(let step=0;step<5;step++){
  if(step)for(const p of Object.values(all))delete p.now.about.text;
  if(step)next();failing=maybe(.5)?.12:0;down=maybe(.1)?pick(names):'';served=new Set();
  db.saveFeed(await readAll(Object.values(all).map(p=>({id:p.id,name:p.name,kind:p.kind,repo:p.name})),db.feed(),'t',options,github));db.addNew();looks++;
  const got=p=>db.feed().projects[p.id],full=p=>got(p).ok&&got(p).whole,out=air(),at=p=>`round ${round}, step ${step}, ${p.kind}${p.boarded?' with a board':''}:`;
  // After a full reading: what is private now or was at an earlier one. In between: what was private from its first day on, and what the board says.
  for(const p of Object.values(all)){
   if(full(p)){for(const x of p.now.marks)known.add(x);for(const [key,list] of p.now.ties)links.set(key,[...new Set([...(links.get(key)||[]),...list])])}
   if(got(p).ok&&served.has(p.name))for(const x of p.now.jobs)if(x.also&&x.where<2)links.set(x.key,[...new Set([...(links.get(x.key)||[]),x.also])]);
   if(got(p).ok&&served.has(p.name))for(const x of [...p.now.jobs,...p.now.done])if(x.on){known.add(x.key);if(x.also)known.add(x.also);hot.add(x.w);told.add(x.w)}
   if(got(p).ok&&p.now.about.on){hot.add(p.now.about.w);told.add(p.now.about.w)}
  }
  // A finished line without a number is only known by the name of its issue, once both were read.
  for(const p of Object.values(all))if(full(p))for(const x of p.now.issues)seen.add(x.w);
  const secret=spread(known,links);
  // What was private from its first day on only counts until the project it's in was fully read once: it may not be private anymore by then.
  for(const p of Object.values(all))if(full(p))for(const l of wait.values())l.delete(p.name);
  for(const [w,x] of said)if(secret.has(x.key)||secret.has(x.also))hot.add(w);else if(!told.has(w)&&!wait.get(w).size)hot.delete(w);
  for(const [w,x] of said)if(out.includes(w)&&!(x.loose&&!seen.has(w))){shown++;if(hot.has(w))wrong('On stream,',at(x.p),x.k||(x.how?'pull request':'issue'),w,x.key||'',x.on?'(marked)':'')}
  for(const p of Object.values(all)){
   if(got(p).ok&&!got(p).problems.about)for(const x of p.now.pictures)if(x.private&&out.includes(`${p.id}-${x.sha.slice(0,12)}`))wrong('Picture on stream,',at(p),x.f);
   if(full(p)&&!p.boarded&&!p.many)for(const x of p.now.issues)if(x.open&&!db.feed().marked.includes('somebody/'+x.key)&&!secret.has(x.key)&&!db.feed().near.includes('somebody/'+x.key)&&Object.values(all).every(full)&&!out.includes(x.w))wrong('Missing,',at(p),x.w)
  }
  // Not one word about a project that wasn't fully read, is off stream or was taken off the page, in the other one. What names such a line is part of that.
  const without=(label,out,odd)=>{for(const u of odd){const not=spread(new Set([...known,...[...u.now.issues,...u.now.pulls].map(x=>x.key)]),links);for(const [w,x] of said)if(x.p!==u&&(not.has(x.key)||not.has(x.also))&&out.includes(w)&&!(x.loose&&!seen.has(w)))wrong(label,at(x.p),x.k||(x.how?'pull request':'issue'),w,x.key,x.also||'')}};
  without('Names what is not read,',out,Object.values(all).filter(p=>!full(p)));
  if(db.projects().length!==2)wrong('A project too many,',at(all.kit),db.projects().map(p=>p.repo).join(' '));
  if(maybe(.15)){const u=all[pick(names)];db.project({id:u.id,stream:false});without('Names what is off stream,',air(),[u]);db.project({id:u.id,stream:true})}
  // The owner hides a job by hand: all that names it goes at once, in the other project as well.
  const p=all[pick(names)],mine=view(db,false).projects.find(x=>x.id===p.id),job=(mine.board||mine.bench)?.jobs?.find(x=>!x.hidden&&!x.secret&&x.issue);
  if(job&&maybe(.2)){
   db.hide({id:job.id,hidden:true});known.add(p.name+'#'+job.issue);for(const x of p.now.jobs)if(p.boarded&&full(p)&&!got(p).problems.board&&x.key===p.name+'#'+job.issue&&x.also)known.add(x.also);if(!Object.values(all).every(full)||failing)continue;
   const left=air(),secret=spread(known,links);for(const p of Object.values(all))for(const x of [...p.now.lines,...p.now.issues,...p.now.pulls])if((secret.has(x.key)||secret.has(x.also))&&left.includes(x.w))wrong('On stream after hiding,',at(p),x.k||(x.how?'pull request':'issue'),x.w,x.key)
  }
  // Taken off the page for a while: what was hidden or private there is still so, also when it comes back.
  if(maybe(.08)){
   const u=all[pick(names)],rest=Object.values(all).filter(p=>p!==u),read=async l=>db.saveFeed(await readAll(l.map(p=>({id:p.id,name:p.name,kind:p.kind,repo:p.name})),db.feed(),'t',options,github));db.project({id:u.id,removed:true});without('Names what is gone,',air(),[u]);
   await read(rest);db.addNew();without('Names what is gone since the last reading,',air(),[u]);if(db.projects().length!==1)wrong('It came back by itself,',at(u));
   db.project({name:u.name,kind:u.kind,repo:u.name});db.project({id:u.id,stream:true})
  }
 }
 // "Show on stream" works for whatever isn't marked private, whatever hid it.
 if(Object.values(all).every(p=>db.feed().projects[p.id]?.ok&&db.feed().projects[p.id].whole!==false)){
  const lines=()=>view(db,false).projects.flatMap(p=>[...(p.board?.jobs||[]),...(p.board?.asks||[]),...(p.bench?.jobs||[]),...p.pulls]),off=lines().filter(x=>x.hidden&&!x.secret&&!/\((private|spoiler)\)/.test(x.title));
  if(off.length){const x=pick(off);db.hide({id:x.id,hidden:false});opened++;const on=JSON.stringify(view(db,true));if(!on.includes(JSON.stringify(x.title)))wrong('Shown but not there,',`round ${round}:`,x.title)}
 }
 db.close();fs.rmSync(dir,{recursive:true,force:true})
}
if(bad||shown<looks){console.log(`${bad} wrong in ${looks} readings, ${shown} lines shown`);process.exit(1)}
console.log(`Passed: nothing private on stream in ${looks} readings of made-up projects, ${shown} open lines there, ${opened} hidden ones shown again`);
