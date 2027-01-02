// node test.mjs   Uses made-up boards and a throwaway folder. Never talks to GitHub.
import fs from 'node:fs';import path from 'node:path';import os from 'node:os';import assert from 'node:assert/strict';
import vm from 'node:vm';import {createServer} from 'node:http';import {DatabaseSync} from 'node:sqlite';
import './test-collect.mjs';
import {library,saveFile} from './library.mjs';
import {createHash,generateKeyPairSync,sign} from 'node:crypto';import {spawnSync} from 'node:child_process';
import {works,chat,parsePcs,parseBoard,parseAsk,parseMilestones,parseNews,parseReadme,parseChangelog,parseRoadmap,findPictures,findIcon,sharePicture,plain,reader,readAll,key} from './boards.mjs';
// The owner's own files, made up: three games and apps, one of them kept off the stream.
const own=fs.mkdtempSync(path.join(os.tmpdir(),'sp-own-'));process.env.SAVEPOINT_OWN=own;
fs.mkdirSync(path.join(own,'art'));for(const x of ['one-1','home-1','style-photo','style-own'])fs.writeFileSync(path.join(own,'art',x+'.webp'),'x');
const past={ok:true,saved:'2026-12-20T00:00:00Z',board:{focus:'Old goal',paused:false,steps:[],asks:[],jobs:[],done:[],issue:3,updated:'2026-12-20T00:00:00Z'},milestones:[{title:'First',can:'Walk',done:false}],problems:{}};
fs.writeFileSync(path.join(own,'snapshot.json'),JSON.stringify({owner:'Somebody',zone:'America/Denver',words:[],projects:[{id:'one',name:'Hidden Valley',kind:'Games',repo:'one',board:true,c:'#fff',pics:['one-1']},{id:'two',name:'Second Game',kind:'Games',repo:'two',board:true,c:'#fff'},{id:'app',name:'Kit List',kind:'Apps',repo:'kit',c:'#fff'},{id:'home',name:'Home Budget',kind:'Apps',repo:'home',c:'#fff',stream:false,pics:['home-1','style-own']}],feed:{checked:'2026-12-20T00:00:00Z',projects:{one:past,two:past}}}));
const {openStore,handler,view,shipped,link,accessCheck}=await import('./server.mjs');
import {locate,readPage,readPicture,frameArt} from './pages.mjs';
const board=`Chats: [Game: Lead (9)](https://app.t3.codes/threads/env-1/abc-1) · [Game: Lead (10)](https://app.t3.codes/threads/env-1/abc-2) · [Bad](https://evil.com/threads/a/b)
## Goal
A game.
**Goal for now:** Try a second computer

**Session:** Building since 2026-12-28 09:10, from abc1234

- [x] One test
- [ ] A second test
## Waiting on Sam
- [ ] Keep the barn (#4)? It came first. Answers: Keep it / Change it
- [ ] Who took the money? (spoiler)
- [ ] Clothes: yours for good, or an item in the bag?
- [x] Old question?
## Doing now
| Job | Where it stands | Next step | Branch | Thread |
|---|---|---|---|---|
| **017** Goat pen (#3) | Sent 22fbaaf0. | Test | secret/branch | Game: Lead (9) |
| Sound | Parked at aa2834f2 | - | b | c |
| Map | #4. On C:/Unreal/x | - | b | game lead 10 |
## Next
1. New item
## Done
| When | What | Where |
|---|---|---|
| 2026-12-26 | Farm (#3) | main |
## Watch out
- Save game`;
const b=parseBoard(board);
{
 const q=parseBoard(board.replace('It came first.','See also #17.\n  More here.').replace('game lead 10','unknown').replace('More here.','More here. https://app.t3.codes/threads/e/thread-7').replaceAll('\n','\r\n'),[{number:17,title:'Roof',body:'GOAL: Keep rain out.'}]);
 assert.equal(q.asks[0].chat,'https://app.t3.codes/threads/e/thread-7');
 assert.equal(q.waiting,'Waiting on Sam');assert(q.context[0].source.includes('More here.')&&!q.context[0].source.includes('money'));
 assert.deepEqual(q.context[0].related.map(r=>r.n),[4,17]);assert.equal(q.context[0].related[1].summary,'Keep rain out.');
}
assert.equal(b.focus,'Try a second computer');assert.deepEqual(b.steps.map(x=>x.done),[true,false]);assert.equal(b.paused,false);assert.equal(b.session,'Building since 2026-12-28 09:10');
assert(b.asks[0].all.startsWith('Keep the barn'));assert.deepEqual({...b.asks[0],all:undefined},{all:undefined,title:'Keep the barn?',detail:'It came first.',options:['Keep it','Change it','You pick'],secret:false,issue:4,chat:'https://app.t3.codes/threads/env-1/abc-2'});
assert.equal(b.asks.length,3);assert.equal(b.lead,'https://app.t3.codes/threads/env-1/abc-2');for(const x of ['https://evil.com/threads/a/b','https://app.t3.codes/new?prompt=x','javascript:1'])assert.equal(chat(x),undefined);assert.equal(b.asks[1].secret,true);assert(!b.asks[1].title.includes('spoiler'));assert.deepEqual(b.asks[2].options,['You pick']);
assert.deepEqual(b.jobs.map(x=>[x.title,x.state]),[['Goat pen','sent'],['Sound','hold'],['Map','open']]);
{
 const active=board.replace('## Next','## Waiting for test\n\n## Next');
 for(const note of ['22fbaaf0 sent','Last build delivered, adding a gate']){
  const jobs=parseBoard(active.replace('Sent 22fbaaf0.',note)).jobs;
  assert.deepEqual(jobs.map(x=>x.state),['open','hold','open'],'Doing now still counts after a delivery')
 }
}
{const w=parseBoard(board.replace('## Next','## Waiting for test\n| Job | Where it stands | Next step | Branch | Thread |\n|---|---|---|---|---|\n| Fog (#6) | In play at 22fbaaf0 | Night | b | c |\n## Next'));assert.deepEqual(w.jobs.map(x=>[x.title,x.state,x.issue]).at(-1),['Fog','sent',6]);assert.equal(w.jobs.length,4)}
assert(!/secret\/branch|22fbaaf0|Unreal/.test(JSON.stringify(b)));assert.throws(()=>parseBoard('nope'));
assert.deepEqual(b.jobs[0].assignment,{worker:'Game: Lead (9)',status:'Sent.',next:'Test'});
assert(!/Lead/.test(JSON.stringify(b,(k,v)=>k==='assignment'?undefined:v)));
assert.equal(parseBoard(board.replace('## Doing now','## Doing now\n**Paused since Friday.** Start no job.')).paused,true);
assert.deepEqual(parseAsk('Yes to all?').options,['Yes','No','You pick']);assert.equal(plain('Sent 509b2fd1 in #42, 2026 see [here](https://x.y)'),'Sent, 2026 see here');
assert.deepEqual(parseMilestones('| | Milestone | You can | State |\n|---|---|---|---|\n| 1 | **One** | Go | Done, May |\n| 2 | Two | Run | Not done |').map(x=>x.done),[true,false]);
assert.deepEqual(parseNews('Boots | Walk.\nnonsense'),[['Boots','Walk.']]);
assert.deepEqual(b.jobs.map(x=>[x.issue,x.chat?.slice(-1)]),[[3,'1'],[undefined,undefined],[4,'2']],'each job and its question know their issue and their chat');
assert.equal(parseBoard(board.replace(/^Chats.*/,'Lead chat: https://app.t3.codes/threads/e/t')).lead,'https://app.t3.codes/threads/e/t');assert.deepEqual(b.done,[['Farm','2026-12-26',3]]);
const pcPage='Last updated: x\n\n## PCs\n| PC | Part | The owner says | Jobs at once | T3 Code link |\n|---|---|---|---|---|\n| Main PC | main | go | the rest | - |\n| Gaming PC | helper | go until 2026-12-29 05:00 -0700 | 1 | until 2027-01-20 |\n| Laptop | helper | whatever | 2 | - |\n';
const pcCard=(x,who='OWNER')=>({author_association:who,body:`**x**\n<!-- pc ${JSON.stringify(x)} -->\n`}),pcNotes=[pcCard({name:'Gaming PC',seen:'2026-12-28 21:00 -0700',jobs:['space-game: 012 mill (#12)'],has:{Unreal:'5.9',Graphics:'RTX 4080, 16 GB'},chat:'https://app.t3.codes/threads/env-2/x'}),pcCard({name:'Laptop',seen:'2026-12-28 21:00 -0700',jobs:[],has:{},chat:'https://evil.com/a/b'}),pcCard({name:'Main PC',seen:'2026-12-28 21:00 -0700',jobs:['fake']},'NONE'),{body:'hello'}];
const pc=parsePcs(pcPage,pcNotes);
assert.deepEqual(pc[1],{name:'Gaming PC',main:false,says:'go',until:'2026-12-29T12:00:00.000Z',share:1,link:'2027-01-20',seen:'2026-12-29T04:00:00.000Z',jobs:['space-game: 012 mill'],has:[['Unreal','5.9'],['Graphics','RTX 4080, 16 GB']],chat:'https://app.t3.codes/threads/env-2/x'});
assert.deepEqual([pc[0].main,pc[0].seen,pc[0].jobs.length,pc[2].says,pc[2].chat],[true,undefined,0,'pause',''],'a stranger can’t speak for a PC, and an unclear word means pause');assert.deepEqual(parsePcs('nothing here',[]),[]);
// The mark counts in any column of a row, on a second line, and beside a link.
{
 const more=parseBoard(board.replace('| 2026-12-26 | Farm (#3) | main |','| 2026-12-26 | Farm (#3) | main |\n| 2026-12-26 | Spoiler | Local (private) |').replace('| Sound | Parked at aa2834f2 | - | b | c |','| Sound | Parked | - | b (spoiler) | c |').replace('1. New item','1. New item\n   with the twin (private)\n2. Other item\n3. Third\n   - a point\n     - **( _spoiler_ )** #88\n4. Fourth\n\n   (<b>private</b>)\n5. Fifth\n\nSome (private) talk').replace('it came first','see https://x.y/z(private)'));
 assert.deepEqual(more.done,[['Farm','2026-12-26',3],['Spoiler (private)','2026-12-26']]);assert.deepEqual(more.jobs.map(x=>x.secret),[false,true,false]);assert.deepEqual(more.next,['New item (private)','Other item','Third (private)','Fourth (private)','Fifth']);assert(more.quiet.includes(88));
 for(const mark of ['  **(private)**','\t(*private*)','  `(private)`','  - ( Private )','(private)','  more\n\n  __(spoiler)__','  - [ ] Ask Sam (private)'])assert.equal(parseBoard(board.replace(/^- \[ \] Keep the barn.*$/m,x=>x+'\n'+mark)).asks[0].secret,true,mark);
 assert.deepEqual(parseBoard(board).asks.map(x=>x.secret),[false,true,false]);assert.deepEqual(parseAsk('Red or blue? Answers: Red / Blue (private)').options,['Red','Blue','You pick']);
 assert.deepEqual(parseMilestones('| | Milestone | You can | Notes |\n|---|---|---|---|\n| 1 | One | Go | (private) |').map(x=>x.title),['One (private)']);assert.deepEqual(parseNews('Boots | Walk. | (spoiler)'),[['Boots (private)','Walk.']]);
}
const long='Word '.repeat(160);for(const x of [`${long}(spoiler)`,'Who did it ( private )?'])assert.equal(parseAsk(x).secret,true,'a mark still counts after a cut');assert(/\(private\)$/.test(plain(long+'(spoiler)')));
console.log('Passed: boards, questions, chats, milestones, computers');

// A key that sees one project only: the others keep their last good copy.
const calls=[],remote=async(url,o)=>{
 assert.equal(o.method,'GET');assert(url.startsWith('https://api.github.com/'));calls.push(url);const u=url.replace('https://api.github.com','');
 const J=x=>Response.json(x),issue={state:'open',title:'BOARD | Game',number:7,body:board,updated_at:'2026-12-26T02:00:00Z'};
 if(u.startsWith('/user/repos'))return J([{name:'one'},{name:'newthing'},{name:'old',archived:true}]);
 if(!u.startsWith('/repos/Somebody/one'))return new Response('{}',{status:404});
 const x=u.slice('/repos/Somebody/one'.length);
 if(x.startsWith('/issues?state=closed'))return J([{title:'012 | Old well',closed_at:'2026-12-22T03:00:00Z',state_reason:'completed',number:5},{title:'farm',closed_at:'2026-12-26T09:00:00Z',state_reason:'completed',number:3},{title:'Dropped idea',closed_at:'2026-12-22T09:00:00Z',state_reason:'not_planned',number:6},{title:'A pull',pull_request:{},closed_at:'2026-12-22T09:00:00Z',state_reason:'completed',number:8}]);
 if(x==='')return J({pushed_at:'2026-12-27T05:00:00Z'});if(x==='/issues/7')return J(issue);if(x==='/issues/8')return J({state:'open',title:'PCS | Which computers',number:8,body:pcPage});if(x.startsWith('/issues/8/comments'))return J(pcNotes);if(x.startsWith('/issues?'))return J([{...issue,pull_request:{}},issue,{state:'open',title:'PCS | Which computers',number:8,body:pcPage}]);
 if(x.startsWith('/contents/docs/showcase/'))return new Response(Buffer.from([0xff,0xd8,1]));
 if(x==='/contents/docs/showcase')return J([{type:'file',name:'1.jpg',size:9,sha:'a'.repeat(40)},{type:'file',name:'evil.html',size:9,sha:'b'.repeat(40)}]);
 if(x.startsWith('/contents/'))return new Response('',{status:403});
 if(x.startsWith('/pulls?state=open'))return J([{number:12,title:'A longer dock',created_at:'2026-12-20T01:00:00Z',user:{login:'Friend'}},{number:13,draft:true,title:'Half done'}]);
 if(x.startsWith('/pulls'))return J([{number:9,title:'feat: a bridge (#9)',merged_at:'2026-12-26T01:00:00Z'},{title:'closed',merged_at:null}]);
 if(x.startsWith('/activity')){const old=x.includes('after=');return new Response(JSON.stringify(old?[{timestamp:'2026-12-20T20:00:00Z',actor:{login:'Friend'},activity_type:'push'}]:[{timestamp:'2026-12-27T05:00:00Z',actor:{login:'Somebody'},activity_type:'push'},{timestamp:'2026-12-25T06:30:00Z',actor:{login:'Friend'},activity_type:'push'}]),{headers:old?{}:{link:'<https://api.github.com/repos/Somebody/one/activity?after=x>; rel="next"'}})}
 return J([])};
