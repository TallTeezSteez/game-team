// Reads GitHub, never writes to it. Never downloads or runs game code.
import {createHash} from 'node:crypto';
export const key=(...x)=>createHash('sha256').update(x.join('\n')).digest('hex').slice(0,16);

// The owner's mark for what never shows on stream. A long text that gets cut keeps it.
export const MARK=/\(\s*(?:spoiler|private)\s*\)/i;
// The same mark in bold, in italics or with spaces in it.
const OTHER=/\((?:[\s*_`~\\]|&nbsp;|<[^<>]{0,40}>)*(spoiler|private)(?:[\s*_`~\\]|&nbsp;|<[^<>]{0,40}>)*\)/gi;
const even=x=>String(x??'').replace(OTHER,'($1)');
// A question, a step or a next job goes on in the lines under it. A mark anywhere in there, also in a point below it, counts for the whole of it,
// and what lies below something private is private too. Gives the text with the mark on the first line, and every number that belongs to one.
function carryMarks(raw){
 const lines=even(raw.replaceAll('\r','')).split('\n'),items=[],open=[],wide=x=>x.replace(/\t/g,'    ').length;let gap=false;
 lines.forEach((line,at)=>{
  if(!line.trim()){gap=true;return}
  const start=line.match(/^([ \t]*)(?:[-*+][ \t]|\d+[.)][ \t]|\**goal for now:)/i),depth=wide(line.match(/^[ \t]*/)[0]);
  if(/^#{1,6} |^\s*\|/.test(line))open.length=0;
  else if(start){while(open.length&&open.at(-1).depth>=depth)open.pop();const x={at,depth,up:open.at(-1),lines:[]};items.push(x);open.push(x)}
  else if(gap&&!depth)open.length=0;
  gap=false;if(open.length)open.at(-1).lines.push(line)
 });
 for(const x of items)x.own=x.lines.some(l=>MARK.test(l));
 for(const x of items)if(x.own)for(let y=x;y;y=y.up)y.on=true;
 for(const x of items)for(let y=x.up;y&&!x.on;y=y.up)if(y.own)x.on=true;
 for(const x of items)if(x.on&&!MARK.test(lines[x.at]))lines[x.at]+=' (private)';
 return {raw:lines.join('\n'),quiet:items.filter(x=>x.on).flatMap(x=>x.lines.flatMap(numbers))}
}
// Board text in plain words: no links, issue numbers, code, commit names or folders of a PC.
export function plain(v,issues=false){
 v=even(v);const x=v.replace(/\(?`?docs\/milestones\.md`?\)?/g,'the milestones page').replace(/!?\[([^\]]+)\]\([^)]+\)/g,'$1').replace(/https?:\/\/\S+/g,'').replace(/\*\*|`/g,'')
 .replace(/\b[A-Za-z]:[\\/]\S+/g,'')
 .replace(/\(\s*(?:[Ss]ee\s+)?#\d+(?:\s*(?:,|and|&)\s*#\d+)*\s*\)/g,'').replace(/#(\d+)\b/g,issues?'issue $1':'#$1').replace(/,?\s*\b(?:in|see|at|on|with)\s+#\d+(?:\s*(?:,|and|&)\s*#\d+)*/gi,'').replace(/#\d+\b/g,'')
 .replace(/\b(?=[0-9a-f]*\d)(?=[0-9a-f]*[a-f])[0-9a-f]{7,40}\b/g,'').replace(/\(\s*[,;]*\s*\)/g,'')
 .replace(/\s+/g,' ').replace(/\s+([.,;:?!)])/g,'$1').replace(/,{2,}/g,',').replace(/, (and,? )(?=and\b)/g,' ').replace(/^[\s.,;:|]+/,'').trim(),short=x.slice(0,650);
 return (MARK.test(x)||MARK.test(v))&&!MARK.test(short)?short.slice(0,640)+' (private)':short
}
const none=x=>!x||/^(none|nothing|no questions|no decisions|n\/a)( yet| for now| right now)?\.?$/i.test(x);
function rows(part){
 const lines=part.split('\n').map(x=>x.trim()).filter(x=>x.startsWith('|'));
 if(lines.length<2||!lines[1].includes('---'))return [];
 return lines.slice(2).map(x=>x.replace(/^\||\|$/g,'').split(/(?<!\\)\|/).map(c=>c.trim()))
}
// The mark counts in any column of a row: "The twin | Local (private)".
const marked=r=>r.some(c=>MARK.test(even(c))||MARK.test(plain(c))),withMark=(title,on)=>on&&title&&!MARK.test(title)?title+' (private)':title;
const jobName=x=>plain(x.replace(/^\*{0,2}\d{3}[A-Z]?\*{0,2}\s+/,''));

// "Keep the barn lines? They belong to the opening. Answers: Keep them / Change them"
export function parseAsk(raw){
 const issue=Number(String(raw).match(/#(\d+)\b/)?.[1])||undefined;
 let text=plain(raw,true);const secret=MARK.test(text);
 text=text.replace(/\s*\(\s*(?:spoiler|private)\s*\)/ig,'').trim();
 const answers=text.match(/\s*Answers:\s*(.+?)\.?$/i);
 if(answers)text=text.slice(0,answers.index);
 const parts=text.split(/(?<=[.?!])\s+(?=[A-Z"“0-9])/),at=Math.max(0,parts.findIndex(x=>x.endsWith('?')));
 const title=parts[at]||text,detail=parts.filter((_,i)=>i!==at).join(' ');
 const open=/^(how|what|which|when|where|who|why)\b/i.test(title)||(/\bor\b/i.test(title)&&!/\byes or no\b/i.test(title)&&!/^(is|are|do|does|should|can|may|yes|resume|keep|start|send)\b/i.test(title));
 const options=answers?answers[1].split(/\s+\/\s+/).map(x=>x.trim()).filter(x=>x&&!/^you pick$/i.test(x)).slice(0,4):open?[]:title.endsWith('?')?['Yes','No']:['Yes, go','Not yet'];
 return {title,detail,options:[...options,'You pick'],secret,...(issue&&{issue})}
}
const numbers=x=>[...String(x||'').matchAll(/#(\d+)\b/g)].map(m=>+m[1]);
// The issues and pull requests a pull request or commit names as its own: in its title, or as "Closes #12" in its text.
const refs=(title,body='')=>[...new Set([...numbers(title),...[...String(body||'').matchAll(/\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\b:?\s{1,3}#(\d+)\b/gi)].map(m=>+m[1])])].slice(0,20);
const number=x=>Number(String(x||'').match(/#(\d+)\b/)?.[1])||undefined;
const word=x=>String(x||'').toLowerCase().replace(/[^\p{L}\p{N}]+/gu,' ').trim();
// A T3 Code thread link, as its "Copy link" gives it.
export const chat=x=>/^https:\/\/app\.t3\.codes\/(?:threads\/)?[\w.~%-]+\/[\w.~%-]+$/.test(x||'')?x:undefined;
export function parseBoard(raw){
 const all=carryMarks(raw);raw=all.raw;
 const s={};let at='';
 for(const line of raw.split('\n')){
  if(line.startsWith('## ')){at=line.slice(3).trim().toLowerCase().replace(/^waiting on .+$/,'waiting');if(Object.hasOwn(s,at))throw Error('format');s[at]=''}
  else if(at)s[at]+=line+'\n'
 }
 for(const k of ['goal','waiting','doing now','next','done'])if(!Object.hasOwn(s,k))throw Error('format');
 const goal=s.goal.replaceAll('**',''),list=(part,re)=>[...part.matchAll(re)].map(m=>m[1]).filter(x=>!none(plain(x)));
 const focus=plain(goal.match(/^goal for now:\s*(.+)/im)?.[1]||goal.trim().split('\n')[0]);
 const session=plain(goal.match(/^session:\s*((?:building|testing) since [\d: -]{10,16})/im)?.[1]||'').trim();
 const note=s['doing now'].split('\n').filter(x=>x.trim()&&!x.trim().startsWith('|')).join(' ').slice(0,160);
 // The Lead may put a link to its own chat on the board, so an answer goes to the right place.
 // board.py keeps a line with a link to each chat that has a job here: Chats: [name](link) · [name](link)
 const chats=[...(raw.match(/^Chats: (.+)$/m)?.[1]||'').matchAll(/\[([^\]]+)\]\((https:[^)\s]+)\)/g)].map(m=>[m[1],chat(m[2])]).filter(x=>x[1]),chatOf=name=>chats.find(x=>word(x[0])===word(name))?.[1];
 const lead=chat(raw.match(/^Lead chat:\s*<?(https:\/\/\S+?)>?\s*$/im)?.[1])||chats.findLast(x=>/\blead\b/i.test(x[0]))?.[1];
 const table=rows(s['doing now']).filter(r=>!none(plain(r[0]))),where=n=>chatOf(table.find(r=>n&&(r[0]+' '+(r[1]||'')).includes('#'+n)&&new RegExp('#'+n+'\\b').test(r[0]+' '+r[1]))?.[4]);
 const link=(issue,url)=>({...(issue&&{issue}),...(url&&{chat:url})});
 // Every number on a line with the owner's mark, in any part of the board. What has that number stays private under any name.
 const quiet=[...new Set([...all.quiet,...raw.split('\n').filter(x=>MARK.test(x)).flatMap(numbers)])];
 return {focus,...(quiet.length&&{quiet}),...(session&&{session}),...(lead&&{lead}),paused:/\b(on hold|paused)\b/i.test(note)||/\bgame is on hold\b/i.test(focus),
  steps:[...goal.matchAll(/^[ \t]*[-*] \[([ x])\] (.+)/gim)].map(m=>({done:m[1]!==' ',title:plain(m[2])})),
  asks:list(s.waiting,/^[ \t]*[-*] \[ \] (.+)/gm).map(parseAsk).map(a=>({...a,...link(a.issue,where(a.issue))})),
  jobs:table.map(r=>({title:jobName(r[0]),...link(number(r[0])||number(r[1]),chatOf(r[4])),state:/\b(paused|parked|on hold)\b/i.test(r[1])?'hold':/\b(sent|delivered)\b/i.test(r[1]||'')?'sent':'open',secret:marked(r)})),
  next:list(s.next,/^[ \t]*\d+[.)] (.+)/gm).map(plain),
  done:rows(s.done).filter(r=>!none(plain(r[1]||''))).map(r=>[withMark(jobName(r[1]),marked(r)),plain(r[0]),...[number(r[1])||number(r[2])].filter(Boolean)])}
}
export const parseMilestones=raw=>{
 const lines=raw.split(/^## /m)[0],head=lines.split('\n').find(x=>x.trim().startsWith('|'))||'',state=head.split('|').map(x=>x.trim().toLowerCase()).indexOf('state')-1;
 return rows(lines).filter(r=>/^\**\d+/.test(r[0])&&r[1]).map(r=>({title:withMark(plain(r[1]),marked(r)),can:plain(r[2]||''),done:state>0&&/^done\b/i.test(plain(r[state]||''))}))
};
export const parseNews=raw=>raw.split('\n').map(x=>x.split('|').map(plain)).filter(x=>x.length>1&&x[0]&&x[1]).slice(0,4).map(x=>[withMark(x[0],marked(x)),x[1]]);
const changeName=x=>plain(x.split('\n')[0]).replace(/^(feat|fix|chore|docs|refactor|style|perf|test|build|ci)(\([^)]*\))?!?:\s*/i,'').replace(/^./,c=>c.toUpperCase());
export const day=(when,zone)=>new Intl.DateTimeFormat('en-CA',{timeZone:zone,year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date(when));

// The owner's computers, from the pinned issue that team/pcs.py keeps: a table with what the owner says, and one comment per PC.
const stamp=x=>{const m=String(x||'').match(/^(\d{4}-\d\d-\d\d) (\d\d:\d\d) ([+-]\d\d)(\d\d)$/),t=m&&new Date(`${m[1]}T${m[2]}:00${m[3]}:${m[4]}`);return t&&!isNaN(t)?t.toISOString():undefined};
export function parsePcs(body,comments){
 const cards={},name=x=>x.replace(/[*`]/g,'').toLowerCase().trim().replace(/\s+/g,' ');
 for(const c of comments){
  const raw=['OWNER','MEMBER','COLLABORATOR'].includes(c.author_association)&&c.body?.match(/<!-- pc (\{.*\}) -->/)?.[1];
  if(raw)try{const x=JSON.parse(raw);cards[name(x.name)]=x}catch{}
 }
 return rows((body.replaceAll('\r','').split(/^## PCs\s*$/m)[1]||'').split(/^## /m)[0]).filter(r=>r.length===5&&r[0]).slice(0,20).map(([pc,part,says,share,link])=>{
  const x=cards[name(pc)]||{},until=stamp(says.match(/^go until (.+)$/)?.[1]);
  return {name:plain(pc),main:part==='main',says:says==='go'||until?'go':says==='off'?'off':'pause',...(until&&{until}),share:/^\d+$/.test(share)?+share:null,
   link:link.match(/^until (\d{4}-\d\d-\d\d)$/)?.[1]||'',seen:stamp(x.seen),jobs:(Array.isArray(x.jobs)?x.jobs:[]).slice(0,12).map(j=>plain(j)),
   has:Object.entries(x.has&&typeof x.has==='object'?x.has:{}).slice(0,8).map(([k,v])=>[plain(k).slice(0,30),plain(v).slice(0,60)]),chat:chat(x.chat)||''}})
}
// One list for all games. Found once in ten minutes, read every time.
async function readPcs(projects,old={},get,owner){
 const base=p=>`/repos/${p.includes('/')?p:owner+'/'+p}`,is=x=>x&&!x.pull_request&&x.state==='open'&&x.title?.startsWith('PCS |');
 let {repo,issue,looked}=old,found;
 try{
  if(repo)try{const x=await get(`${base(repo)}/issues/${issue}`);if(is(x))found=x}catch(e){if(e.message!=='missing')throw e}
  if(!found&&Date.now()-Date.parse(looked||0)>6e5){
   looked=new Date().toISOString();
   for(const p of projects.filter(p=>p.repo)){const x=(await get(`${base(p.repo)}/issues?state=open&per_page=100`).catch(()=>[])).find(is);if(x){repo=p.repo;found=x;break}}
  }
  if(!found)return {looked,list:[]};
  return {repo,issue:found.number,looked,list:parsePcs(found.body||'',await get(`${base(repo)}/issues/${found.number}/comments?per_page=100`))}
 }catch(e){return {...old,problem:e.message}}
}