const saved=[],opts={zone:'America/Denver',owner:'Somebody',savePicture:n=>saved.push(n)};
const first=structuredClone(shipped.feed);delete first.projects.one.people;first.projects.one.activity='2026-12-18T00:00:00Z';first.projects.one.saved='';first.projects.one.history=[['Goat fence','2026-12-19'],['Hidden cellar (spoiler)','2026-12-18']];
const one=await readAll(shipped.projects,first,'t',opts,remote),bell=one.projects.one;
assert(bell.ok);assert.equal(bell.board.issue,7);assert.deepEqual(bell.changes,[['A bridge','2026-12-26T01:00:00Z',9,[9]]]);
assert.deepEqual(bell.history,[['Farm','2026-12-26',3],['Old well','2026-12-21',5],['Goat fence','2026-12-19'],['Hidden cellar (spoiler)','2026-12-18']],'finished work only grows');
assert.deepEqual(bell.people,{Somebody:['2026-12-26'],Friend:['2026-12-20','2026-12-24']},'days follow the owner’s time zone');assert.equal(bell.activity,'2026-12-27T05:00:00Z');assert.deepEqual(bell.pulls.map(x=>x.number),[12]);assert(bell.board.asks[0].since);
assert.deepEqual(saved,['one-aaaaaaaaaaaa.jpg']);assert.equal(bell.problems.milestones,'access');assert.equal(bell.milestones.length,shipped.feed.projects.one.milestones.length);
assert.equal(one.projects.two.ok,false);assert.deepEqual(one.projects.two.board,shipped.feed.projects.two.board);assert.deepEqual(one.others,['one','newthing']);assert.deepEqual([one.pcs.repo,one.pcs.issue,one.pcs.list.length],['one',8,3]);
const n=calls.length;one.projects.one.complete=true;await readAll([shipped.projects.find(p=>p.id==='one')],one,'t',opts,remote);assert(calls.length-n<=9,'nothing new means few calls');
// An issue closed without a push shows up at the next reading.
const later=async(url,o)=>url.includes('/issues?state=closed')?Response.json([{title:'014 | Late mill',closed_at:'2026-12-27T20:00:00Z',state_reason:'completed',number:14}]):remote(url,o);
assert.deepEqual((await readAll([shipped.projects.find(p=>p.id==='one')],one,'t',opts,later)).projects.one.history[0],['Late mill','2026-12-27',14]);
// Closed issues beyond the first hundred, asked for since the last look, and one job that was marked private on the board.
{
 const p=shipped.projects.find(p=>p.id==='one'),asked=[],base=structuredClone(one);delete base.projects.one.names;base.projects.one.board.jobs.push({title:'The twist (private)',issue:900,state:'open',secret:true});base.projects.one.history.push(['Plain name','2026-12-20',900]);
 const many=async(url,o)=>{if(!url.includes('/issues?state=closed'))return remote(url,o);asked.push(url);const page=+url.match(/&page=(\d+)/)[1];
  return Response.json(page>2?[]:Array.from({length:page===1?100:3},(_,i)=>({title:page===2&&i===1?'014 | Late mill':page===2&&i===2?'Plain name':'Pull '+i,closed_at:'2026-12-27T20:00:00Z',state_reason:'completed',number:page===2&&i===1?14:page===2&&i===2?900:1000+page*100+i,...(page===1||!i?{pull_request:{}}:{})})))};
 const got=(await readAll([p],base,'t',opts,many)).projects.one;
 assert(got.history.some(x=>x[2]===14),'the 102nd is seen');assert(asked.every(u=>/&since=2\d{3}-/.test(u)));assert.deepEqual(got.history.filter(x=>x[2]===900).map(x=>x[0]),['Plain name (private)']);
 const again=(await readAll([p],{projects:{one:got}},'t',opts,later)).projects.one;assert.deepEqual(again.history.filter(x=>x[2]===900).map(x=>x[0]),['Plain name (private)'],'also when it left the board');
}
// A copy from before finished pull requests had a number is read again, without a push.
{
 const p=shipped.projects.find(p=>p.id==='one'),old=structuredClone(one);Object.assign(old.projects.one,{complete:true,changes:[['A bridge','2026-12-26T01:00:00Z']]});delete old.projects.one.made;
 assert.deepEqual((await readAll([p],old,'t',opts,remote)).projects.one.changes,[['A bridge','2026-12-26T01:00:00Z',9,[9]]]);
}
// A mark counts wherever the board has it: on a finished row or in any other line with the number. Its issue, pull requests and commits follow it.
{
 const p=shipped.projects.find(p=>p.id==='one'),fresh=()=>({projects:{one:{}}}),done='| 2026-12-26 | Farm (#3) | main |';
 const body=board.replace(done,done+'\n| 2026-12-25 | The twin lives (private) (#40) | main |').replace('- Save game','- Save game\n- #41 is a surprise (spoiler)');
 const hush=(pulls,commits=[])=>async(url,o)=>{
  if(url.endsWith('/issues/7'))return Response.json({state:'open',title:'BOARD | Game',number:7,body});
  if(url.includes('/issues?state=closed'))return Response.json([[40,'Twin story'],[41,'Party scene'],[42,'Fence']].map(([number,title])=>({number,title,closed_at:'2026-12-26T09:00:00Z',state_reason:'completed'})));
  if(url.includes('/issues?state=open'))return Response.json([{state:'open',title:'BOARD | Game',number:7,body}]);
  if(url.includes('/pulls?state=open'))return Response.json([{number:50,title:'Twin model',body:'Closes #40'},{number:51,title:'Lamp',body:'See #40'}]);
  if(url.includes('/pulls?state=closed'))return Response.json(pulls);if(url.includes('/commits?'))return Response.json(commits.map(message=>({parents:[1],commit:{message,committer:{date:'2026-12-26T01:00:00Z'}}})));
  return remote(url,o)};
 const got=(await readAll([p],fresh(),'t',opts,hush([],['Twin voice (#60)\n\nFixes #40','Barn door (#61)']))).projects.one,marked=(l,t)=>/\(private\)$|\(spoiler\)$/.test(l.find(x=>(x.title||x[0]).startsWith(t))?.title||l.find(x=>(x.title||x[0]).startsWith(t))?.[0]);
 for(const [list,secret,open] of [[got.history,['Twin story','Party scene'],['Fence']],[got.pulls,['Twin model','Lamp'],[]],[got.changes,['Twin voice'],['Barn door']]]){for(const x of secret)assert(marked(list,x),x);for(const x of open)assert(!marked(list,x),x)}
 assert.deepEqual(got.changes.map(x=>x[2]),[null,null],'a number in a commit is never taken for its pull request');
 // A finished row without a number, marked beside its name: also when the page already knew it without the mark, and in a commit of that name.
 const old=fresh();old.projects.one.history=[['Quiet end','2026-12-20']];
 const beside=async(url,o)=>url.endsWith('/issues/7')||url.includes('/issues?state=open')?(x=>Response.json(url.endsWith('/7')?x:[x]))({state:'open',title:'BOARD | Game',number:7,body:body.replace(done,done+'\n| 2026-12-26 | Quiet end | Local (private) |')}):hush([],['Quiet end'])(url,o);
 const known=(await readAll([p],old,'t',opts,beside)).projects.one;assert.deepEqual(known.history.filter(x=>x[0].startsWith('Quiet')).map(x=>x[0]),['Quiet end (private)']);assert(marked(known.changes,'Quiet end'));
 // Pull request 7 is hidden, then its text comes back in a commit that names an issue instead.
 const seen=(await readAll([p],fresh(),'t',opts,hush([],['Reveal ending (fixes #42)','Open the gate (#42)']))).projects.one;assert.deepEqual(seen.changes.map(x=>x[2]),[null,null]);
 // Twenty closed without a merge, newest first, and the merged one after them: still found, no commits needed.
 const many=[...Array.from({length:20},(_,i)=>({number:100+i,title:'Dropped '+i,merged_at:null})),{number:60,title:'Twin voice',body:'Fixes #40',merged_at:'2026-12-20T01:00:00Z'}];
 const real=(await readAll([p],fresh(),'t',opts,hush(many,['Twin voice (#60)']))).projects.one;assert.deepEqual(real.changes.map(x=>[x[0],x[2]]),[['Twin voice (private)',60]]);
}
// More finished issues than one look reads: the next looks go on where the last one stopped, and none is left out.
{
 const p=shipped.projects.find(p=>p.id==='one'),all=Array.from({length:1250},(_,i)=>({number:2000+i,title:'Job number '+i,closed_at:'2026-01-02T09:00:00Z',state_reason:'completed'}));let asked=0;
 const big=async(url,o)=>{if(!url.includes('/issues?state=closed'))return remote(url,o);asked++;const page=+url.match(/&page=(\d+)/)[1];return Response.json(url.includes('since=')?[]:all.slice(page*100-100,page*100))};
 const feed={projects:{one:{}}},count=()=>new Set(feed.projects.one.history.filter(x=>x[2]>=2000).map(x=>x[2])).size;
 feed.projects.one=(await readAll([p],feed,'t',opts,big)).projects.one;assert.equal(count(),1000);assert(feed.projects.one.back);
 feed.projects.one=(await readAll([p],feed,'t',opts,big)).projects.one;assert.equal(count(),1250);assert.equal(feed.projects.one.back,0);
 asked=0;await readAll([p],feed,'t',opts,big);assert.equal(asked,1,'then it only asks for what is new');
}
// The first key goes in before the first project.
const hub=ok=>async u=>u.endsWith('/user')&&ok?Response.json({login:'Somebody'}):new Response('{}',{status:401}),nobody={projects:{}};
assert.equal(await works('t',[],nobody,hub(true)),true);assert.equal(await works('t',[],nobody,hub(false)),false);assert.equal(await works('t',[{id:'x',repo:'x'}],{projects:{x:{ok:false},new:{ok:true}}},hub(true)),false);assert.equal(await works('t',[{id:'x',repo:'x'}],{projects:{x:{ok:true}}},hub(false)),true);
const none=await readAll(shipped.projects,one,'',opts,remote);assert.equal(none.projects.one.problems.repo,'setup');assert.equal(none.projects.one.board.issue,7);
console.log('Passed: read only, limited key, saved copies');

// A board can be the first thing in an empty repo. Follow it through closure, replacement and a lost repo.
{
 const db=openStore(':memory:'),name='sea',repo={id:88,name,created_at:new Date().toISOString()},page2='/user/repos?page=2';
 const slot=(air=false)=>view(db,air).projects.find(p=>p.name==='Sea');
 let number=4,kind='game',gone=false,listed=true,incomplete=false,fail=0;
 const github=async(url,o)=>{
  if(url.endsWith(page2))return incomplete?new Response('',{status:500}):Response.json(listed?[repo]:[]);
  if(url.includes('/user/repos'))return Response.json([],{headers:{link:'<https://api.github.com'+page2+'>; rel="next"'}});
  if(!url.includes('/Somebody/sea'))return remote(url,o);
  const issue={number,state:'open',title:'BOARD | Start here',body:'**One page that says where this '+kind+' is right now.**\n'+board};
  if(url.endsWith('/sea'))return gone?new Response('',{status:404}):Response.json(repo);
  if(/\/issues\/\d+$/.test(url))return url.endsWith('/'+number)?Response.json(issue):new Response('',{status:410});
  if(url.includes('/issues?state=open'))return fail?new Response('',{status:fail}):Response.json(number?[issue]:[{number:6,title:'Build a boat'}]);
  return remote(url.replace('/sea/','/one/'),o)
 };
 const read=async()=>{db.saveFeed(await readAll(db.projects(),db.feed(),'t',{...opts,discover:db.discover},github));db.addNew()};
 db.auto({on:true});await read();assert.equal(slot().kind,'Games');assert.equal(slot().issue,4);assert(!slot(true));
 const id=slot().id;db.project({id,stream:true,kind:'Apps'});number=0;
 for(fail of [404,500]){await read();assert.equal(slot().issue,4,'keep board on failed issue list')}
 fail=0;await read();assert(!slot().board);assert.equal(slot().bench.jobs.at(-1).title,'Build a boat');
 number=9;await read();assert.equal(slot().issue,9);assert.equal(slot().kind,'Apps','owner choice wins');
 gone=true;await read();await read();assert(slot(),'still on the second page');
 listed=false;incomplete=true;await read();await read();assert(slot(),'incomplete list');
 incomplete=false;await read();assert(slot());await read();assert(!slot()&&!slot(true));
 gone=false;listed=true;await read();assert.equal(slot(true).id,id);assert.equal(slot().kind,'Apps');
 repo.id=89;number=0;await read();assert(slot()&&!slot(true),'a different repo with the same name starts off stream');
 db.close()
}

// A game started here first. Its new board goes on the original private page, including on the first refresh.
{
 const db=openStore(':memory:'),id='bluebay',game={name:'Blue Bay',kind:'Games',stream:false,line:'Keep this line',typed:true,first:'bay.png'};
 db.saveSettings({...db.settings(),projects:{[id]:game}});
 assert.equal(db.note({game:id,kind:'Idea',body:'A lighthouse',archived:false}),201);
 const note=db.notes()[0],repo={name:'blue-bay',created_at:new Date().toISOString()};
 const github=(url,o)=>url.includes('/user/repos')?Response.json([repo]):remote(url.replace('/blue-bay','/one'),o);
 db.auto({on:true});
 for(let i=0;i<2;i++){
  db.saveFeed(await readAll(db.projects(),db.feed(),'t',{...opts,discover:db.discover},github));db.addNew();
  assert.deepEqual(db.projects().filter(p=>p.repo===repo.name||p.id===id),[{...game,id,added:true,repo:repo.name}]);
  assert.equal(view(db,false).projects.find(p=>p.id===id).issue,7);
  assert(!view(db,true).projects.some(p=>p.id===id));assert.deepEqual(db.notes(),[note])
 }
 db.close();
 // Different spellings on GitHub, another page with the same title, or a public page must never capture a repo.
 for(const [projects,repos] of [[{[id]:game},['blue-bay','bluebay']],[{[id]:game,other:game},['blue-bay']],[{[id]:{...game,stream:true}},['blue-bay']],[{other:game},['blue-bay']]]){
  const db=openStore(':memory:');db.saveSettings({...db.settings(),projects});
  db.saveFeed({projects:{},found:repos.map(repo=>({repo,saved:new Date().toISOString()}))});db.auto({on:true});
  assert.deepEqual(db.projects().filter(p=>repos.includes(p.repo)&&p.automatic&&!p.stream).map(p=>p.repo),repos);
  for(const p of Object.keys(projects))assert(!db.projects().find(q=>q.id===p).repo);
  db.close()
 }
}

// A project without a board: what GitHub knows about it fills the same page.
{
 const png=Buffer.concat([Buffer.from('89504e470d0a1a0a','hex'),Buffer.alloc(20)]),readme='# Kit\n\n![shot](docs/home.png)\n\nLists for a trip. Works offline.\n\n## Features\n- **Lists:** tick what is packed\n- Works without the internet\n- Share it with a friend\n- `src/app.ts` starts it\n\n## Known issues\n- It breaks\n\nWhat is known to be wrong:\n- The map is late\n';
 const about=parseReadme(readme);assert(about.intro.startsWith('Lists for a trip'));assert.deepEqual(about.points,[['Lists','Tick what is packed'],['Works without the internet',''],['Share it with a friend','']]);assert.deepEqual(about.pictures,['docs/home.png']);
 const log=parseChangelog('# Changelog\n## 1.2.0\n- **Maps:** draw a route\n- Faster start\n## 1.1.0\n- Old thing');assert.equal(log[0][0],'Maps');assert(log.length>=3);
 assert.deepEqual(parseRoadmap('- [x] One\n- [ ] Two').map(x=>[x.title,x.done]),[['One',true],['Two',false]]);
 const F=(path,size=50000)=>({path,size,type:'blob',sha:(path+'0'.repeat(40)).replace(/[^a-f0-9]/g,'0').slice(0,40)}),files=[F('docs/home.png'),F('Content/Textures/screen-rock.png'),F('tests/screen.png'),F('assets/screenshot-2.png'),F('public/icon-512.png',9000),F('src/favicon.ico',4000)];
 assert.deepEqual(findPictures(files,['docs/home.png']).map(x=>x.path),['docs/home.png','assets/screenshot-2.png'],'never textures or test files');assert.equal(findIcon(files).path,'public/icon-512.png');
 // The mark stays when a long text is cut, and counts for all that is under a heading or beside a point.
 const long='word '.repeat(60),shut=l=>l.every(x=>/\((private|spoiler)\)/.test(x.join?x.join(' '):x.title));
 assert(shut(parseRoadmap(`- [ ] ${long}(private)`)));assert(parseRoadmap(`- [ ] ${long}(private)`)[0].title.length<=90);assert(shut(parseRoadmap('## Later (private)\n- [ ] The twist')));
 for(const x of [`- **Twist:** ${long}(private)`,`- ${long}(spoiler)`,`- A long first sentence here. ${long}(private)`,'- The twist\n  is that (private)','- **The twist** is a twin\n  - the brother (private)'])assert(shut(parseChangelog('## 1.0.0\n'+x)),x);
 assert(shut(parseChangelog('## 2.0.0 (private)\n- One\n- Two\n### More\n- Three')));assert(!shut(parseChangelog('## 2.0.0 (private)\n- One\n## 1.0.0\n- Two').slice(1)));
 assert(shut(parseReadme(`# Kit\n\nHello there.\n\n## Secrets (private)\n- One\n- Two\n- Three`).points));assert(/\(private\)$/.test(parseReadme(`# Kit\n\n${long.repeat(3)}(private)\n`).intro));
 const site=async(u,o)=>{assert(!o.headers);return u==='https://kit.example.com/'?new Response('<meta property="og:image" content="/og.png">',{headers:{'content-type':'text/html'}}):new Response(u==='https://kit.example.com/og.png'?png:'no')};
 assert.deepEqual(await sharePicture('https://kit.example.com',site),png);for(const x of ['http://kit.example.com','https://localhost','https://10.0.0.1/','https://box.local/','https://kit.example.com:8443'])assert.equal(await sharePicture(x,async()=>assert.fail('asked '+x)),undefined);
 // Where a site sends us on to is checked before anything goes there.
 const sent=[],jump=to=>async u=>{sent.push(u);return u==='https://kit.example.com/'?new Response(null,{status:302,headers:{location:to}}):site(u.replace('www.','').replace('/start','/'),{})};
 for(const x of ['http://192.168.1.1/','https://10.0.0.1/admin','https://box.local/','file:///etc/passwd','https://kit.example.com/'])assert.equal(await sharePicture('https://kit.example.com',jump(x)),undefined);assert(sent.every(u=>u==='https://kit.example.com/'));
 assert.deepEqual(await sharePicture('https://kit.example.com',jump('https://www.kit.example.com/start')),png);
 // What GitHub already told costs nothing the next time.
 const known=new Map();let asks=0,free=0;const tagged=async(u,o)=>{asks++;if(o.headers['If-None-Match']==='"a"'){free++;return new Response(null,{status:304})}return Response.json({n:1},{headers:{etag:'"a"'}})},get=reader('t',tagged,known);
 assert.deepEqual([await get('/repos/a/b'),await get('/repos/a/b'),asks,free],[{n:1},{n:1},2,1]);
 const p={id:'kit',name:'Kit',kind:'Apps',repo:'kit'},kept=[],ask=[];
 const gh=async(url,o)=>{
  const u=url.replace('https://api.github.com',''),x=u.replace('/repos/Somebody/kit',''),J=x=>Response.json(x);ask.push(x);
  if(u.startsWith('/user/repos'))return J([{name:'kit',pushed_at:'2026-12-27T05:00:00Z'},{name:'fresh-idea',pushed_at:new Date().toISOString(),description:'A new one'}]);
  if(x==='')return J({pushed_at:'2026-12-27T05:00:00Z',homepage:'https://kit.example.com',description:'',default_branch:'main'});
  if(x==='/readme')return new Response(readme);if(x.startsWith('/git/trees/'))return J({tree:files});if(x.startsWith('/contents/')&&/\.(png|ico)$/.test(x))return new Response(png);
  if(x.startsWith('/issues?state=open'))return J([{state:'open',title:'Add a map',number:4,assignees:[],labels:[]}]);
  if(x.startsWith('/pulls?state=open'))return J([{number:5,title:'Half a map',draft:true,created_at:'2026-12-20T01:00:00Z'},{number:6,title:'Dark look',created_at:'2026-12-20T01:00:00Z'}]);
  if(x.startsWith('/pulls?state=closed'))return J(x.endsWith('page=1')?[{number:3,title:'First lists',merged_at:'2026-12-19T19:00:00Z'}]:[]);
  if(x.startsWith('/releases'))return J([{name:'Kit 1.0',tag_name:'v1.0',published_at:'2026-12-21T01:00:00Z',body:'- Packs itself'}]);
  if(x.startsWith('/contents/'))return new Response('',{status:404});return J([])};
 const got=await readAll([p],{projects:{}},'t',{zone:'UTC',owner:'Somebody',savePicture:n=>kept.push(n)},gh),k=got.projects.kit;
 assert(k.ok&&!k.board);assert.deepEqual(k.problems,{});assert.deepEqual(k.todo.map(x=>x.title),['Add a map']);assert.deepEqual(k.drafts.map(x=>x.number),[5]);assert.deepEqual(k.pulls.map(x=>x.number),[6]);assert.equal(k.history[0][0],'First lists');
 assert.equal(k.releases[0].tag,'v1.0');assert.equal(k.about.points.length,3);assert.equal(k.pictures.length,2);assert(k.icon&&kept.includes(k.icon));assert.equal(got.found.find(x=>x.repo==='fresh-idea').line,'A new one');
 // A second look saves no picture again, unless its file is gone.
 for(const here of [true,false]){kept.length=0;await readAll([p],got,'t',{zone:'UTC',owner:'Somebody',savePicture:n=>kept.push(n),hasPicture:()=>here},gh);assert.equal(kept.length>=3,!here)}
 // A private release says nothing, whatever headings its text has.
 for(const it of [{name:'2.0 (private)',tag_name:'v2'},{name:'2.0',tag_name:'v2 (private)'}]){const f=await readAll([p],{projects:{}},'t',{zone:'UTC',owner:'Somebody'},async(url,o)=>url.includes('/releases?')?Response.json([{...it,published_at:'2026-12-28T01:00:00Z',body:"Intro\n\n## What's Changed\n- The twist\n\n# More\n- And more"}]):gh(url,o));assert(f.projects.kit.news.length>1&&shut(f.projects.kit.news))}
 // Pictures in the README's private parts are never taken, however they are written, nor when they'd be found by their name.
 for(const x of ['## Reveal (private)\n\n![x](docs/home.png)','Reveal (private)\n---\nText\n\n![x](./docs/home.png)','<h2>Reveal (private)</h2>\n\n<img src="docs/home.png">','## More\nThe end (spoiler) ![x](docs/home.png)','## More\n- The end (private)\n\n  ![x](docs/home.png)','## Reveal (private)\n\n| Scene | Picture |\n|---|---|\n| One | a |\n| Two | ![x](docs/home.png) |','## More\n| Scene (private) | Picture |\n|---|---|\n| Two | ![x](docs/home.png) |','## More\n\nReveal (private)\nof it all\n---\n![x](docs/home.png)','<h2>\nReveal (private)\n</h2>\n\n<img src="docs/home.png">','## Reveal (private)\n~~~\n# Not a heading\n~~~\n![x](home.png)','## Reveal (private)\n![x][end]\n\n## Links\n[end]: docs/home.png']){
  const said='# Kit\n\nHello.\n\n![ok](assets/screenshot-2.png)\n\n'+x+'\n',f=async(url,o)=>url.endsWith('/readme')?new Response(said):gh(url,o),o={zone:'UTC',owner:'Somebody',savePicture(){}},pics=(await readAll([p],{projects:{}},'t',o,f)).projects.kit.pictures;
  assert.deepEqual([parseReadme(said).pictures,pics.length],[['assets/screenshot-2.png'],1],x)}
 {const o={zone:'UTC',owner:'Somebody',savePicture(){}},f=(await readAll([p],{projects:{kit:{...k,complete:false,pictures:['kit-old.png']}}},'t',o,async(url,o)=>url.endsWith('/readme')?new Response('',{status:500}):gh(url,o))).projects.kit;assert.deepEqual(f.pictures,['kit-old.png'],'without the README the old ones stay')}
 {const o={zone:'UTC',owner:'Somebody',savePicture(){}},was=k.pictures,f=(await readAll([p],{projects:{kit:{...k,complete:false}}},'t',{...o,hasPicture:()=>false},async(url,o)=>url.endsWith('/readme')?new Response('# Kit\n\n## End (private)\n![x](docs/home.png)'):/screenshot-2\.png$/.test(url)?new Response('',{status:500}):gh(url,o))).projects.kit;assert.deepEqual(f.pictures,[was[1]],'private by now: gone at once')}
 // A private issue far down the list still covers its pull request, also in a project with a board.
 for(const own of [false,true]){
  const list=[...(own?[{state:'open',title:'BOARD | kit',number:900,body:board}]:[]),...Array.from({length:130},(_,i)=>({state:'open',title:i===120?'Twin (private)':'Job '+i,number:200+i}))],f=await readAll([p],{projects:{}},'t',{zone:'UTC',owner:'Somebody'},async(url,o)=>url.includes('/issues?state=open')?Response.json(list.slice(100*(+url.match(/&page=(\d+)/)[1]-1)).slice(0,100)):url.includes('/pulls?state=open')?Response.json([{number:500,title:'Brother model',body:'Closes #320',created_at:'2026-12-20T01:00:00Z'}]):gh(url,o));
  assert.equal(f.projects.kit.pulls[0].title,'Brother model (private)');if(!own)assert.equal(f.projects.kit.todo.length,60)}
 // What was private once stays so on the board as well, under a new name: its job, a question, the goal, a step, and a line in the news.
 {
  const page=(a,rest)=>`## Goal\nGoal for now: ${rest?'Finish #12':'Build it'}\n${rest?'- [ ] Record #12\n- [ ] Paint':''}\n\n## Waiting on you\n${rest?'- [ ] Which last scene for #12?':'None'}\n\n## Doing now\n| Job | State | A | B | Chat |\n|---|---|---|---|---|\n| ${a} #12 | working | | | |\n| Boats #13 | working | | | |\n\n## Next\n1. None\n\n## Done\n| When | What | Link |\n|---|---|---|\n`;
  const on=body=>async(url,o)=>url.includes('/issues?state=open')||url.endsWith('/issues/7')?(x=>Response.json(url.endsWith('/7')?x:[x]))({state:'open',title:'BOARD | kit',number:7,body}):url.includes('/releases?')?Response.json([{name:'2',tag_name:'v2',published_at:'2026-12-28T01:00:00Z',body:'- Final scene by @a in https://github.com/a/kit/pull/12\n- New boats #13'}]):gh(url,o),o={zone:'UTC',owner:'Somebody'};
  const was=await readAll([p],{projects:{}},'t',o,on(page('Ending (private)'))),now=(await readAll([p],was,'t',o,on(page('Final reveal',true)))).projects.kit;
  assert(!now.problems.board,now.problems.board);assert.deepEqual(now.board.jobs.map(x=>!!x.secret),[true,false]);assert.deepEqual([now.board.asks[0].secret,now.board.focus,...now.board.steps.map(x=>x.title)],[true,'Finish (private)','Record (private)','Paint']);assert(shut([now.news[0]])&&!shut([now.news[1]]));
 }
 // A picture or an icon that is private by now goes, also when it was here before and there's nothing else to show.
 {
  const o={zone:'UTC',owner:'Somebody',savePicture(){}},list=[...files.filter(f=>!/\.(png|ico|jpg|webp)$/.test(f.path)),F('docs/screen.png'),F('icon-512.png',9000)],read=(said,site)=>async(url,x)=>url.endsWith('/readme')?said===null?new Response('',{status:500}):new Response(said):url.includes('/git/trees/')?Response.json({tree:list}):gh(url,x);
  const was=await readAll([p],{projects:{}},'t',o,read('# Kit\n\nHello.')),q=was.projects.kit,again=async said=>(await readAll([p],{projects:{kit:{...q,complete:false}}},'t',o,read(said))).projects.kit;assert(q.pictures.length===1&&q.icon);
  let f=await again('# Kit\n\n## End (private)\n![x](docs/screen.png)\n\n| ![i](icon-512.png) |\n|---|');assert.deepEqual([f.pictures,f.icon],[[],undefined]);
  f=await again(null);assert.deepEqual([f.pictures,f.icon],[q.pictures,q.icon],'without an answer all stays');
 }
 // The second hundred open issues don't come: what the first said counts, and on stream a new pull request that belongs to one waits.
 {
  const first=Array.from({length:100},(_,i)=>({state:'open',title:i===5?'Twin (private)':'Job '+i,number:200+i})),pull=(number,n)=>({number,title:'Work '+number,body:n?'Closes #'+n:'',created_at:'2026-12-20T01:00:00Z'}),o={zone:'UTC',owner:'Somebody'},half=ok=>async(url,x)=>url.includes('/issues?state=open')?url.endsWith('page=1')?Response.json(first):ok?Response.json([]):new Response('',{status:500}):url.includes('/pulls?state=open')?Response.json([pull(500,205),pull(501,206),...(ok?[]:[pull(502,390),pull(503)])]):gh(url,x);
  const was=await readAll([p],{projects:{}},'t',o,half(true)),now=await readAll([p],was,'t',o,half(false)),d=now.projects.kit;assert.deepEqual([d.whole,d.safe.pulls.length,d.pulls[0].title],[false,2,'Work 500 (private)']);
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'sp-half-')),db=openStore(path.join(dir,'a.db'),dir);db.auto({on:true});db.saveFeed(now);const id=db.projects().find(x=>x.repo==='kit')?.id;
  if(id){db.saveFeed({...now,projects:{[id]:d}});db.project({id,stream:true});const air=JSON.stringify(view(db,true));assert(air.includes('Work 501')&&!air.includes('Work 503')&&!air.includes('Work 500')&&!air.includes('Work 502'));assert(JSON.stringify(view(db,false)).includes('Work 502'))}else assert.fail('no project')
 }
 // An issue or pull request can be named in many ways, all of them count.
 const link='https://github.com/Somebody/kit/issues/12',o={zone:'UTC',owner:'Somebody',savePicture(){}},twice=async(q,a,b)=>{const was=await readAll([q],{projects:{}},'t',o,a);return (await readAll([q],was,'t',o,b)).projects.kit};
 for(const x of ['#12','GH-12','Somebody/kit#12',link,`[the scene](${link})`,`[#12](${link})`,`<${link}>`,`#7, ${link}`]){
  const on=body=>async(url,w)=>url.includes('/issues?state=open')||url.endsWith('/issues/7')?(y=>Response.json(url.endsWith('/7')?y:[y]))({state:'open',title:'BOARD | kit',number:7,body}):url.includes('/pulls?state=open')?Response.json([{number:44,title:'Last page',body:'Text.\n\nCloses '+x,created_at:'2026-12-20T01:00:00Z'}]):url.includes('/releases?')?Response.json([{name:'2',tag_name:'v2',published_at:'2026-12-28T01:00:00Z',body:'- A new last page in #44'}]):url.endsWith('/readme')?new Response('# Kit\n\nReveal the winner in '+x+'.'):gh(url,w);
  const page=(name,done='')=>`## Goal\nGo\n\n## Waiting on you\nNone\n\n## Doing now\n| Job | State | A | B | Chat |\n|---|---|---|---|---|\n| ${name} ${x.replace('#7, ','')} | working | | | |\n\n## Next\n1. None\n\n## Done\n| When | What | Link |\n|---|---|---|\n${done}`,d=await twice(p,on(page('Ending (private)')),on(page('Final reveal',`| 2026-12-20 | The last scene | ${x} |\n`)));
  assert(d.board.jobs[0].secret&&shut([[d.pulls[0].title],[d.news[0][0]],[d.about.intro],[d.about.line]])&&shut(d.history.filter(h=>/last scene/.test(h[0]))),x)
 }
 // A hidden job takes its pull request along, and that one the news about it.
 {
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'sp-tied-')),db=openStore(path.join(dir,'a.db'),dir),d=(await readAll([p],{projects:{}},'t',o,async(url,w)=>url.includes('/issues?state=open')?Response.json([{number:12,title:'The scene',state:'open'}]):url.includes('/pulls?state=open')?Response.json([{number:44,title:'Work',body:'Closes #12',created_at:'2026-12-20T01:00:00Z'}]):url.includes('/releases?')?Response.json([{name:'2',tag_name:'v2',published_at:'2026-12-28T01:00:00Z',body:'- New page in #44\n- New boats'}]):gh(url,w)));
  db.saveFeed(got);db.auto({on:true});const id=db.projects().find(x=>x.repo==='kit').id;db.saveFeed({...got,projects:{[id]:d.projects.kit}});db.project({id,stream:true});
  const air=()=>JSON.stringify(view(db,true));assert(air().includes('New page'));db.hide({id:view(db,false).projects.find(x=>x.id===id).bench.jobs.find(x=>x.title==='The scene').id,hidden:true});assert(!/New page|"Work"|The scene/.test(air())&&air().includes('New boats'))
 }
 // A private picture goes, even when the list of the showcase doesn't come. A private icon goes, also in a game with a board.
 {
  const list=[...files.filter(f=>!/\.(png|ico)$/.test(f.path)),F('docs/screen.png'),F('icon-512.png',9000)],read=(said,down)=>async(url,w)=>url.endsWith('/readme')?new Response(said):url.endsWith('/docs/showcase')&&down?new Response('',{status:500}):url.includes('/git/trees/')?Response.json({tree:list}):gh(url,w),end='# Kit\n\n## End (private)\n![x](docs/screen.png) ![x](icon-512.png)';
  const was=(await readAll([p],{projects:{}},'t',o,read('# Kit\n\nHello.'))).projects.kit;assert(was.pictures.length&&was.icon);
  assert.deepEqual((await readAll([p],{projects:{kit:{...was,complete:false}}},'t',o,read(end,true))).projects.kit.pictures,[]);
  const game=said=>async(url,w)=>url.includes('/issues?state=open')||url.endsWith('/issues/7')?(x=>Response.json(url.endsWith('/7')?x:[x]))({state:'open',title:'BOARD | kit',number:7,body:board}):read(said)(url,w),q={...p,kind:'Games'};
  let f=await readAll([q],{projects:{}},'t',o,game('# Kit\n\nHello.'));assert(f.projects.kit.icon);f=await readAll([q],f,'t',o,game('# Kit\n\nHello.'));assert(f.projects.kit.icon);f.projects.kit.complete=false;assert(!(await readAll([q],f,'t',o,game(end))).projects.kit.icon)
 }
 // A pull request that gets a new name and a private issue while the second hundred issues don't come. And a private issue on page eleven.
 {
  const list=[...Array.from({length:1050},(_,i)=>({state:'open',title:'Job '+i,number:2000+i})),{state:'open',title:'Twin (private)',number:110}],read=(title,body,last)=>async(url,w)=>{const n=+url.match(/[?&]page=(\d+)/)?.[1];return url.includes('/issues?state=open')?n>last?new Response('',{status:500}):Response.json(list.slice(100*n-100,100*n)):url.includes('/pulls?state=open')?Response.json([{number:500,title,body,created_at:'2026-12-20T01:00:00Z'}]):gh(url,w)};
  const d=await twice(p,read('Boats','',99),read('Twin model','Closes #110',5));assert.deepEqual([d.whole,d.pulls[0].title,d.safe.pulls[0].title],[false,'Twin model (private)','Boats (private)']);
  assert.equal((await readAll([p],{projects:{}},'t',o,read('Twin model','Closes #110',99))).projects.kit.pulls[0].title,'Twin model (private)');
  list.pop();const e=await twice(p,read('Boats','',99),read('Twin model','Closes #110',5));assert.deepEqual([e.whole,e.pulls[0].title,e.safe.pulls[0].title],[false,'Twin model','Boats'],'the owner sees it, viewers wait')
 }
 // Two projects that name each other's work, and what GitHub says about a project.
 {
  const q={id:'den',name:'Den',kind:'Apps',repo:'den'},pull=(number,title,body)=>({number,title,body,created_at:'2026-12-20T01:00:00Z'}),page=(jobs,done='')=>`## Goal\nGo\n\n## Waiting on you\nNone\n\n## Doing now\n| Job | State | Next step | B | Chat |\n|---|---|---|---|---|\n${jobs}\n\n## Next\n1. None\n\n## Done\n| When | What | Link |\n|---|---|---|\n${done}`;
  // What each project has: its description, open issues, open pull requests, a board, a README, and which of its requests fail.
  const world=all=>async(url,w)=>{
   const name=url.match(/\/repos\/Somebody\/(kit|den)(?=\/|$)/)?.[1],x=all[name];if(!x)return gh(url,w);const at=url.split('/Somebody/'+name)[1];if((x.down||[]).some(t=>t?at.startsWith(t):!at))return new Response('',{status:500});
   const main=x.board&&{state:'open',title:'BOARD | '+name,number:7,body:x.board};
   if(!at)return Response.json({pushed_at:x.saved||'2026-12-28T01:00:00Z',homepage:'',full_name:x.full,description:x.said??'Hello.',default_branch:'main'});if(at==='/issues/7')return main?Response.json(main):new Response('',{status:404});
   if(at.startsWith('/issues?state=open')){const n=+at.match(/&page=(\d+)/)[1];return x.last&&n>x.last?new Response('',{status:500}):Response.json([...(main?[main]:[]),...(x.issues||[])].slice(100*n-100,100*n))}
   if(at.startsWith('/pulls?state=open'))return Response.json(x.pulls||[]);if(at.startsWith('/releases?'))return Response.json(x.releases||[]);if(at.startsWith('/commits?'))return Response.json((x.commits||[]).map(message=>({parents:[1],commit:{message,committer:{date:'2026-12-26T01:00:00Z'}}})));if(at==='/readme')return x.readme?new Response(x.readme):new Response('',{status:404});
   return /[?]/.test(at)?Response.json([]):new Response('',{status:404})
  };
  const go=async(...steps)=>{let f={projects:{}};for(const x of steps)f=await readAll([p,q],f,'t',o,world(x));return f},is=t=>/\((private|spoiler)\)/.test(t);
  // A pull request in one project that names private work of the other one, before and after that one gets its mark.
  const twin=on=>({kit:{issues:[{state:'open',number:12,title:'Twin'+(on?' (private)':'')}]},den:{pulls:[pull(5,'Work','Part of Somebody/kit#12'),pull(6,'Boats','Closes #12')]}});
  for(const f of [await go(twin(true)),await go(twin(false),twin(true)),await go(twin(true),twin(false))]){const [a,b]=f.projects.den.pulls;assert(is(a.title));assert(!is(b.title),'its own #12 is another one')}
  assert(!is((await go(twin(false))).projects.den.pulls[0].title));
  // A pull request that names one that names private work, and so on, also across projects. One that names something open stays.
  const chain=(await go({kit:{issues:[{state:'open',number:12,title:'Twin (private)'},{state:'open',number:13,title:'Boat'}],pulls:[pull(21,'One','See #12'),pull(22,'Two','After #21'),pull(23,'Boats','See #13')]},den:{pulls:[pull(5,'Three','Needs Somebody/kit#22'),pull(6,'Four','Builds on #5')]}})).projects;
  assert.deepEqual([...chain.kit.pulls,...chain.den.pulls].map(x=>is(x.title)),[true,true,false,true,true]);
  // A chain through an issue: its title names the private one, or its row on the board does. And numbers in bold, italics or struck out.
  const row=(await go({kit:{board:page('| New scene #13 | working | Finish #12 | | |'),issues:[{state:'open',number:12,title:'Twin (private)'}],pulls:[pull(5,'Queen','Closes #13')]},den:{}})).projects.kit;assert(is(row.pulls[0].title));
  // Such a row that comes while the issues after the first hundred don't: it counts at once, and at the next reading.
  {const at=(row,last)=>({kit:{board:page(row),issues:[{state:'open',number:12,title:'Twin (private)'},...Array.from({length:150},(_,i)=>({state:'open',number:1000+i,title:'Filler '+i}))],pulls:[pull(5,'Queen','Closes #13')],last},den:{pulls:[pull(6,'King','Part of Somebody/kit#13')]}}),bad=at('| New scene #13 | working | Finish #12 | | |',1),was=at('| New scene #13 | working | go on | | |');
   for(const f of [await go(was,bad),await go(was,bad,was),await go(bad)]){assert(is(f.projects.kit.pulls[0].title));if(f.projects.kit.safe?.pulls)assert(is(f.projects.kit.safe.pulls[0].title));assert(is(f.projects.den.pulls[0].title))}}
  // Without a number, private work is known by the name of its issue, on the board, in a pull request and in finished work.
  const queen=(on='')=>[{state:'open',number:3,title:'The queen dies'+on}],named=f=>{const d=f.projects.kit;return [...(d.board?.jobs||[]).map(x=>x.secret),...(d.pulls||[]).map(x=>is(x.title)),...(d.history||[]).map(x=>is(x[0]))]};
  assert.deepEqual(named(await go({kit:{board:page('| The queen dies | working | | | |','| 2026-12-28 | The queen dies | main |'),issues:queen(' (private)'),pulls:[pull(5,'feat: the queen dies',''),pull(6,'Boats','')]},den:{}})),[true,true,false,true]);
  for(const name of ['The queen dies','The end of the hall'])assert.deepEqual(named(await go({kit:{board:page('| Big scene (private) (#3) | working | | | |'),issues:queen()},den:{}},{kit:{board:page('',`| 2026-12-28 | ${name} | main |`),issues:queen()},den:{}})),[true],name);
  assert.deepEqual(named(await go({kit:{board:page('| Big scene (private) (#3) | working | | | |'),issues:queen()},den:{}},{kit:{board:page('','| 2026-12-28 | Big scene (#3) | main |\n| 2026-12-28 | Boats | main |'),issues:queen()},den:{}})),[true,false]);
  const title=(await go({kit:{issues:[{state:'open',number:12,title:'Twin (private)'},{state:'open',number:13,title:'New scene for #12'},{state:'open',number:14,title:'Boat'}],pulls:[pull(5,'Queen','Closes #13'),pull(6,'Sail','Closes #14')]},den:{}})).projects.kit;assert.deepEqual(title.pulls.map(x=>is(x.title)),[true,false]);
  for(const x of ['_See #12_','__See #12__','***#12***','~~#12~~','`#12`','_#12_','_GH-12_','_Somebody/kit#12_','__https://github.com/Somebody/kit/issues/12__','_issue 12_'])
   assert(is((await go({kit:{issues:[{state:'open',number:12,title:'Twin (private)'}],pulls:[pull(5,'Work',x)]},den:{}})).projects.kit.pulls[0].title),x);
  // Every name a project ever had, also after more than one change.
  {const with3=(full,on,text='')=>({kit:{full,issues:[{state:'open',number:12,title:'Twin'+(on?' (private)':'')}]},den:{pulls:[pull(5,'Work',text)]}});
   for(const x of ['kit','kit-two','kit-three'])assert(is((await go(with3('Somebody/kit',true),with3('Somebody/kit-two',true),with3('Somebody/kit-three',false,'See Somebody/'+x+'#12'))).projects.den.pulls[0].title),x)}
  // GitHub's list has the new name while the project itself doesn't answer. It isn't added a second time, and never after the owner took it off.
  {
   const dir=fs.mkdtempSync(path.join(os.tmpdir(),'sp-name-')),db=openStore(path.join(dir,'a.db'),dir),at=(name,down)=>async(url,w)=>url.includes('/user/repos')?Response.json([{id:5,name,pushed_at:new Date().toISOString()}]):url.endsWith('/repos/Somebody/oak')?down?new Response('',{status:500}):Response.json({id:5,full_name:'Somebody/'+name,pushed_at:'2026-12-28T01:00:00Z',default_branch:'main'}):world({})(url,w);
   const read=async(...x)=>{db.saveFeed(await readAll(db.projects(),db.feed(),'t',o,at(...x)));db.addNew();return db.projects().filter(x=>/^(oak|elm|ash)$/.test(x.repo)).map(x=>x.repo)};
   db.auto({on:true});await read('oak');await read('oak');assert.deepEqual(await read('elm',true),['oak']);assert(!view(db,false).others.includes('elm'));assert.equal(db.project({name:'Elm',kind:'Apps',repo:'elm'}),409,'not by hand either');db.project({id:db.projects().find(x=>x.repo==='oak').id,removed:true});assert.deepEqual(await read('ash'),[]);db.close();fs.rmSync(dir,{recursive:true})
  }
  // On the page: work of a project that is off stream, was never fully read, or was taken off the page, and what is hidden by hand there.
  {
   const dir=fs.mkdtempSync(path.join(os.tmpdir(),'sp-two-')),db=openStore(path.join(dir,'a.db'),dir),ids={};for(const x of [p,q]){db.project({name:x.name,kind:x.kind,repo:x.repo});ids[x.repo]=db.projects().find(y=>y.repo===x.repo).id;db.project({id:ids[x.repo],stream:true})}
   const read=async x=>db.saveFeed(await readAll(db.projects(),db.feed(),'t',o,world(x))),air=()=>JSON.stringify(view(db,true)),job=t=>view(db,false).projects.flatMap(x=>[...(x.board?.jobs||[]),...(x.bench?.jobs||[])]).find(x=>x.title===t);
   const both=(down,more={})=>({kit:{issues:[{state:'open',number:12,title:'Twin'}],pulls:[pull(21,'Helper','')],down,...more},den:{pulls:[pull(5,'Work','Part of Somebody/kit#12'),pull(6,'Later','After #5'),pull(7,'Boats','')]}});
   await read(both(['/issues?state=closed']));assert(!/"Work"|"Later"/.test(air())&&air().includes('Boats'),'not fully read');await read(both());assert(/"Work".*"Later"/.test(air()));
   db.project({id:ids.kit,stream:false});assert(!/"Work"|"Later"/.test(air())&&air().includes('Boats'),'off stream');db.project({id:ids.kit,stream:true});assert(air().includes('"Later"'));
   // The eye on a board job hides all that its row names, in any column, and showing it brings all of it back.
   const boarded=both([],{board:page('| The map | working | Finish #12 | | |')});await read(boarded);assert(air().includes('"Work"'));db.hide({id:job('The map').id,hidden:true});assert(!/The map|"Work"|"Later"/.test(air())&&air().includes('Boats'));
   await read(boarded);assert(!air().includes('"Work"'));db.hide({id:job('The map').id,hidden:false});assert(/The map/.test(air())&&air().includes('"Work"'));
   // A secret word that keeps a project off stream keeps what names its work off too.
   await read(both());db.words({words:['kit']});assert(!/"Work"|"Later"/.test(air())&&air().includes('Boats'));db.words({words:[]});assert(air().includes('"Later"'));
   // Secret words with a full stop or an apostrophe in them, also where a line was cut in two.
   await read({kit:{saved:'2026-12-29T01:00:00Z',board:page('').replace('None','- [ ] Should Mr. Black die?\n- [ ] More boats?'),readme:'# Kit\n\nHello.\n\n## Features\n- Follow the trail of Mr. Black through the town at night\n- The Queen\'s gate at night\n- Sail away at dawn\n'},den:{}});
   assert(/Black/.test(air()));db.words({words:['Mr. Black','Queen’s gate']});assert(!/Mr\.|Black|Queen/.test(air())&&/More boats/.test(air())&&/Sail/.test(air()));db.words({words:[]});await read(both());
   // "Show on stream" always works, for a pull request and for a job, also when what hid it is gone or still there. What is hidden after that counts again.
   const asks=x=>both([],{board:page('| The map #12 | working | | | |').replace('None',x)}),pr=t=>view(db,false).projects.flatMap(x=>x.pulls).find(x=>x.title===t);
   await read(asks('- [ ] Approve #12?'));const ask=()=>view(db,false).projects.flatMap(x=>x.board?.asks||[])[0];db.hide({id:ask().id,hidden:true});assert(!/The map|"Work"|"Later"/.test(air()));assert(job('The map').hidden&&pr('Work').hidden,'the owner sees that they are off');
   await read(asks('None'));assert(!/The map|"Work"/.test(air()));db.hide({id:pr('Work').id,hidden:false});assert(/"Work"/.test(air())&&/"Later"/.test(air())&&!/The map/.test(air()));
   await read(asks('None'));assert(air().includes('"Work"')&&!pr('Work').hidden,'and stays');db.hide({id:job('The map').id,hidden:false});assert(air().includes('The map'));
   await read(asks('- [ ] Finish #12?'));assert(air().includes('"Work"'));db.hide({id:ask().id,hidden:true});assert(!/The map|"Work"|"Later"/.test(air()));db.hide({id:job('The map').id,hidden:false});db.hide({id:pr('Work').id,hidden:false});assert(/The map/.test(air())&&/"Work"/.test(air())&&!air().includes('Finish'));
   db.hide({id:ask().id,hidden:false});await read(boarded);
   // Everything hidden has a way back, also when none of it is open anymore: the question left, its issue and its pull request are finished.
   const left=()=>view(db,false).left,end=(asks,done)=>({kit:{board:page(done?'':'| Sails (#12) | working | | | |',done).replace('Go\n','Finish the sails (#12)\n\n- [ ] Hoist them (#12)\n').replace('None',asks),issues:done?[]:[{state:'open',number:12,title:'Sails'}]},den:{}});
   const sails='| 2026-12-28 | Sails (#12) | main |';for(const x of left())assert.equal(db.hide({id:x.id,hidden:false,left:true}),200);await read(end('- [ ] Red sails (#12)?'));assert(/Finish the sails.*Hoist them/.test(air()));assert.deepEqual(left(),[]);db.hide({id:ask().id,hidden:true});assert(!/ails|Hoist/.test(air()));assert.deepEqual(left(),[],'its own eye does it');
   await read(end('None',sails));await read(end('None',sails));assert(!/ails|Hoist/.test(air()));assert.deepEqual(left().map(x=>[x.title,x.from]),[['Red sails?',view(db,false).projects.find(x=>x.id===ids.kit).name]]);assert(!('left' in view(db,true)));
   assert.equal(db.hide({id:left()[0].id,hidden:false,left:true}),200);assert.deepEqual(left(),[]);assert(/Finish the sails/.test(air())&&/Hoist them/.test(air())&&/"Sails"/.test(air()));
   // A commit has no number, so while something is hidden there nobody knows if it's that. With the hidden thing let go, it's back.
   const work=x=>({kit:{board:page('').replace('None',x),commits:['Fix fence']},den:{}}),fence=()=>/Fix fence/.test(air());await read(both([],{saved:'2026-12-29T02:00:00Z',commits:['Fix fence']}));assert(fence());
   await read(work('- [ ] Who falls?'));db.hide({id:ask().id,hidden:true});assert(!fence());await read(work('None'));assert(!fence());db.hide({id:left()[0].id,hidden:false,left:true});assert(fence());
   // Finished work without a number: under the name of a hidden issue, or under any new name when its job is gone.
   const scene=(jobs,done='',more={})=>({kit:{board:page(jobs,done),issues:[{state:'open',number:3,title:'The queen dies'}],...more},den:{}}),big='| Big scene (#3) | working | | | |';
   for(const [name,seen] of [['The queen dies',false],['The queen dies in the hall',false]]){await read(scene(big));db.hide({id:job('Big scene').id,hidden:true});await read(scene('',`| 2026-12-28 | ${name} | main 1a2b3c4d |`));await read(scene('',`| 2026-12-28 | ${name} | main 1a2b3c4d |`));assert.equal(/queen/i.test(air()),seen,name);assert(left().length);for(const x of left())db.hide({id:x.id,hidden:false,left:true});assert(/queen/i.test(air()),'and back')}
   db.hide({id:view(db,false).projects[0].id,hidden:false});await read(boarded);
   // Hidden by hand, then its project goes: what names it stays off, also after more readings, a restart, and when the project comes back.
   db.hide({id:job('The map').id,hidden:true});db.project({id:ids.kit,removed:true});assert(!/"Work"|"Later"/.test(air())&&air().includes('Boats'));await read(both());assert(!air().includes('"Work"'));db.close();
   const again=openStore(path.join(dir,'a.db'),dir),now=()=>JSON.stringify(view(again,true));assert(!now().includes('"Work"'));again.project({name:'Kit',kind:'Apps',repo:'kit'});const back=again.projects().find(x=>x.repo==='kit').id;again.project({id:back,stream:true});
   again.saveFeed(await readAll(again.projects(),again.feed(),'t',o,world(both())));assert(!/"Work"|"Twin"/.test(now())&&now().includes('Helper'));again.close();fs.rmSync(dir,{recursive:true})
  }
  // A project with a new name on GitHub, that others name by either one.
  for(const x of ['kit','kit-two'])assert(is((await go({kit:{full:'Somebody/Kit-Two',issues:[{state:'open',number:12,title:'Twin (private)'}]},den:{pulls:[pull(5,'Work','Part of Somebody/'+x+'#12')]}})).projects.den.pulls[0].title),x);
  // Every way to write that a pull request belongs to something.
  for(const x of ['Closes **#12**','Closes:\n- #12','Closes: #12','**Fixes** [#12](../issues/12)','Resolves\n\n* GH-12','Closes #7, #12','See #12'])
   assert(is((await go({kit:{issues:[{state:'open',number:12,title:'Twin (private)'}],pulls:[pull(5,'Work',x)]},den:{}})).projects.kit.pulls[0].title),x);
  // A mark on the board counts at once, also when the issues after the first hundred don't come, and at the reading after that.
  const many=Array.from({length:150},(_,i)=>({state:'open',number:1000+i,title:'Filler '+i})),mark=(on,last)=>({kit:{board:page(`| The map #12${on?' (private)':''} | working | go on | | |`),issues:many,pulls:[pull(5,'Work','Closes #12')],last},den:{}}),part=await go(mark(false),mark(true,1));
  assert.deepEqual([part.projects.kit.whole,is(part.projects.kit.pulls[0].title),is(part.projects.kit.safe.pulls[0].title),part.projects.kit.safe.board.jobs[0].secret],[false,true,true,true]);
  assert(is((await go(mark(false),mark(true,1),mark(false))).projects.kit.pulls[0].title),'and it stays');
  // The next step of a job names it too.
  const step=(await go({kit:{board:page('| The map | working | show it in #12 | | |'),issues:[{state:'open',number:12,title:'Twin (private)'}]},den:{}})).projects.kit;assert(step.board.jobs[0].secret);
  // A release that is private stays so where it's told under "What's new".
  for(const x of [{name:'The twin (private)',tag_name:'v2'},{name:'2',tag_name:'v2-twin(private)'}]){const d=(await go({kit:{releases:[{...x,published_at:'2026-12-28T01:00:00Z',body:''}]},den:{}})).projects.kit;assert(d.news.every(n=>is(n[0])),'news');assert(d.releases.every(r=>is(r.name+r.tag)))}
  // The first sentence of the README stands in for a description that is only an address, with the numbers it names.
  const intro=(await go({kit:{said:'https://kit.example.com',readme:'# Kit\n\nFind the twin in #12. More here.\n',issues:[{state:'open',number:12,title:'Twin (private)'}]},den:{}})).projects.kit;assert(is(intro.about.line)&&is(intro.about.intro));
  // The description changes without a push.
  const line=(said,down)=>({kit:{said,down},den:{}});assert.equal((await go(line('A boat.'),line('A ship.'))).projects.kit.about.line,'A ship.');assert(is((await go(line('The twin.'),line('The twin. (private)'))).projects.kit.about.line));
  assert(!/twin/i.test((await go(line('The twin.'),line('The twin. (private)',['/issues?state=closed']))).projects.kit.safe.about.line));
  // First the project doesn't answer, then only its closed issues don't: viewers keep what they had.
  const open=down=>({kit:{issues:[{state:'open',number:3,title:'Boats'}],down},den:{}}),kept=(await go(open(),open(['']),open(['/issues?state=closed']))).projects.kit;assert.deepEqual([kept.whole,kept.safe.todo.map(x=>x.title)],[false,['Boats']]);
  // On the page: a project that comes by itself has no line of the owner's, and one that was saved so before loses it.
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'sp-line-')),db=openStore(path.join(dir,'a.db'),dir),found=[{repo:'kit',line:'The twin.',saved:new Date().toISOString()},{repo:'den',line:'Welcome',saved:new Date().toISOString()}];
  db.saveFeed({projects:{},found,owner:'Somebody'});db.auto({on:true});const mine=()=>db.projects().find(x=>x.repo==='kit'),id=mine().id;assert(!mine().line);
  // The owner's own line is never touched, however much it looks like GitHub's. One that an older version saved by itself is only shown to the owner.
  db.project({id,line:'The twin!',stream:true});db.addNew();assert.equal(mine().line,'The twin!');assert(JSON.stringify(view(db,true)).includes('The twin!'));
  {const id=db.projects().find(x=>x.repo==='den').id;db.project({id,stream:true});const s=db.settings();s.projects[id].line='Queen dies in #12';delete s.projects[id].typed;db.saveSettings(s);db.addNew();assert(!JSON.stringify(view(db,true)).includes('Queen'));const me=view(db,false).projects.find(x=>x.id===id);assert.deepEqual([me.ownLine,me.oldLine],['','Queen dies in #12']);db.project({id,name:'Kit'});assert(!JSON.stringify(view(db,true)).includes('Queen'));db.project({id,line:'Queen dies in #12'});assert(JSON.stringify(view(db,true)).includes('Queen'))}
  db.project({id,line:''});
  const live=async(...x)=>{const f=await go(...x);db.saveFeed({...f,found,projects:{[id]:f.projects.kit}});return JSON.stringify(view(db,true))};assert((await live(line('The twin.'))).includes('The twin'));assert(!(await live(line('The twin.'),line('The twin. (private)'))).includes('The twin'));
  db.close();fs.rmSync(dir,{recursive:true})
 }
 // An app that has a board keeps the rest of its page: changelog, pictures, icon and what it does. A game has its own pages for that.
 {
  const boarded=async(url,o)=>url.includes('/issues?state=open')||url.endsWith('/issues/7')?(x=>Response.json(url.endsWith('/7')?x:[x]))({state:'open',title:'BOARD | kit',number:7,body:board}):url.includes('/git/trees/')?Response.json({tree:[...files,F('CHANGELOG.md',900)]}):url.endsWith('/contents/CHANGELOG.md')?new Response('# Changelog\n\n## 1.1.0\n- Share a list'):gh(url,o),o={zone:'UTC',owner:'Somebody',savePicture(){}};
  const read=async kind=>{const q={...p,kind};let f=await readAll([q],got,'t',o,boarded);f=await readAll([q],f,'t',o,boarded);return f.projects.kit},app=await read('Apps'),game=await read('Games');
  assert(app.board&&game.board);assert.deepEqual([app.news[0][0],app.pictures.length,!!app.icon,app.about.points.length],['Share a list',2,true,3]);assert.deepEqual(game.news,[]);
 }
 // A milestone that is closed, and a release that comes, without a push.
 {
  const plan=n=>async(url,o)=>url.includes('/milestones?')?Response.json([{number:1,title:'First trip',description:'',state:n?'closed':'open'}]):n&&url.includes('/releases?')?Response.json([{name:'Kit 2.0',tag_name:'v2.0',published_at:'2026-12-28T01:00:00Z',body:'- Draws maps'}]):gh(url,o);
  const o={zone:'UTC',owner:'Somebody',savePicture(){}},was=await readAll([p],{projects:{}},'t',o,plan(0)),now=(await readAll([p],was,'t',o,plan(1))).projects.kit;
  assert.deepEqual([was.projects.kit.milestones[0].done,now.milestones[0].done,now.releases[0].tag,now.news[0][0]],[false,true,'v2.0','Draws maps']);
 }
 // Pictures from one place: each belongs to the project with the longest name that fits, and one that doesn't come keeps the old one.
 {
  const list=['kit-1.png','kit-2.png','kit-pro-1.png','kit-list-home.png'].map((name,i)=>({type:'file',name,size:20,sha:String(i+1).repeat(40)})),pro={id:'pro',name:'Kit Pro',kind:'Apps',repo:'kit-pro'};let bad='';
  const shop=async(url,o)=>url.endsWith('/site/contents/images')?Response.json(list):url.includes('/site/contents/images/')?bad&&url.endsWith(bad)?new Response('',{status:500}):new Response(png):url.includes('/user/repos')?Response.json([{name:'kit-list'}]):gh(url,o);
  const o={zone:'UTC',owner:'Somebody',savePicture(){},gallery:{repo:'site'}},a=await readAll([p,pro],{projects:{}},'t',o,shop);
  assert.deepEqual([a.projects.kit.gallery,a.projects.pro.gallery],[['kit-111111111111.png','kit-222222222222.png'],['pro-333333333333.png']],'never a picture of another project');
  const alone=await readAll([p],{projects:{}},'t',o,async(u,x)=>u.includes('/user/repos')?Response.json([]):shop(u,x));assert.equal(alone.projects.kit.gallery.length,4,'nobody else has them yet');
  // Now the others are here too, their picture is a new one, and one of ours doesn't come.
  list[0].sha='9'.repeat(40);list[2].sha='8'.repeat(40);bad='kit-1.png';
  for(const f of [a,alone])assert.deepEqual((await readAll([p,pro],f,'t',o,shop)).projects.kit.gallery,['kit-111111111111.png','kit-222222222222.png']);
  const none=await readAll([p,pro],alone,'t',o,async(u,x)=>u.endsWith('/site/contents/images')?new Response('',{status:500}):shop(u,x));assert.deepEqual(none.projects.kit.gallery,['kit-111111111111.png','kit-222222222222.png'],'also when the list of files does not come');
 }
 // An issue or a draft that was marked private stays private under a new name, and so do the pull requests that belong to it.
 {
  const name=(a,b)=>async(url,o)=>url.includes('/issues?state=open')?Response.json([{state:'open',title:a,number:4}]):url.includes('/pulls?state=open')?Response.json([{number:5,title:b,draft:true,created_at:'2026-12-20T01:00:00Z'},{number:6,title:'Work',body:'Closes #4',created_at:'2026-12-20T01:00:00Z'}]):gh(url,o),o={zone:'UTC',owner:'Somebody'};
  const now=(await readAll([p],await readAll([p],{projects:{}},'t',o,name('Twin (private)','Ending (private)')),'t',o,name('Brother','Last page'))).projects.kit;
  assert.deepEqual([now.todo[0].title,now.drafts[0].title,now.pulls[0].title],['Brother (private)','Last page (private)','Work (private)']);
 }
 // Distinguish game and app manifests even before there is a board.
 const team=async extra=>(await readAll([p],{projects:{}},'t',{zone:'UTC',owner:'Somebody'},(url,o)=>url.endsWith('/.team/manifest.json')?Response.json({version:'1.12.0',...extra}):gh(url,o))).projects.kit.gameTeam;
 assert(await team({}));assert(!await team({app_files:[]}));
 // On the page, and on stream without the private lines.
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'sp-kit-')),db=openStore(path.join(dir,'a.db'),dir);
 db.saveFeed(got);assert.equal(db.auto({on:'x'}),400);assert.equal(db.auto({on:true}),200);let all=view(db,false).projects;const fresh=all.find(x=>x.repo==='Somebody/fresh-idea');assert(fresh&&!fresh.stream,'a new project comes by itself, hidden on stream');
 assert(!JSON.stringify(view(db,true)).includes('fresh'));assert.equal(db.project({id:fresh.id,removed:true}),200);db.addNew();assert(!view(db,false).projects.some(x=>x.repo==='Somebody/fresh-idea'),'and never again after it was taken off');
 const at=db.projects().find(x=>x.repo==='kit').id,secret=structuredClone(k);secret.todo.push({title:'The twist (private)',issue:44});secret.drafts.push({number:45,title:'Ending (spoiler)',refs:[]});secret.setup={version:'1.0.0',team:{Answers:'short'}};
 db.saveFeed({...got,projects:{[at]:secret}});assert.equal(db.project({id:at,stream:true}),200);
 const mine=view(db,false).projects.find(x=>x.id===at),air=JSON.stringify(view(db,true));assert.deepEqual(mine.bench.jobs.map(x=>x.state),['open','open','sent','hold','hold']);assert(air.includes('Add a map'));for(const x of ['twist','Ending','"setup"','"home"','"repo"'])assert(!air.includes(x),'on stream: '+x);
 // Hidden without a board: an issue under a new name, the pull request that belongs to it, and the finished work it becomes. And shown again.
 {
  const x=structuredClone(k),put=()=>db.saveFeed({...got,projects:{[at]:x}}),live=()=>JSON.stringify(view(db,true)),find=t=>view(db,false).projects.find(p=>p.id===at).bench.jobs.find(j=>j.title===t);
  x.todo=[{title:'First name',issue:70}];x.pulls=[];x.drafts=[];put();assert(live().includes('First name'));assert.equal(db.hide({id:find('First name').id,hidden:true}),200);
  x.todo=[{title:'Second name',issue:70}];x.pulls=[{number:71,title:'Work for it',refs:[70],since:'2026-12-20T01:00:00Z'}];put();assert(!/First name|Second name|Work for it/.test(live()));
  x.history.unshift(['Second name, done','2026-12-27',70]);put();assert(!live().includes('Second name'));assert(!live().includes('Loose commit'));x.changes=[['Loose commit','2026-12-27T01:00:00Z',null,[]]];put();assert(!live().includes('Loose commit'));assert.equal(db.hide({id:find('Second name').id,hidden:false}),200);assert(live().includes('Second name'));assert(live().includes('Loose commit'),'shown again, nothing of it stays behind');
  // A secret word in the tag of a release. And saved jobs stay when GitHub can't answer.
  x.releases=[{name:'Newest',tag:'v1-kraken',when:'2026-12-21T01:00:00Z'}];x.ok=false;put();db.words({words:['kraken']});assert(!live().includes('kraken'));assert(find('Second name'));db.words({words:[]});db.saveFeed({...got,projects:{[at]:secret}});
 }
 // The owner's own pictures and choices.
 assert.equal(db.picture({id:at,data:Buffer.from('<svg/>').toString('base64')}),400);assert.equal(db.picture({id:'nobody',data:png.toString('base64')}),400);assert.equal(db.picture({id:at,data:png.toString('base64')}),200);
 for(const n of k.pictures)fs.writeFileSync(path.join(dir,n),png);let one=view(db,false).projects.find(x=>x.id===at);assert(/^\/pictures\/own-/.test(one.pics[0]));assert.equal(one.pics.length,3);
 assert.equal(db.project({id:at,first:k.pictures[1]}),200);assert.equal(db.project({id:at,off:k.pictures[0]}),200);one=view(db,false).projects.find(x=>x.id===at);assert.equal(one.pics[0],'/pictures/'+k.pictures[1]);assert(!one.pics.includes('/pictures/'+k.pictures[0]));
 assert.equal(db.project({id:at,first:k.pictures[0]}),200);assert.equal(view(db,false).projects.find(x=>x.id===at).pics[0],'/pictures/'+k.pictures[0],'a hidden picture shows again as the cover');assert.equal(db.project({id:at,first:k.pictures[1]}),200);
 assert.equal(db.project({id:at,find:false}),200);assert.equal(view(db,false).projects.find(x=>x.id===at).pics.length,1);assert.equal(db.project({id:at,off:'../x.png'}),400);
 db.close();fs.rmSync(dir,{recursive:true})
}
console.log('Passed: projects without a board, pictures, new projects by themselves');