export function reader(token,request=fetch){
 return async(path,kind='json')=>{
  if(!token)throw Error('setup');
  let r;
  try{r=await request('https://api.github.com'+path,{method:'GET',redirect:kind==='file'||kind==='text'?'error':'follow',signal:AbortSignal.timeout(12000),
   headers:{Authorization:'Bearer '+token,Accept:kind==='json'||kind==='page'?'application/vnd.github+json':'application/vnd.github.raw','User-Agent':'progress-page'}})}
  catch{throw Error('network')}
  if(!r.ok)throw Error(r.status===404?'missing':r.status===429||r.headers?.get('x-ratelimit-remaining')==='0'?'busy':[401,403].includes(r.status)?'access':'network');
  if(kind==='page')return {list:await r.json(),next:r.headers?.get('link')?.match(/<https:\/\/api\.github\.com([^>]+)>;\s*rel="next"/)?.[1]};
  return kind==='json'?r.json():kind==='text'?r.text():Buffer.from(await r.arrayBuffer())
 }
}
// What a saved copy holds. A copy from before gets read in full once: what identifies a finished change has become stricter since.
export const MADE=4;
// One project. What can't be read keeps its last good copy, and says why.
export async function readProject(p,old={},get,{zone,owner,savePicture}){
 const base=`/repos/${p.repo?.includes('/')?p.repo:owner+'/'+p.repo}`,now={...old,problems:{}};
 if(!p.repo)return {...now,ok:false,problems:{repo:'none'}};
 let repo;
 try{repo=await get(base)}catch(e){return {...now,ok:false,problems:{repo:e.message}}}
 now.ok=true;now.saved=repo.pushed_at;now.read=new Date().toISOString();
 const from=day(Date.now()-40*864e5,zone),people=Object.fromEntries(Object.entries(old.people||{}).map(([k,v])=>[k,new Set(v)])),add=(who,t)=>(people[who]??=new Set()).add(day(t,zone));
 const part=async(name,fn)=>{try{now[name]=await fn()}catch(e){if(e.message==='missing'){delete now[name]}else now.problems[name]=e.message}};
 const jobs=[];
 if(p.board)jobs.push(part('board',async()=>{
  const isBoard=x=>x&&!x.pull_request&&x.state==='open'&&x.title?.startsWith('BOARD |');let issue;
  if(Number.isSafeInteger(old.board?.issue))try{const x=await get(`${base}/issues/${old.board.issue}`);if(isBoard(x))issue=x}catch(e){if(e.message!=='missing')throw e}
  for(let page=1;!issue&&page<=10;page++){const x=await get(`${base}/issues?state=open&per_page=100&page=${page}`);issue=x.find(isBoard);if(x.length<100)break}
  if(!issue)throw Error('board');
  return {...parseBoard(issue.body||''),issue:issue.number,updated:issue.updated_at}
 }));
 // Jobs whose own issue was closed as completed. The board keeps only its last few finished rows. Closing one saves nothing to Git, so look every
 // time, at everything since the last look. All the older ones come once, the oldest first, ten pages at a time: "back" is the page to go on with, 0 when
 // it's done. That order never changes, and the last page is read twice, so none is missed when one is opened again meanwhile.
 if(p.board)jobs.push(part('closed',async()=>{
  const begun=new Date(Date.now()-3e5).toISOString(),list=[];let back=old.back??1;
  const pages=async(how,from,most)=>{let page=from;for(;page<from+most;page++){const x=await get(`${base}/issues?state=closed&${how}&per_page=100&page=${page}`);list.push(...x);if(x.length<100)return 0}return page-1};
  if(old.looked&&await pages('sort=updated&direction=desc&since='+old.looked,1,20))back=1;
  if(back)back=await pages('sort=created&direction=asc',back,10);
  Object.assign(now,{looked:begun,back});
  return list.filter(x=>!x.pull_request&&x.state_reason==='completed'&&!/^(BOARD|DIRECTIONS|PCS) \|/.test(x.title)).map(x=>[jobName(x.title.replace(/^\d{3}[A-Z]?\s*[|:]\s*/,'')),day(x.closed_at,zone),x.number])
 }));
 // Finished and waiting for a look. Drafts are still being worked on.
 jobs.push(part('pulls',async()=>(await get(`${base}/pulls?state=open&per_page=50`)).filter(x=>!x.draft).map(x=>({number:x.number,title:changeName(x.title),since:x.created_at,who:x.user?.login,refs:refs(x.title,x.body)}))));
 // The rest only changes when something is saved to GitHub.
 if(old.saved!==repo.pushed_at||!old.complete||old.made!==MADE){
  if(p.board){
   jobs.push(part('milestones',async()=>parseMilestones(await get(`${base}/contents/docs/milestones.md`,'text'))));
   jobs.push(part('news',async()=>parseNews(await get(`${base}/contents/Launcher/whats-new.txt`,'text'))));
  }
  jobs.push(part('changes',async()=>{
   // Newest first, over a few pages when most of them were closed without a merge. A repo without merges shows its commits. A number in
   // a commit's text can be any issue, so it's never taken for the pull request it came from: that one stays unknown.
   const pulls=[];for(let page=1;page<=5&&pulls.length<12;page++){const x=await get(`${base}/pulls?state=closed&sort=updated&direction=desc&per_page=50&page=${page}`);pulls.push(...x.filter(x=>x.merged_at).map(x=>[changeName(x.title),x.merged_at,x.number,refs(x.title,x.body)]));if(x.length<50)break}
   const list=pulls.length?pulls:(await get(`${base}/commits?per_page=6`)).filter(x=>x.parents.length<2).map(x=>{const [head,...rest]=x.commit.message.split('\n');return [changeName(head),x.commit.committer.date,null,refs(head,rest.join('\n'))]});
   now.made=MADE;return list.sort((a,b)=>b[1].localeCompare(a[1])).slice(0,12)
  }));
  jobs.push(part('release',async()=>{const x=(await get(`${base}/releases?per_page=5`)).find(x=>!x.draft&&x.published_at);return x?{name:plain(x.name||x.tag_name),when:x.published_at}:undefined}));
  // Who saved something, on which day, on any branch. Only what came after the last reading.
  jobs.push(part('activity',async()=>{
   const stop=old.activity||new Date(Date.now()-15*864e5).toISOString();let next=`${base}/activity?time_period=month&per_page=100`,newest=stop;
   for(let page=0;next&&page<20;page++){
    const x=await get(next,'page');
    for(const a of x.list){if(a.timestamp>newest)newest=a.timestamp;if(a.timestamp>stop&&a.actor?.login&&a.activity_type!=='branch_deletion')add(a.actor.login,a.timestamp)}
    next=x.list.some(a=>a.timestamp<=stop)?null:x.next
   }
   return newest
  }));
  if(savePicture)jobs.push(part('pictures',async()=>{
   const files=(await get(`${base}/contents/docs/showcase`)).filter(x=>x.type==='file'&&/^[1-3]\.jpg$/.test(x.name)&&x.size<1500000).sort((a,b)=>a.name.localeCompare(b.name));
   const out=[];
   for(const f of files){const name=`${p.id}-${f.sha.slice(0,12)}.jpg`;if(!(old.pictures||[]).includes(name)){const data=await get(`${base}/contents/docs/showcase/${f.name}`,'file');if(data[0]!==0xff||data[1]!==0xd8)continue;savePicture(name,data)}out.push(name)}
   return out
  }));
 }
 await Promise.all(jobs);
 if(now.problems.activity&&repo.pushed_at)add(owner,repo.pushed_at);
 // Everything finished so far. It only grows, so what the board drops stays here.
 const past=new Set(),today=day(Date.now(),zone);
 // "Dec 20" on a board means the last one there was.
 const iso=d=>{if(!/^[A-Z][a-z]{2,8} \d{1,2}$/.test(d))return d;const at=y=>{const t=new Date(`${d} ${y} 12:00 UTC`);return isNaN(t)?d:t.toISOString().slice(0,10)},x=at(+today.slice(0,4));return x>today&&x!==d?at(today.slice(0,4)-1):x};
 // What was marked private once stays private: when its issue is closed, whatever that one is called, and in the pull requests that belong to it.
 now.quiet=[...new Set([...(old.quiet||[]),...[old.board,now.board].flatMap(b=>[...(b?.quiet||[]),...(b?.jobs||[]).filter(j=>j.secret).map(j=>j.issue),...(b?.done||[]).filter(x=>MARK.test(x[0])).map(x=>x[2])]),...[...(now.closed||[]),...(old.history||[]),...(now.changes||[]),...(now.pulls||[]).map(x=>[x.title,'',x.number])].filter(x=>MARK.test(x[0])).map(x=>x[2])].filter(Boolean))].slice(-2000);
 // Without a number it's known by its name, with or without the mark.
 const bare=t=>word(String(t).replace(MARK,'')),names=new Set([...[old.board,now.board].flatMap(b=>[...(b?.jobs||[]).filter(j=>j.secret).map(j=>j.title),...(b?.done||[]).map(x=>x[0]).filter(t=>MARK.test(t))]),...[...(now.closed||[]),...(old.history||[])].map(x=>x[0]).filter(t=>MARK.test(t))].map(bare).filter(Boolean));
 const quiet=new Set(now.quiet),mark=([t,d,n])=>[withMark(t,quiet.has(n)||names.has(bare(t))),d,...(n?[n]:[])];
 now.history=[...(now.board?.done||[]).map(([t,d,n])=>[t,iso(d),...(n?[n]:[])]),...(now.closed||[]),...(old.history||[])].map(mark).filter(([t,d])=>t&&!past.has(bare(t))&&past.add(bare(t))).sort((a,b)=>String(b[1]).localeCompare(String(a[1]))).slice(0,5000);delete now.closed;
 const about=(t,all)=>withMark(t,all.some(n=>quiet.has(n))||names.has(bare(t)));
 if(now.pulls)now.pulls=now.pulls.map(x=>({...x,title:about(x.title,[x.number,...(x.refs||[])])}));
 if(now.changes)now.changes=now.changes.map(([t,d,n,r])=>[about(t,[n,...(r||[])]),d,n,r||[]]);
 // How long a question waits: the day this page first saw it.
 const was=new Map((old.board?.asks||[]).map(a=>[a.title,a.since]));now.board?.asks.forEach(a=>{a.since??=was.get(a.title)||new Date().toISOString()});
 now.complete=!Object.keys(now.problems).some(x=>x!=='board');
 now.people=Object.fromEntries(Object.entries(people).map(([k,v])=>[k,[...v].filter(x=>x>=from).sort()]).filter(([,v])=>v.length));

 return now
}
// Does this key open the owner's GitHub? With projects on the page it has to see one of them, without any it only has to be a real key.
export async function works(token,projects,data,request=fetch){
 if(projects.some(p=>p.repo))return Object.values(data.projects).some(x=>x.ok);
 return reader(token,request)('/user').then(x=>!!x.login,()=>false)
}
export async function readAll(projects,feed,token,options,request=fetch){
 const get=reader(token,request),out={};let owner=options.owner||feed.owner;
 if(!owner)try{owner=(await get('/user')).login}catch{}
 options={...options,owner};
 await Promise.all(projects.map(async p=>{out[p.id]=await readProject(p,feed.projects?.[p.id],get,options)}));
 const pcs=await readPcs(projects,feed.pcs,get,owner);
 let others=feed.others||[];
 try{others=(await get('/user/repos?affiliation=owner&sort=pushed&per_page=100')).filter(x=>!x.archived&&!x.fork).map(x=>x.name).slice(0,100)}catch{}
 return {checked:new Date().toISOString(),owner,projects:out,others,pcs}
}