// Signed in with Cloudflare Access: only a note with the right signature, address and date counts.
{
 const {publicKey,privateKey}=generateKeyPairSync('rsa',{modulusLength:2048}),aud='a'.repeat(64),iss='https://my-team.cloudflareaccess.com',B=x=>Buffer.from(JSON.stringify(x)).toString('base64url'),later=Math.floor(Date.now()/1000)+600;
 const note=(x={},head={},key=privateKey)=>{const t=B({alg:'RS256',kid:'k',...head})+'.'+B({iss,aud:[aud],exp:later,email:'Owner@example.com',...x});return t+'.'+sign('RSA-SHA256',Buffer.from(t),key).toString('base64url')};
 const check=accessCheck({team:'my-team',aud},async u=>{assert.equal(u,iss+'/cdn-cgi/access/certs');return Response.json({keys:[{...publicKey.export({format:'jwk'}),kid:'k'}]})});
 assert.equal(await check(note()),'owner@example.com');
 for(const x of [undefined,'','a.b.c',note({exp:1}),note({iss:'https://other.cloudflareaccess.com'}),note({aud:['b'.repeat(64)]}),note({email:undefined}),note({},{alg:'none'}),note({},{alg:'HS256'}),note({},{kid:'z'}),note({},{},generateKeyPairSync('rsa',{modulusLength:2048}).privateKey),note()+'.x'])assert.equal(await check(x),undefined);
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'sp-access-')),db=openStore(path.join(dir,'a.db'),dir),server=createServer(handler({db,dir,owner:'owner@example.com',url:'https://save.example.com',viewers:['friend@example.com'],access:{team:'my-team',aud,check}}));
 try{
  await new Promise(ok=>server.listen(0,'127.0.0.1',ok));const get=async(p,h)=>fetch(`http://127.0.0.1:${server.address().port}${p}`,{headers:h});
  assert.equal((await get('/',{'Cf-Access-Jwt-Assertion':note()})).status,200);assert.equal((await get('/',{'Tailscale-User-Login':'owner@example.com'})).status,403,'the other sign-in no longer counts');assert.equal((await get('/',{'Cf-Access-Authenticated-User-Email':'owner@example.com'})).status,403);
  assert.equal((await (await get('/api/state',{'Cf-Access-Jwt-Assertion':note({email:'friend@example.com'})})).json()).stream,true);assert.equal((await get('/api/state',{'Cf-Access-Jwt-Assertion':note({email:'who@example.com'})})).status,403);
  const app=await (await get('/app.webmanifest',{'Cf-Access-Jwt-Assertion':note()})).json();assert.equal(app.display,'standalone');for(const x of app.icons)assert.equal((await get(x.src,{'Cf-Access-Jwt-Assertion':note()})).headers.get('content-type'),'image/png')
 }finally{server.close();db.close();fs.rmSync(dir,{recursive:true})}
}
// The program on your own PC: its icons, made in a throwaway folder on whatever system this runs on.
{
 const into=fs.mkdtempSync(path.join(os.tmpdir(),'sp desk ')),run=x=>spawnSync(process.execPath,['--no-warnings',new URL('./desktop.mjs',import.meta.url).pathname.replace(/^\/([A-Za-z]:)/,'$1').replaceAll('%20',' '),x,'--into',into],{encoding:'utf8',timeout:60000}),found=()=>fs.readdirSync(into,{recursive:true}).filter(x=>/\.(lnk|desktop|plist)$|run$/.test(x)).length;
 const made=run('--install');assert.equal(made.status,0,made.stdout+made.stderr);assert.equal(found(),process.platform==='linux'?2:3);const gone=run('--remove');assert.equal(gone.status,0,gone.stderr);assert(found()<3-(process.platform==='linux'));
 // A Mac's program has our picture, and leaves nothing behind.
 process.env.SP_SYSTEM='darwin';try{const app=path.join(into,'Save Point.app');assert.equal(run('--install').status,0);const icon=fs.readFileSync(path.join(app,'Contents','Resources','icon.icns'));assert.equal(icon.toString('latin1',0,4),'icns');assert.equal(icon.readUInt32BE(4),icon.length);assert.equal(run('--remove').status,0);assert(!fs.existsSync(app))}finally{delete process.env.SP_SYSTEM}
 // It opens in the browser you chose yourself. One that can't show a page in a window of its own gets a normal tab.
 const opens=()=>{const r=run('--browser');assert.equal(r.status,0,r.stderr);return JSON.parse(r.stdout)};assert(opens().flat().some(x=>x.endsWith('http://127.0.0.1:48172')));
 if(process.platform!=='win32'){
  const fake=(name,text)=>fs.writeFileSync(path.join(into,name),'#!/bin/sh\ncat <<\'X\'\n'+text+'\nX\n',{mode:0o755}),was=process.env.PATH,page='http://127.0.0.1:48172';process.env.PATH=into+path.delimiter+was;
  try{
   process.env.SP_SYSTEM='linux';fake('brave-browser','');for(const [name,want] of [['brave-browser',['brave-browser',['--app='+page]]],['firefox',['xdg-open',[page]]]]){fake('xdg-settings',name+'.desktop');assert.deepEqual(opens(),want)}
   process.env.SP_SYSTEM='darwin';fake('defaults','({\n LSHandlerPreferredVersions = {\n LSHandlerRoleAll = "-";\n };\n LSHandlerRoleAll = "com.google.chrome";\n LSHandlerURLScheme = mailto;\n},{\n LSHandlerPreferredVersions = {\n LSHandlerRoleAll = "-";\n };\n LSHandlerRoleAll = "com.brave.browser";\n LSHandlerURLScheme = https;\n})');assert.deepEqual(opens(),['open',['-nb','com.brave.browser','--args','--app='+page]]);
   process.env.SP_SYSTEM='win32';const exe=path.join(into,'My Apps','brave.exe');fs.mkdirSync(path.dirname(exe));fs.writeFileSync(exe,'');fake('reg.exe','    ProgId    REG_SZ    BraveHTML\n    (Default)    REG_SZ    "'+exe+'" --single-argument %1');assert.deepEqual(opens(),[exe,['--app='+page]]);fs.rmSync(exe);assert.deepEqual(opens(),['explorer.exe',[page]])
  }finally{process.env.PATH=was;delete process.env.SP_SYSTEM}
 }
 fs.rmSync(into,{recursive:true})
}
// A commit or a number that is taken out of a note leaves no loose "at" or "to" behind. Words that were there by themselves stay.
{
 const b=parseBoard(board.replace('| Sound | Parked at aa2834f2 | - |','| Sound | In play at aa2834f2. | #12 to #14 |').replace('| Map | #4. On C:/Unreal/x | - |','| Map | Signing in | Log in |')),of=t=>b.jobs.find(j=>j.title===t).assignment;
 assert.deepEqual([of('Sound').status,of('Sound').next,of('Map').status,of('Map').next],['In play','','Signing in','Log in'])
}
console.log('Passed: Cloudflare sign-in, and the icons of the program');

const notes=fs.mkdtempSync(path.join(os.tmpdir(),'sp-notes-')),N=(f,x)=>{fs.mkdirSync(path.dirname(path.join(notes,f)),{recursive:true});fs.writeFileSync(path.join(notes,f),x)};
N('Notes/My Game/Scenes.md','---\ntags: x\n---\n# Scenes\n\n## 01 · The gate');N('Notes/My Game/Board.md','');N('.drift/key.md','no');N('Notes/key.txt','no');fs.writeFileSync(path.join(own,'outside.md'),'no');try{fs.symlinkSync(path.join(own,'outside.md'),path.join(notes,'Notes','way-out.md'))}catch{}
N('Notes/My Game/Board.md.excalidraw',JSON.stringify({elements:[{type:'frame',id:'f2',name:'02  Barn',x:500,y:0,width:400,height:300},{type:'frame',id:'f1',name:'01  The gate',x:0,y:900,width:400,height:300},{type:'image',id:'i',x:0,y:900,width:200,height:100,fileId:'pic',frameId:'f1'},{type:'text',id:'t',x:0,y:0,text:'gone',isDeleted:true}],files:{pic:{dataURL:'data:image/png;base64,'+Buffer.from('png').toString('base64')},bad:{dataURL:'data:text/html;base64,PHNjcmlwdD4='}}}));
const pageUrl=x=>'drift://open?page='+encodeURIComponent(x),boardFile=locate(notes,pageUrl('Notes/My Game/Board.md'));
for(const x of ['../outside.md','Notes/../../x.md','/etc/passwd','.drift/key.md','Notes/key.txt','Notes/way-out.md','C:/x.md','Notes/My Game'])assert.equal(locate(notes,pageUrl(x)),null,x);
assert.equal(locate('',pageUrl('Notes/My Game/Board.md')),null);assert(locate(notes,'obsidian://open?vault=v&file=Notes%2FMy%20Game%2FScenes'));assert.equal(locate(notes,'https://x.y/Notes/My%20Game/Board.md'),null);
assert(boardFile);const bd=readPage(boardFile);assert.deepEqual(bd.board.frames.map(f=>f.id),['f1','f2'],'frames go by number');assert.equal(bd.board.elements.length,1);assert.deepEqual(frameArt(boardFile),[['01  The gate','pic']]);
assert.equal(readPicture(boardFile,'pic').type,'image/png');assert.equal(readPicture(boardFile,'bad'),null);assert.equal(readPicture(boardFile,'__proto__'),null);
console.log('Passed: pages and boards from the notes folder, and nothing else');

// The page loads its scripts beside each other. One name used twice stops the last one from starting.
new vm.Script(['factory.js','sounds.js','app.js','present.js'].map(x=>fs.readFileSync(new URL('./'+x,import.meta.url),'utf8')).join('\n'));
// Home uses the current view only. Filtering must keep answers and links with their own question.
{
 const project=id=>({id,name:id,kind:'Games',pics:[],pulls:[],days:[],changes:[],history:[],repo:'team/'+id,issue:9,
  board:{asks:[{id,title:'Choose '+id,options:['Yes','No'],waiting:'Waiting for the owner'}]}});
 const state={projects:[project('oak'),project('elm')],zone:'UTC',answers:{}};
 const ui=vm.createContext({state,document:{addEventListener(){}},addEventListener(){},location:{search:''},URLSearchParams,
  matchMedia:()=>({matches:true}),setInterval(){},AbortSignal,fetch:()=>new Promise(()=>{})});
 vm.runInContext(fs.readFileSync(new URL('./factory.js',import.meta.url),'utf8'),ui);
 for(const x of ['sounds.js','app.js'])vm.runInContext(fs.readFileSync(new URL('./'+x,import.meta.url),'utf8'),ui);
 const factory=vm.runInContext('Factory',ui);
 const dialog={open:false,showModal(){this.open=true},close(){this.open=false},replaceChildren(){},querySelector(tag){return this[tag]??={getAttribute(k){return this[k]}}}};
 ui.document.querySelector=()=>dialog;
 ui.feed={...project('live'),media:[{src:'one',time:1,model:true},{src:'two',time:2}],board:{jobs:[{state:'open',title:'Carve'}]}};
 const play=()=>vm.runInContext("playUpdates(true)",ui);
 vm.runInContext("S={stream:true,projects:[feed],zone:'UTC'};at=feed.id",ui);
 play();assert.equal(dialog.img.src,'one');assert.equal(dialog.h2.textContent,'Carve');
 ui.feed.agents=7;play();assert.equal(dialog.img.src,'two');assert.match(dialog.span.textContent,/7 active subagents/);
 delete ui.feed.agents;play();assert.doesNotMatch(dialog.span.textContent,/subagent/);
 ui.feed.media.unshift({src:'new',time:3});play();assert.equal(dialog.img.src,'new');
 ui.feed.media=[];play();assert(!dialog.open);
 delete ui.document.querySelector;
 const jobs=Array.from({length:14},(_,id)=>({id,title:'Build '+id,state:id<8?'open':id===13?'hold':'sent',
  assignment:{worker:'Private lead'},chat:'https://example.org/private'}));
 const game={...project('ash'),board:{jobs}};
 const lineup=[game,{...project('pine'),bench:{jobs},board:null},{...game,kind:'Apps'},
  {...game,board:{paused:true,jobs}},{...game,board:{jobs:[jobs[13]]}}];
 const queue=factory.assignments(lineup);
 assert.equal(queue.length,43,'include every game job once, even for a shared thread');
 assert.equal(queue.filter(w=>w.state==='open').length,16);
 assert.equal(queue[8].p.id,'pine');
 assert.equal(queue[16].state,'sent');
 assert.equal(queue.filter(w=>w.state==='hold').length,17,'paused work is on hold');
 assert.notEqual(queue[0].key,queue[8].key,'same job ID on different games');
 const team=factory.desks(queue,queue[28]);
 assert.equal(team.length,10);
 assert.equal(team[9],queue[28],'select queued work without changing floors');
 assert.equal(team[0],queue[0]);
 const longList=Array.from({length:171},(_,key)=>({key})),tour={};
 let spotlight=longList[0];
 for(let round=0;round<163;round++){
  for(let seat=0;seat<10;seat++){
   assert.equal(spotlight.key,seat===9?9+round%162:seat);
   spotlight=factory.nextDesk(longList,spotlight,tour)
  }
 }
 assert.equal(factory.nextDesk(team,team[9],{}),team[0]);
 assert.equal(factory.nextDesk(team.slice(0,2),team[1],{}),team[0]);
 assert.equal(factory.assignments([]).length,0);
 for(const kind of ['Apps','Games']){
  const tile=ui.face({kind,titleArt:'/art/mark.png',c:'#ffccee'},true);
  assert.match(tile,kind==='Games'?/class="title-art"/:/class="icon"/);
 }
 assert.equal(ui.tagline({name:'Ash',line:'Ash | The long road'}),'The long road');
 assert.equal(ui.tagline({name:'Ash',line:'Ash turns a PC into a console'}),'Ash turns a PC into a console');
 // The picture wall has no hole in it: a big one with four beside it, then pairs.
 for(let n=5;n<13;n++){
  const shown=ui.wall({name:'Ash',pics:Array.from({length:n},(_,i)=>'/p'+i)}).match(/data-big/g).length;
  assert(shown>=n-1&&(shown-5)%2===0,n+' pictures')
 }
// A game's page: what stands where in words, whose turn it is, and nothing of that on stream.
 {
  const job=(title,state,status,next,issue)=>({id:title,title,state,issue,chat:'https://app.t3.codes/threads/a/b',assignment:{worker:'Lead',status,next}});
  const ash={...project('ash'),line:'',saved:new Date().toISOString(),media:[],news:[],releases:[],problems:{},links:[],milestones:[{title:'001-009',can:'A walk in the park',done:false},{title:'Camp',can:'Sleep',done:false}],
   told:[{question:'Old barn?',answer:'Drop it',at:'2026-12-20T10:00:00Z',copied:false}],board:{...project('ash').board,focus:'a good barn',steps:[],jobs:[job('Cloth','open','In play','Boots',4),job('Hat','open','Second try','Owner picks a hat',5),...Array.from({length:12},(_,i)=>job('Built '+i,'sent','Play','Stairs '+i,i+20))]}};
  const page=(x,more='')=>{ui.one=x;return vm.runInContext(more+"S={zone:'UTC',answers:{},projects:[one]};open={};drafts={};"+more+'project(one)',ui)};
  const own=page(ash);
  assert.match(own,/Second try/);assert.match(own,/Next, needs you<\/small>Owner picks a hat/);assert(own.indexOf('>Hat<')<own.indexOf('>Cloth<'),'your turn comes first');
  assert.match(own,/Look at: Stairs 3/);assert.match(own,/12 is a long list/);assert.match(own,/Show all 12/);assert.match(own,/Your earlier answers/);assert.doesNotMatch(own,/Old barn/);assert.match(vm.runInContext("open['fold told ash']=true;project(one)",ui),/Old barn\?[^]*never copied/);assert.match(own,/Goal right now<\/b> A good barn/);
  assert.match(own,/Working on this<\/small>A walk in the park/,'a number is no name for a milestone');assert.match(own,/Later<\/small>Camp|Next<\/small>Camp/);
  assert.match(own,/Building now/);assert.doesNotMatch(page({...ash,board:{...ash.board,jobs:[]}}),/Building now|Working on this/,'saved today is not the same as being built');
  // What happened since the owner was last here, with what is new to try on top. Nothing of it on stream.
  {
   const before={t:5,games:{ash:{jobs:[['Cloth','open'],...Array.from({length:10},(_,i)=>['Built '+i,'sent'])],asks:['ash'],done:0}}},later={...ash,history:[['Done',new Date().toISOString().slice(0,10)]],media:[{src:'/library/ash/1',category:'screenshot',time:9,name:'x',id:'x'},{src:'/library/ash/2',category:'screenshot',time:2,name:'y',id:'y'}]};
   ui.before=before;const gone=page(later,'away=before;');
   assert.match(gone,/1 finished · 2 ready to try · 1 started · 1 new picture</);assert(gone.indexOf('Built 10')<gone.indexOf('Built 0<'),'new ones first');assert.equal(gone.match(/class="new"/g).length,2);
   assert.match(vm.runInContext('awayHome()',ui),/While you were away[^]*2 ready to try/);assert.equal(vm.runInContext('S.stream=true;awayHome()',ui),'');
   assert.equal(vm.runInContext('S.stream=false;away=null;awayHome()',ui),'')
  }
  // Games in progress come first. What is on hold is folded, and isn't counted as waiting. After one game the page leads to the next.
  {
   ui.three=[{...ash,id:'pine',name:'Pine',board:{...ash.board,paused:true,asks:[{id:'p',title:'Pine?',options:['Yes']}]}},ash,{...ash,id:'fir',name:'Fir',board:{...ash.board,asks:[{id:'f',title:'Fir?',options:['Yes']}]}}];
   const list=vm.runInContext("S={zone:'UTC',answers:{},sent:{},projects:three};open={};drafts={};askList('',true)",ui);
   assert.match(list,/Fir\?/);assert.doesNotMatch(list,/Pine\?/);assert.match(list,/1 question for what’s on hold/);assert.match(vm.runInContext("open['fold later']=true;askList('',true)",ui),/Pine\?/);assert.equal(vm.runInContext('left()',ui),2);
   assert.match(vm.runInContext("at='ash';S.answers={ash:'Yes'};S.sent={ash:{answer:'Yes',at:new Date().toISOString()}};sendBar('ash')",ui),/data-go="fir">Next: Fir, 1 question</);
   vm.runInContext("at='today';open={}",ui)
  }
  // One gallery, below the work: the newest screenshots first, the project's own pictures as a part of it.
  const shot=(n,category='screenshot')=>({src:'/library/ash/'+n,category,time:n,name:'shot '+n,id:'s'+n}),art={...ash,pics:['/art/a.webp'],media:[9,8,7,6,5,4].map(n=>shot(n)).concat(shot(1,'title'))},seen1=page(art);
  assert.equal(seen1.match(/<h2>Gallery</g).length,1);assert.doesNotMatch(seen1,/<h2>(Latest p|P)ictures</);assert.match(seen1,/View all 6/);assert.equal(seen1.match(/data-big="\/library/g).length,5);assert.match(seen1,/Showcase <span>1</);assert.doesNotMatch(seen1,/data-approve/);
  const spot=k=>seen1.indexOf('id="at-'+k+'"');assert(0<spot('now')&&spot('now')<spot('pics')&&spot('pics')<spot('try'));
  // Without answers to pick, writing one is a button like the others.
  const openAsk=page({...ash,board:{...ash.board,asks:[{id:'q',title:'Which hat?',options:['You pick']}]}});assert.match(openAsk,/<button class="btn" data-own="q"[^>]*>Write answer</);assert.match(own,/<button class="quiet" data-own="ash"[^>]*>Write my own</);
  const hold=page({...ash,board:{...ash.board,paused:true}});assert.doesNotMatch(hold,/Working on this|Being built/);assert.match(hold,/On hold/);
  const {told,...seen}=ash,air=vm.runInContext("S={stream:true,zone:'UTC',answers:{},projects:[onair]};project(onair)",Object.assign(ui,{onair:{...seen,board:{...ash.board,jobs:ash.board.jobs.map(({assignment,chat,issue,...x})=>x)}}}));
  assert.match(air,/>Cloth</);assert.doesNotMatch(air,/Second try|Stairs|t3\.codes|github\.com|data-check|data-copy|Old barn/);
  vm.runInContext('open={};drafts={}',ui)
 }
 const render=before=>vm.runInContext(before+';today()',ui);
 const all=render('S=state');
 assert.match(all,/id="studio-toggle"[^>]*aria-expanded="false"/);
 assert.doesNotMatch(all,/studio-scene/);
 state.projects.push(game);
 assert.match(factory.detail(queue[0]),/Private lead/);
 const room=render("open.studios.home.expanded=true;S.stream=true");
 assert.equal(room.match(/<canvas id="studio-scene"/g).length,1);
 assert.match(room,/8 active jobs · 5 to check/);
 assert.doesNotMatch(room,/subagent/);
 game.agents=7;game.board.jobs=jobs.slice(7);
 assert.match(render(''),/7 active subagents.*1 active job · 5 to check/);
 assert.match(factory.page(game),/7 active subagents/);
 assert.match(ui.bench(game,game.board),/7 active subagents/);
 game.agents=0;assert.match(render(''),/0 active subagents/);
 assert.doesNotMatch(room+factory.detail(queue[0]),/Private lead|example.org|Floor /);
 assert.match(factory.page(game),/id="studio-list"/);
 game.board.jobs=jobs.slice(8);
 assert.match(render(''),/0 active jobs · 5 to check/);
 assert.equal(factory.assignments([game])[0].state,'sent');
 state.projects.pop();render('open={};S.stream=false');
 assert.match(all,/Choose oak/);assert.match(all,/Choose elm/);assert.doesNotMatch(all,/github.com/);
 const selected=render("open.group='elm';open.context='elm';drafts.elm='Yes'");
 assert.doesNotMatch(selected,/Choose oak/);assert.match(selected,/github.com\/team\/elm\/issues\/9#user-content-waiting-for-the-owner/);
 assert.match(selected,/data-copy="elm"/);
 // An answer counts as the owner's job until it was copied for the Lead, and again when it changed after that.
 assert.match(selected,/id="total-questions">2</);assert.match(selected,/1 answer not sent yet/);assert.match(selected,/Saved here, not sent yet/);
 const handed=render("S.sent={elm:{answer:'Yes',at:'2026-12-20T10:00:00Z'}}");assert.match(handed,/id="total-questions">1</);assert.match(handed,/Copy again/);assert.doesNotMatch(handed,/not sent yet/);
 assert.match(render("drafts.elm='No'"),/1 answer not sent yet/);render("S.sent={};drafts.elm='Yes'");
 state.projects.pop();assert.match(render(''),/Choose oak/);
 assert.match(render("open.section='progress'"),/Days built/);assert.match(render("open.section='reviews'"),/No pull requests/);
 assert.doesNotMatch(render("S.stream=true;open={context:'oak'}"),/data-context|data-own|github.com|data-copy/);
}

// A private page that arrives after "Go on stream" stays closed.
for(const [air,opened] of [[true,0],[false,1]]){
 let come,opens=0;const thing=()=>new Proxy(()=>{},{get:(_,k)=>k==='showModal'?()=>{opens++}:k==='open'?false:k===Symbol.toPrimitive?()=>'':thing(),apply:()=>thing(),set:()=>true}),x=vm.createContext({document:thing(),addEventListener(){},$:thing(),e:String,AbortSignal,fetch:()=>new Promise(ok=>come=ok)});
 vm.runInContext('let air=false,S={stream:false};'+fs.readFileSync(new URL('./present.js',import.meta.url),'utf8'),x);
 const wait=vm.runInContext("present({id:'one',name:'One',links:[{name:'Scenes',url:'drift://open?page=x'}]},0)",x);if(air)vm.runInContext('air=true;S={stream:true}',x);
 come({ok:true,json:async()=>({text:'# Secret ending',art:[]})});await wait;assert.equal(opens,opened,'on stream: '+air)
}
console.log('Passed: the presenting view stays closed on stream');

const dir=fs.mkdtempSync(path.join(os.tmpdir(),'sp-test-')),file=path.join(dir,'savepoint.db');
// A database from the first Savepoint, with a note in it.
const old=new DatabaseSync(file);old.exec("CREATE TABLE feed(id INTEGER PRIMARY KEY, data TEXT NOT NULL); CREATE TABLE notes(id TEXT PRIMARY KEY, game TEXT NOT NULL, kind TEXT NOT NULL, body TEXT NOT NULL, archived INTEGER NOT NULL, revision INTEGER NOT NULL, modified TEXT NOT NULL); INSERT INTO feed VALUES(1,'{\"old\":1}'); INSERT INTO notes VALUES('n1','two','Idea','A kraken',0,1,'2026-12-27T00:00:00Z')");old.close();
let db=openStore(file);assert.equal(db.notes()[0].body,'A kraken');db.saveFeed(one);
const owner='owner@example.com',url='https://test.example.ts.net:8443',server=createServer(handler({owner,url,db,dir,viewers:['Friend@example.com'],notes}));
fs.mkdirSync(path.join(dir,'pictures'));fs.writeFileSync(path.join(dir,'pictures','one-aaaaaaaaaaaa.jpg'),'x');fs.writeFileSync(path.join(dir,'github.token'),'secret');
try{
 await new Promise((ok,no)=>{server.on('error',no);server.listen(0,'127.0.0.1',ok)});
 const base='http://127.0.0.1:'+server.address().port,h={'Tailscale-User-Login':owner,Origin:url,'Content-Type':'application/json'};
 const get=(p='/api/state',headers=h)=>fetch(base+p,{headers}),post=async(to,x,more={})=>(await fetch(base+'/api/'+to,{method:'POST',headers:{...h,'X-Savepoint':to,...more},body:JSON.stringify(x)})).status,state=async(s='')=>(await get('/api/state'+s)).json();
 assert.equal((await get('/',{})).status,403);assert.equal((await get('/api/state',{'Tailscale-User-Login':'visitor@example.com'})).status,403);
 for(const p of ['/','/app.js','/sounds.js','/factory.js','/present.js','/fonts/figtree.woff2','/fonts/pixelify-sans.woff2','/cheat-sheet','/art/one-1.webp','/pictures/one-aaaaaaaaaaaa.jpg'])assert.equal((await get(p)).status,200,p);
 // A browser counts Windows line ends as normal ones, so the permission for the script has to as well.
 for(const p of ['/cheat-sheet']){const r=await get(p),code=(await r.text()).replace(/\r\n?/g,'\n').match(/<script>([\s\S]*?)<\/script>/)[1];assert(r.headers.get('content-security-policy').includes(createHash('sha256').update(code).digest('base64')),p)}
 for(const p of ['/team-settings','/data/github.token','/pictures/../github.token','/pictures/%2e%2e/github.token','/art/cheat-sheet.html','/snapshot.json'])assert.equal((await get(p)).status,404,p);
 assert(!(await (await get('/')).text()).includes('Hidden Valley'),'the page itself holds no data');
 let s=await state();const asks=s.projects.find(p=>p.id==='one').board.asks;
 assert.equal(s.projects.find(p=>p.id==='one').board.jobs[0].assignment.worker,'Game: Lead (9)');
 assert.doesNotMatch(JSON.stringify(await state('?stream=1')),/"assignment"|Game: Lead|game lead 10/);
 assert(asks[0].context.source.startsWith('Keep the barn (#4)'));
 assert.equal(asks[0].waiting,'Waiting on Sam');assert(!JSON.stringify(await state('?stream=1')).includes('"context"'));
 assert.equal(await post('answer',{id:asks[0].id,answer:'Keep it'}),200);assert.equal(await post('answer',{id:asks[2].id,answer:'my own words'}),200);
 assert.equal(await post('answer',{id:'0'.repeat(16),answer:'x'}),409);assert.equal(await post('answer',{id:'../x',answer:'x'}),400);
 assert.equal(await post('answer',{id:asks[0].id,answer:'x'},{Origin:'https://wrong.example'}),403);assert.equal(await post('answer',{id:asks[0].id,answer:'x'},{'X-Savepoint':'note'}),403);assert.equal(await post('constructor',{}),405);
 assert.equal(await post('words',{words:['bridge']}),200);assert.equal(await post('hide',{id:s.projects.find(p=>p.id==='one').board.jobs[0].id,hidden:true}),200);
 assert.equal(await post('note',{game:'one',kind:'Idea',body:'Private idea',archived:false}),201);
 const air=await state('?stream=1'),raw=JSON.stringify(air);
 for(const x of ['took the money','my own words','bridge','Bridge','Goat pen','Private idea','kraken','Home Budget','newthing','"repo"','"people"','"links"','"lead"','"number"','app.t3','drift:','"issue"','"chat"','Hidden cellar','"words"','"notes"','"others"','"pcs"','Gaming PC'])assert(!raw.includes(x),'on stream: '+x);
 assert(raw.includes('Keep it'));assert.equal((await state()).pcs.list[1].name,'Gaming PC');assert(raw.includes('Clothes'));
 // What was copied for the Lead is the owner's to know, and only for a question that is on a board.
 assert.equal(await post('sent',{answers:[{id:asks[0].id,answer:'Keep it'}]}),200);assert.equal((await state()).sent[asks[0].id].answer,'Keep it');
 assert.equal(await post('sent',{answers:[{id:'0'.repeat(16),answer:'x'}]}),409);for(const x of [{},{answers:[]},{answers:[{id:'../x',answer:'x'}]},{answers:[{id:asks[0].id,answer:''}]}])assert.equal(await post('sent',x),400);
 assert.equal(await post('check',{}),403,'nothing to check with here');assert.equal(await post('check',{},{'X-Savepoint':'note'}),403);
 {const air=await state('?stream=1');assert(!('sent' in air)&&air.projects.every(p=>!('told' in p)))}
 s=await state();assert.equal(Object.keys(s.answers).length,2);assert.equal(s.projects.find(p=>p.id==='one').changes.length,1);assert.deepEqual(s.others,['newthing']);
 assert.equal(await post('answer',{id:asks[0].id,answer:''}),200);assert.equal(Object.keys((await state()).answers).length,1);
 assert.equal(await post('project',{name:'New',kind:'Apps',repo:'newthing'}),200);assert.equal(await post('project',{name:'New',kind:'Apps',repo:'NewThing'}),409);assert.equal(await post('project',{name:'x',kind:'Apps',repo:'../x'}),400);
 let p=(await state()).projects.find(p=>p.name==='New');assert.equal(p.stream,false);assert(!JSON.stringify(await state('?stream=1')).includes('"New"'));
 assert.equal(await post('project',{id:p.id,stream:true}),200);assert(JSON.stringify(await state('?stream=1')).includes('"New"'));
 assert.equal(await post('project',{id:p.id,removed:true}),200);assert.equal(await post('project',{id:'app',removed:true}),200);
 s=await state();assert(!s.projects.some(p=>['New','Kit List'].includes(p.name)));assert.equal(await post('project',{name:'Kit List',kind:'Apps',repo:'kit'}),200);assert((await state()).projects.some(p=>p.id==='app'));
 for(const x of ['javascript:alert(1)','http://x.y','drift://join?invite=x','https://x.y/"onclick'])assert(!link(x),x);assert(link('drift://open?page=Notes%2FA.md'));
 assert.equal(await post('project',{id:'one',links:[{name:'Bad',url:'javascript:1'}]}),400);assert.equal(await post('project',{id:'one',lead:'https://evil.com/a/b'}),400);
 assert.equal(await post('project',{id:'one',lead:'https://app.t3.codes/e/t',links:[{name:'Board',url:'https://x.y/z'}]}),200);p=(await state()).projects.find(p=>p.id==='one');assert.equal(p.lead,'https://app.t3.codes/e/t');assert.equal(p.links.length,1);
 assert.equal(await post('project',{id:'one',links:[{name:'Scenes',url:pageUrl('Notes/My Game/Scenes.md')},{name:'Board',url:pageUrl('Notes/My Game/Board.md')},{name:'Gone',url:pageUrl('Notes/None.md')}]}),200);
 assert.deepEqual((await state()).projects.find(p=>p.id==='one').links.map(l=>!!l.page),[true,true,false]);
 const scenes=await (await get('/api/page/one/0')).json();assert(scenes.text.startsWith('# Scenes'));assert.deepEqual(scenes.art,[['01  The gate','/api/page/one/1/pic']],'a scene finds its frame on the storyboard');
 assert.equal((await get('/api/page/one/1/pic')).headers.get('content-type'),'image/png');for(const x of ['one/2','one/9','none/0','one/1/bad','one/0/pic'])assert.equal((await get('/api/page/'+x)).status,404,x);
 assert.equal((await get('/api/page/one/0',{...h,'Tailscale-User-Login':'friend@example.com'})).status,404,'never for a viewer');
 // Marks, secret words in an answer to pick, and what was hidden before it was finished: none of it on stream.
 const kept=db.feed(),dirty=structuredClone(kept),d1=dirty.projects.one;
 d1.board.focus='Hide the twist (spoiler)';d1.board.steps.push({done:false,title:'Film the twist (private)'});d1.milestones=[{title:'Twist (spoiler)',can:'',done:false}];
 d1.board.asks.push({title:'Who is it?',detail:'',options:['The kraken','You pick'],secret:false});d1.changes.push(['Kept quiet','2026-12-27T01:00:00Z',12]);
 d1.board.jobs.push({title:'Quiet job',issue:77,state:'open',secret:false});db.saveFeed(dirty);
 const own1=(await state()).projects.find(p=>p.id==='one');for(const id of [own1.pulls.find(x=>x.number===12).id,own1.board.jobs.find(x=>x.issue===77).id])assert.equal(await post('hide',{id,hidden:true}),200);
 d1.pulls=[];d1.board.jobs=[];d1.history.unshift(['The quiet job, finished','2026-12-27',77]);db.saveFeed(dirty);assert.equal(await post('words',{words:['kraken','kit']}),200);
 const calm=JSON.stringify(await state('?stream=1'));for(const x of ['twist','Twist','kraken','Who is it','Kept quiet','quiet job','Kit List'])assert(!calm.includes(x),'on stream: '+x);
 assert(JSON.stringify(await state()).includes('Kept quiet'));db.saveFeed(kept);assert.equal(await post('words',{words:['bridge']}),200);
 // Hidden stays hidden under a new title: a job with an issue, one without, and a question. An old copy without numbers shows no change it can't check.
 const more=structuredClone(kept),m1=more.projects.one;m1.board.jobs.push({title:'First name',issue:88,state:'open'},{title:'No issue yet',state:'open'});m1.board.asks.push({title:'Old question?',detail:'',options:['You pick']});m1.changes=[['Uncheckable','2026-12-27T01:00:00Z']];delete m1.made;db.saveFeed(more);
 const own2=(await state()).projects.find(p=>p.id==='one').board;for(const x of [...own2.jobs.slice(-2),own2.asks.at(-1)])assert.equal(await post('hide',{id:x.id,hidden:true}),200);
 m1.board.jobs.splice(-2,2,{title:'Second name',issue:88,state:'open'},{title:'Now with a name',issue:89,state:'open'});m1.board.asks.splice(-1,1,{title:'New question?',detail:'',options:['You pick']});db.saveFeed(more);
 const hush=JSON.stringify(await state('?stream=1'));for(const x of ['Second name','Now with a name','New question','Uncheckable'])assert(!hush.includes(x),'on stream: '+x);
 const own3=(await state()).projects.find(p=>p.id==='one').board.jobs.find(x=>x.title==='Second name');assert(own3.hidden);assert.equal(await post('hide',{id:own3.id,hidden:false}),200);assert(JSON.stringify(await state('?stream=1')).includes('Second name'),'and the owner can show it');
 for(const t of ['Now with a name'])assert.equal(await post('hide',{id:(await state()).projects.find(p=>p.id==='one').board.jobs.find(x=>x.title===t).id,hidden:false}),200);assert.equal(await post('hide',{id:(await state()).projects.find(p=>p.id==='one').board.asks.find(x=>x.title==='New question?').id,hidden:false}),200);
 for(const t of ['First name','No issue yet','Old question?'])assert(!db.settings().hidden.includes(key('one',t)),t);
 // A hidden job gets its issue later, and is finished under another name. One that never had an issue leaves the board.
 const late=structuredClone(kept),l1=late.projects.one,put=()=>db.saveFeed(late);l1.board.jobs=[{title:'Bare name',state:'open'},{title:'Never numbered',state:'open'}];put();
 for(const x of (await state()).projects.find(p=>p.id==='one').board.jobs)assert.equal(await post('hide',{id:x.id,hidden:true}),200);
 l1.board.jobs[0].issue=91;put();l1.board.jobs.splice(0,1);l1.history.unshift(['Closed as something else','2026-12-27',91]);l1.pulls=[{number:92,title:'Work for it',refs:[91]},{number:93,title:'Open work',refs:[93]}];put();
 let onAir=JSON.stringify(await state('?stream=1'));assert(!/Closed as something else|Work for it/.test(onAir));assert(onAir.includes('Open work'));
 l1.board.jobs=[];l1.history.unshift(['Any name at all','2026-12-27']);put();onAir=JSON.stringify(await state('?stream=1'));assert(!onAir.includes('Any name at all'));assert(JSON.stringify(await state()).includes('Any name at all'));
 db.saveFeed(kept);
 // Hidden in one project, also after it's gone: the commits of the others stay on stream. A hidden thing nobody can place still closes all of them.
 const two=structuredClone(kept),other=db.projects().find(p=>p.id!=='one'&&p.stream!==false).id;two.projects.one.changes=[['Commit in one','2026-12-27T01:00:00Z',null,[]]];two.projects[other]={...two.projects[other],changes:[['Commit in two','2026-12-27T01:00:00Z',null,[]]]};
 db.saveSettings({...db.settings(),hidden:[],where:{}});db.saveFeed(two);const onAirNow=async()=>JSON.stringify(await state('?stream=1')),both=await onAirNow();assert(both.includes('Commit in one')&&both.includes('Commit in two'));
 const pull=(await state()).projects.find(p=>p.id==='one').pulls[0];assert(pull);assert.equal(await post('hide',{id:pull.id,hidden:true}),200);two.projects.one.pulls=[];db.saveFeed(two);
 const later1=await onAirNow();assert(!later1.includes('Commit in one')&&later1.includes('Commit in two'));
 db.saveSettings({...db.settings(),where:{}});assert(!(await onAirNow()).includes('Commit in two'));
 assert.equal(await post('hide',{id:pull.id,hidden:false}),200);assert((await onAirNow()).includes('Commit in one'));db.saveFeed(kept);
 // A viewer gets the stream page only, with who built when, and can't write.
 const v={...h,'Tailscale-User-Login':'friend@example.com'},guest=await (await get('/api/state',v)).json();assert(guest.guest&&guest.stream);assert(guest.projects.some(p=>p.people?.Friend));assert(!/took the money|my own words|kraken|"links"|"repo"|"pcs"/.test(JSON.stringify(guest)));
 assert.equal(await post('answer',{id:asks[0].id,answer:'x'},v),403);assert.equal(await post('sent',{answers:[{id:asks[0].id,answer:'x'}]},v),403);
 const seen=async p=>(await get(p,v)).status;assert.deepEqual([await seen('/art/one-1.webp'),await seen('/pictures/one-aaaaaaaaaaaa.jpg'),await seen('/art/style-photo.webp'),await seen('/art/home-1.webp'),await seen('/art/style-own.webp')],[200,200,200,404,404],'a viewer gets no picture of a hidden project');
 {
  const img=n=>fs.readFileSync(new URL('./icon-'+n+'.png',import.meta.url)),source=path.join(dir,'source');
  const upload=async(name,body,headers=h)=>(await fetch(base+'/api/import',{method:'POST',headers:{...headers,'X-Name':encodeURIComponent(name),'X-Savepoint':'import','X-Project':'one','X-Category':'reference'},body})).status;
  assert.equal(await upload('draft.pdf','%PDF-1.4\n%%EOF'),201);
  assert.equal(await upload('wrong.png','plain text'),400);assert.equal(await upload('secret.png',img(192),v),403);
  assert.equal(await upload('secret.png',img(192)),201);
  const gallery=async(stream=false)=>(await (await get('/api/state',stream?v:h)).json()).projects.find(p=>p.id==='one').media;
  const items=await gallery(),pdf=items.find(x=>x.category==='document'),pic=items.find(x=>x.category==='reference');
  assert.equal(items.length,2);assert.equal((await get(pdf.src)).headers.get('content-type'),'application/pdf');
  assert.deepEqual(await gallery(true),[]);assert.equal(await seen(pic.src),404);assert.equal(await seen(pdf.src),404);
  const allow=(x,show=true)=>post('project',{id:'one',approve:x.id,show});
  await allow(pdf);await allow(pic);assert.equal(await seen(pdf.src),404);assert.equal(await seen(pic.src),200);
  assert.equal((await gallery(true))[0].name,undefined);
  await saveFile(source,'secret.png',img(512),'title');fs.writeFileSync(path.join(dir,'library.json'),JSON.stringify({'somebody/one':source}));
  const files=library(dir);await files.sync(db.projects(),'Somebody');await files.sync(db.projects(),'Somebody');
  assert.equal((await gallery()).length,3);assert.equal((await gallery(true)).length,1);
  const title=(await gallery()).find(x=>x.category==='title');assert.equal(await seen(title.src),404);
  await allow(title);assert.equal((await state()).projects.find(p=>p.id==='one').titleArt,title.src);
  await allow(pic,false);assert.equal(await seen(pic.src),404);
  const modelView=()=>view(db,true,{files:{list:files.list,models:()=>new Map([[title.id,true]])}}).projects.find(p=>p.id==='one').media;
  for(const stream of [true,false]){
   const shown=view(db,stream,{files:{list:files.list,agents:(_id,repo)=>repo==='somebody/one'?7:undefined}}).projects;
   assert.equal(shown.find(p=>p.id==='one').agents,7);
   assert(!shown.some(p=>p.id!=='one'&&'agents' in p))
  }
  assert(modelView().some(x=>x.model&&!x.name));
  await allow(title,false);assert(!modelView().length,'Undo overrides a model approval');await allow(title);
  const jpg=n=>Buffer.from([255,216,255,n,255,217]);
  for(const i of [1,2]){
   await files.save('one','Model preview - Boat.jpg',jpg(i),'screenshot',i);
   await files.save('one','Photo.jpg',jpg(i+2),'screenshot',i)
  }
  const boats=[...files.list('one').values()].filter(x=>x.name.endsWith('Boat')).sort((a,b)=>a.time-b.time);
  const [oldBoat,newBoat]=boats;
  assert.equal((await gallery()).filter(x=>x.name==='Photo').length,2,'keep different photos with the same name');
  assert.equal((await gallery()).filter(x=>x.name===oldBoat.name).length,1);
  await allow(oldBoat);
  const boatStatus=x=>seen('/library/one/'+x.id);
  assert.equal(await boatStatus(oldBoat),404,'an approved old preview stays archived');
  assert.equal(await boatStatus(newBoat),404,'no approval transfer');
  await allow(newBoat);assert.equal(await boatStatus(newBoat),200);
  await allow(newBoat,false);assert.equal(await boatStatus(oldBoat),404,'no fallback after Undo');
  await post('project',{id:'one',stream:false});assert.equal(await seen(title.src),404);
  await post('project',{id:'one',stream:true});fs.writeFileSync(files.list('one').get(title.id).file,img(192));
  assert.equal(await seen(title.src),404,'cannot swap an approved image');
 }
 assert.equal((await get('/art/home-1.webp')).status,200);assert.equal(await post('project',{id:'one',stream:false}),200);assert.equal(await seen('/pictures/one-aaaaaaaaaaaa.jpg'),404);assert.equal(await post('project',{id:'one',stream:true}),200);
 const note=s.notes.find(x=>x.id==='n1');assert.equal(await post('note',{...note,body:'Two krakens',archived:false}),200);assert.equal(await post('note',{...note,body:'stale',archived:false}),409);
 assert.equal(await post('connect',{token:'github_pat_'+'a'.repeat(40)}),403);
}finally{server.close();db.close()}
db=openStore(file);assert.equal(view(db,false).answers&&Object.keys(view(db,false).answers).length,1);db.close();
const back=new DatabaseSync(file);assert.equal(back.prepare('SELECT data FROM feed WHERE id=1').get().data,'{"old":1}');back.close();
fs.rmSync(dir,{recursive:true});fs.rmSync(own,{recursive:true});fs.rmSync(notes,{recursive:true});
console.log('Passed: sign-in, stream filter, answers, projects, upgrade from the first version');
