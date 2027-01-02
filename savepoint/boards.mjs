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
 // An issue that is named above or under a point belongs to it as well.
 for(const x of items)x.all=new Set(x.lines.flatMap(numbers));
 for(const x of items.toReversed())if(x.up)for(const n of x.all)x.up.all.add(n);
 for(const x of items){for(let y=x.up;y;y=y.up)for(const n of numbers(y.lines[0]))x.all.add(n)}
 for(const x of items)lines[x.at]=behind(lines[x.at],[...x.all]);
 return {raw:lines.join('\n'),quiet:items.filter(x=>x.on).flatMap(x=>x.lines.flatMap(numbers))}
}
// Board text in plain words: no links, issue numbers, code, commit names or folders of a PC.
export function plain(v,issues=false){
 v=even(v);const x=v.replace(/(?<![\w./-])[\w.-]+\/[\w.-]+(?=#\d)/g,'').replace(/\(?`?docs\/milestones\.md`?\)?/g,'the milestones page').replace(/!?\[([^\]]+)\]\([^)]+\)/g,'$1').replace(/https?:\/\/\S+/g,'').replace(/\*\*|`/g,'')
 .replace(/\b[A-Za-z]:[\\/]\S+/g,'')
 .replace(/\(\s*(?:[Ss]ee\s+)?#\d+(?:\s*(?:,|and|&)\s*#\d+)*\s*\)/g,'').replace(/#(\d+)\b/g,issues?'issue $1':'#$1').replace(/,?\s*\b(?:in|see|at|on|with)\s+#\d+(?:\s*(?:,|and|&)\s*#\d+)*/gi,'').replace(/#\d+\b/g,'')
 .replace(/\b(?=[0-9a-f]*\d)(?=[0-9a-f]*[a-f])[0-9a-f]{7,40}\b/g,'').replace(/\(\s*[,;]*\s*\)/g,'')
 .replace(/\s+/g,' ').replace(/\s+([.,;:?!)])/g,'$1').replace(/,{2,}/g,',').replace(/, (and,? )(?=and\b)/g,' ').replace(/^[\s.,;:|]+/,'').trim(),short=x.slice(0,650);
 return (MARK.test(x)||MARK.test(v))&&!MARK.test(short)?short.slice(0,640)+' (private)':short
}
// A link or a commit that was taken out can leave its "at" or "to" behind: "In play at 1a2b3c4". Only for notes on a job, never for a title: what is
// hidden on stream is known by its title.
const LOOSE=/[\s,;:]*\b(?:at|to|in|on|from|with|by|see|and)[.,;:]*$/i;
const remark=raw=>{const x=plain(raw||'');return LOOSE.test(x)&&!LOOSE.test(even(raw).replace(/[\s.,;:)]+$/,''))?x.replace(LOOSE,''):x};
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
 const issue=number(raw);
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
// Every issue and pull request a text names, however it's written: "#12", "GH-12", "issue 12", "somebody/kit#12" or its address. One with a project in
// front is given as "somebody/kit#12": it can be in another project than the one that names it.
const NAMED=/(?:(?<![A-Za-z0-9])github\.com\/([\w.-]+\/[\w.-]+)\/(?:issues|pull)\/|(?<![A-Za-z0-9./-])_*([A-Za-z0-9.-][\w.-]*\/[\w.-]+)#|#|(?<![A-Za-z0-9])GH-|\/(?:issues|pull)\/|(?<![A-Za-z0-9])(?:issues?|PRs?|pull requests?)\s+(?=\d))(\d+)(?![A-Za-z0-9])/gi;
// The words of a link to another project say the same number as its address: "[#12](https://github.com/somebody/kit/issues/12)".
const TWICE=/\[[*_`~]*#(\d+)[*_`~]*\](?=\(\s*<?[^)\s]*github\.com\/[\w.-]+\/[\w.-]+\/(?:issues|pull)\/\1(?!\d))/gi;
const numbers=x=>[...new Set([...String(x||'').replace(TWICE,'').matchAll(NAMED)].map(m=>m[1]||m[2]?(m[1]||m[2]).toLowerCase()+'#'+m[3]:+m[3]))];
const number=x=>numbers(x).find(n=>typeof n==='number');
// Puts numbers behind a line as "(#12)", for what is said above it or under it. They never show.
const behind=(line,all)=>{const has=numbers(line),more=all.filter(x=>!has.includes(x));return more.length?`${line} (${more.map(x=>typeof x==='number'?'#'+x:x).join(', ')})`:line};
export const word=x=>String(x||'').toLowerCase().replace(/[^\p{L}\p{N}]+/gu,' ').trim();
// A T3 Code thread link, as its "Copy link" gives it.
export const chat=x=>/^https:\/\/app\.t3\.codes\/(?:threads\/)?[\w.~%-]+\/[\w.~%-]+$/.test(x||'')?x:undefined;
export function parseBoard(raw,issues=[]){
 const lines=raw.replaceAll('\r','').split('\n');
 const all=carryMarks(raw);raw=all.raw;
 const s={};let at='',waiting;
 for(const [i,line] of raw.split('\n').entries()){
  if(line.startsWith('## ')){at=line.slice(3).trim().toLowerCase().replace(/^waiting on .+$/,'waiting');if(Object.hasOwn(s,at))throw Error('format');s[at]='';if(at==='waiting')waiting=i}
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
 const tested=rows(s['waiting for test']||''),table=[...rows(s['doing now']),...tested].filter(r=>!none(plain(r[0]))),where=n=>chatOf(table.find(r=>n&&numbers(r[0]+' '+(r[1]||'')).includes(n))?.[4]);
 // A current job can mention the last build sent. Only older boards without
 // a test queue need delivery wording to distinguish the two states.
 function jobState(row){
  if(/\b(paused|parked|on hold)\b/i.test(row[1]))return 'hold';
  if(Object.hasOwn(s,'waiting for test'))return tested.includes(row)?'sent':'open';
  return /\b(sent|delivered)\b/i.test(row[1])?'sent':'open'
 }
 const link=(issue,url)=>({...(issue&&{issue}),...(url&&{chat:url})});
 // Match by line, before the display text loses links, numbers and extra paragraphs.
 const context=[],asks=[];
 for(const [i,line] of s.waiting.split('\n').entries()){
  const x=line.match(/^[ \t]*[-*] \[ \] (.+)/)?.[1];if(!x||none(plain(x)))continue;
  const a=parseAsk(x),at=waiting+1+i,parts=[lines[at].replace(/^\s*[-*] \[ \] /,'')];
  for(let j=at+1;j<lines.length&&!/^(?:#|\s*[-*] \[[ x]\] )/i.test(lines[j]);j++)parts.push(lines[j]);
  const source=parts.join('\n').trim(),direct=source.match(/https:\/\/app\.t3\.codes\/[^\s)>]+/)?.[0];
  asks.push({...a,all:plain(x),...link(a.issue,chat(direct)||where(a.issue)),...of(x,a.issue)});
  const related=numbers(source).filter(Number.isSafeInteger).map(n=>{
   const issue=issues.find(y=>y.number===n),body=issue?.body||'';
   const goal=body.match(/^goal:\s*(.+)/im)?.[1]||body.split(/\r?\n\s*\r?\n/).find(t=>t.trim()&&!/^Follow /i.test(t));
   return {n,title:plain(issue?.title),summary:plain(goal).slice(0,400)}
  });
  context.push({source,related})
 }
 // Every number on a line with the owner's mark, in any part of the board. What has that number stays private under any name.
 const quiet=[...new Set([...all.quiet,...raw.split('\n').filter(x=>MARK.test(x)).flatMap(numbers)])],aim=numbers(goal.split('\n').filter(x=>!/^\s*[-*] /.test(x)).join('\n'));
 return {focus,...(aim.length&&{of:aim}),...(quiet.length&&{quiet}),...(session&&{session}),...(lead&&{lead}),paused:/\b(on hold|paused)\b/i.test(note)||/\bgame is on hold\b/i.test(focus),
  steps:[...goal.matchAll(/^[ \t]*[-*] \[([ x])\] (.+)/gim)].map(m=>({done:m[1]!==' ',title:plain(m[2]),...of(m[2])})),
  asks,context,waiting:lines[waiting]?.slice(3),
  jobs:table.map(r=>({title:jobName(r[0]),...link(number(r[0])||number(r[1]),chatOf(r[4])),
   assignment:{worker:plain(r[4]||'').slice(0,90),status:remark(r[1]),next:remark(r[2])},
   state:jobState(r),secret:marked(r),...of(r.join(' '),number(r[0])||number(r[1]))})),
  next:list(s.next,/^[ \t]*\d+[.)] (.+)/gm).map(plain),
  done:rows(s.done).filter(r=>!none(plain(r[1]||''))).map(r=>[withMark(jobName(r[1]),marked(r)),plain(r[0]),...(n=>n.length>1?[n[0],n]:n)(numbers([...r.slice(1),r[0]].join(' ')))])}
}
// The numbers in a line are kept beside it, so what is private stays so here too.
const about=raw=>{const n=numbers(raw);return n.length?[n]:[]},of=(raw,own)=>{const n=numbers(raw).filter(x=>x!==own);return n.length?{of:n}:{}};
export const parseMilestones=raw=>{
 const lines=raw.split(/^## /m)[0],head=lines.split('\n').find(x=>x.trim().startsWith('|'))||'',state=head.split('|').map(x=>x.trim().toLowerCase()).indexOf('state')-1;
 return rows(lines).filter(r=>/^\**\d+/.test(r[0])&&r[1]).map(r=>({title:withMark(plain(r[1]),marked(r)),can:plain(r[2]||''),done:state>0&&/^done\b/i.test(plain(r[state]||'')),...of(r.join(' '))}))
};
export const parseNews=raw=>raw.split('\n').map(x=>[x.split('|').map(plain),x]).filter(([x])=>x.length>1&&x[0]&&x[1]).slice(0,4).map(([x,line])=>[withMark(x[0],marked(x)),x[1],...about(line)]);
// For a project without a board: what its README, its changelog and its releases say.
// A mark that would be cut off comes back at the end.
const cut=(x,n)=>{if(x.length<=n)return x;const to=n=>x.slice(0,n-1).replace(/\s+\S*$/,'')+'…',short=to(n);return MARK.test(x)&&!MARK.test(short)?to(n-10)+' (private)':short},isVersion=x=>/^(?:version |v)?\d+(?:\.\d+)+\b/i.test(x);
// "**Meetings:** records the call" gives its name and the rest. Without bold words, the first sentence and the rest.
const point=(raw,version='')=>{const on=marked([raw]),[title,more]=split(raw,version);return [withMark(title,on),more,...about(raw)]};
function split(raw,version){
 const bold=raw.match(/^\*\*(.+?)\*\*[:,.]?\s*(.*)$/),lead=bold&&plain(bold[1]).replace(/[:.,]$/,'');
 if(bold&&bold[2]&&!isVersion(lead))return [lead,cut(plain(bold[2]),220).replace(/^[a-z]/,c=>c.toUpperCase())];
 const all=plain(bold&&isVersion(lead)?bold[2]:raw),v=bold&&isVersion(lead)?'Version '+lead.replace(/^(version |v)/i,''):version,end=all.search(/[.:!?]\s+(?=[A-Z"“])/);
 return end>12&&end<130?[all.slice(0,end+1).replace(/[.:]$/,''),[cut(all.slice(end+1).trim(),220),v].filter(Boolean).join(' ')]:[cut(all,170).replace(/\.$/,''),v]
}
// A mark in a heading counts for all that is under it, and one on a point for its other lines. The same for an issue that is named there. Gives the text
// with the mark and the numbers on each of those points.
// How deep a heading is: "## x", one with a line under it, or an HTML one. 0 when it's none.
function headOf(line,next){
 const head=line.match(/^ {0,3}(#{1,6})\s/)||line.match(/^\s*<h([1-6])[\s>]/i);if(head)return +head[1]||head[1].length;
 const under=line.trim()&&!/^\s*([-*+>|#]|\d+[.)] )/.test(line)&&(next||'').match(/^ {0,3}(=+|-{2,})\s*$/);return under?under[1][0]==='='?1:2:0
}
// All the words of a heading, also when it takes more than one line.
function headText(all,i){
 let from=i,to=i;if(/^\s*<h[1-6]/i.test(all[i]))while(to<all.length-1&&!/<\/h[1-6]/i.test(all[to]))to++;
 else if(!/^ {0,3}#/.test(all[i]))while(from&&all[from-1].trim()&&!/^ {0,3}(#|=+\s*$|-{2,}\s*$)/.test(all[from-1]))from--;
 return all.slice(from,to+1).join(' ')
}
const FENCE=/^\s*(```|~~~)/;
function underMarks(raw){
 const open=[];let start=true,code=false;
 return carryMarks(even(raw.replaceAll('\r','')).split('\n').map((line,i,all)=>{
  if(FENCE.test(line))code=!code;
  const deep=!code&&headOf(line,all[i+1]);
  if(deep){while(open.length&&open.at(-1)[0]>=deep)open.pop();open.push([deep,MARK.test(headText(all,i)),numbers(headText(all,i))]);start=true;return line}
  if(!line.trim()){start=true;return line}
  const first=start||/^\s*([-*+]|\d+[.)]) /.test(line);start=false;
  return code||!first?line:behind(open.some(x=>x[1])&&!MARK.test(line)?line+' (private)':line,[...new Set(open.flatMap(x=>x[2]))])
 }).join('\n')).raw
}
// Where a picture in a README is in the project: "./docs/My%20shot.png" is docs/My shot.png.
const inProject=x=>{try{return decodeURIComponent(new URL(x,'https://here/').pathname).slice(1)}catch{return x}};
// Every picture named in a part of the README that has a mark, however it's written there. A part goes from one heading to the next, and one under
// a private heading is private too. So a picture is only used when nothing around it says otherwise.
function quietPictures(raw){
 const text=even(raw.replaceAll('\r','')),refs=Object.fromEntries([...text.matchAll(/^ {0,3}\[([^\]]+)\]:\s*(?:<([^>]+)>|(\S+))/gm)].map(m=>[m[1].toLowerCase(),m[2]||m[3]])),open=[],parts=[''];let code=false;
 text.split('\n').forEach((line,i,all)=>{
  if(FENCE.test(line))code=!code;const deep=!code&&headOf(line,all[i+1]);
  if(deep){while(open.length&&open.at(-1)[0]>=deep)open.pop();open.push([deep,MARK.test(headText(all,i))]);parts.push(open.some(x=>x[1])?'(private)\n':'')}
  parts[parts.length-1]+=line+'\n'
 });
 const all=(x,re)=>[...x.matchAll(re)].map(m=>m[1]);
 return [...new Set([...parts,...(text.match(/<details[\s\S]*?(?:<\/details>|$)/gi)||[])].filter(x=>MARK.test(x)).flatMap(x=>[...all(x,/([^\s()<>"'[\]=]+\.(?:png|jpe?g|webp|gif|svg|ico)\b)/gi),...all(x,/\]\(\s*<([^>]+)>/g),...all(x,/\]\(\s*((?:[^()\s]|\([^()]*\))+)/g),...all(x,/\bsrc\s*=\s*"([^"]+)"/gi),...all(x,/\bsrc\s*=\s*'([^']+)'/gi),
  ...[...x.matchAll(/!\[([^\]]*)\](?:\[([^\]]*)\])?(?!\()/g)].map(m=>refs[(m[2]||m[1]).toLowerCase()]).filter(Boolean)]).map(inProject))]
}
// Bullets with the lines that belong to them, outside code.
const bullets=raw=>{const out=[];let on=false;for(const l of raw.replaceAll('\r','').replace(/```[\s\S]*?(```|$)/g,'').split('\n')){const m=l.match(/^[-*+] (?!\[[ x]\])(.+)/);if(m){out.push(m[1]);on=true}else if(on&&/^ {2,}\S/.test(l)&&!/^\s+[-*+] /.test(l))out[out.length-1]+=' '+l.trim();else on=false}return out};
export function parseReadme(raw){
 const body=underMarks(raw).replace(/<!--[\s\S]*?-->/g,'').replace(/```[\s\S]*?(```|$)/g,'');
 // What it does, never how to install it or what is wrong with it.
 const parts=body.replace(/^.*\b(known to be wrong|known issues|not working|doesn['’]t work)\b.*:\s*\n+(?:[-*+] .*\n(?: +.*\n)*)+/gim,'').split(/^(?=#{1,6} )/m).filter(x=>!/^#{2,6} .*\b(known|issues?|problems?|limits?|missing|wrong|still|next|install|download|get it|start|set ?up|windows|mac|linux|build|run|develop\w*|work(ing)? on|contribut\w*|licen[cs]e|credits|updat\w*|rules|files|folders|where|good to know|for the ai|reports?)\b/i.test(x.split('\n')[0]));
 const intro=body.split(/\n\s*\n/).map(x=>x.trim()).find(x=>x&&!/^(#|[-*+] |\||<|!\[|\[!\[|>|\d+\. )/.test(x))||'',how=/\b(download|install|npm|run |build|clone|open source|licen[cs]e|open|double-click)\b/i;
 const lists=parts.map(x=>bullets(x).filter(b=>!/^.{0,50}(\w\.(m?js|ts|py|css|html|cs|rs|json|md)\b|\w\/`)/.test(b))).filter(l=>l.length>2),points=(lists.find(l=>l.filter(x=>how.test(x.slice(0,40))).length<l.length/3)||[]).filter(x=>!/^\*{0,2}(download|install)/i.test(x)).slice(0,8).map(x=>point(x)).filter(x=>x[0]);
 const pictures=[...body.matchAll(/!\[[^\]]*\]\(<?([^)\s>]+)/g),...body.matchAll(/<img[^>]+src="([^"]+)"/gi)].map(m=>m[1]).filter(x=>x&&!/^[a-z]+:/i.test(x)).map(inProject);
 const quiet=quietPictures(raw),said=cut(plain(intro.replace(/\n/g,' ')),400);return {...of(intro),head:withMark(said.match(/^.+?[.!?](?= |$)/)?.[0]||said,MARK.test(said)),intro:said,points,pictures:pictures.filter(x=>!quiet.includes(x)),...(quiet.length&&{quiet})}
}
const SMALL=/download|windows may show|run anyway|unzip|protected your pc|^full changelog/i;
export function parseChangelog(raw){
 const out=[];
 for(const part of underMarks(raw).split(/^#{1,3} /m)){
  const [head,...rest]=part.split('\n'),name=plain(head).replace(/[[\]]/g,''),version=isVersion(name)?'Version '+name.replace(/^(version |v)/i,''):/^\d{4}-\d\d/.test(name)?name:'';
  let once=version;for(const b of bullets(rest.length?rest.join('\n'):part))if(!SMALL.test(b)&&out.length<6){out.push(point(b,once));once=''}
 }
 return out.filter(x=>x[0])
}
export const parseRoadmap=raw=>[...underMarks(raw).matchAll(/^[-*] \[([ x])\] (.+)/gim)].slice(0,12).map(m=>({title:cut(plain(m[2]),90),can:'',done:m[1]!==' ',...of(m[2])})).filter(x=>x.title);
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

// GitHub doesn't count a question whose answer is still the same, so the last answers stay here.
export function reader(token,request=fetch,known=new Map()){
 return async(path,kind='json')=>{
  if(!token)throw Error('setup');
  const old=kind!=='file'&&known.get(kind+path);let r;
  try{r=await request('https://api.github.com'+path,{method:'GET',redirect:kind==='file'||kind==='text'?'error':'follow',signal:AbortSignal.timeout(12000),
   headers:{Authorization:'Bearer '+token,Accept:kind==='json'||kind==='page'?'application/vnd.github+json':'application/vnd.github.raw','User-Agent':'progress-page',...(old&&{'If-None-Match':old.tag})}})}
  catch{throw Error('network')}
  if(old&&r.status===304){known.delete(kind+path);known.set(kind+path,old);return structuredClone(old.data)}
  if(!r.ok)throw Error(r.status===404||r.status===410&&/\/issues\/\d+$/.test(path)?'missing':r.status===429||r.headers?.get('x-ratelimit-remaining')==='0'?'busy':[401,403].includes(r.status)?'access':'network');
  if(kind==='file')return Buffer.from(await r.arrayBuffer());
  const data=kind==='page'?{list:await r.json(),next:r.headers?.get('link')?.match(/<https:\/\/api\.github\.com([^>]+)>;\s*rel="next"/)?.[1]}:kind==='json'?await r.json():await r.text(),tag=r.headers?.get('etag');
  // A question with a time in it never comes back the same, and the list of all files is big.
  if(tag&&!/[?&]since=|\/git\/trees\//.test(path)){known.set(kind+path,{tag,data});if(known.size>1500)known.delete(known.keys().next().value);return structuredClone(data)}
  return data
 }
}
// What a picture really is, by its first bytes. A drawing in text (SVG) only counts as an icon.
export const kindOf=(b,icon)=>b[0]===0xff&&b[1]===0xd8?'jpg':b.subarray(0,4).toString('hex')==='89504e47'?'png':b.subarray(0,4).toString()==='RIFF'&&b.subarray(8,12).toString()==='WEBP'?'webp':icon&&b.subarray(0,4).toString('hex')==='00000100'?'ico':icon&&/<svg[\s>]/.test(b.subarray(0,2000).toString())?'svg':undefined;
// The best pictures among all files of a project: what its README shows, then screenshots by their name. Never test files or game textures.
const AWAY=/(^|\/)(\.[^/]+|tests?|__tests__|fixtures?|node_modules|vendor|content|textures?|sprites?|third.?party|starter|dist|build)\//i,MAX=3e6;
const nice=x=>(/showcase|screen|hero|preview|\bog\b|cover|banner|home|today/i.test(x)?2:0)-(/phone|mobile|before|small|thumb/i.test(x)?1:0);
export function findPictures(files,readme=[]){
 const good=files.filter(f=>/\.(png|jpe?g|webp)$/i.test(f.path)&&f.size>12000&&f.size<MAX&&!AWAY.test(f.path)&&!/icon|logo|favicon|badge|tile|square|splash|\bsign\b/i.test(f.path));
 const value=f=>readme.includes(f.path)?9:/showcase|screen|hero|preview|\bog\b|cover|banner|\bshots?\b|panels|demo|desktop-|phone-/i.test(f.path)?3+nice(f.path):0;
 return good.map(f=>[value(f),f]).filter(x=>x[0]).sort((a,b)=>b[0]-a[0]||a[1].path.localeCompare(b[1].path)).slice(0,6).map(x=>x[1])
}
export function findIcon(files){
 const value=f=>{const x=f.path.toLowerCase(),n=x.split('/').at(-1);if(AWAY.test(f.path)||f.size>6e5||!/\.(png|svg|ico)$/.test(n)||!/icon|logo|favicon|^app\.ico$/.test(n)||/maskable|dark|light|header|menu/.test(n))return 0;
  return (/icon-?512|512x512/.test(n)?9:/apple-touch|icon-?192|128x128@2x/.test(n)?8:/^icon\.png$/.test(n)&&f.size>2000?8:n==='icon.svg'?7:/\.svg$/.test(n)?6:/\.png$/.test(n)&&f.size>2000?5:/\.ico$/.test(n)?3:0)-x.split('/').length/10};
 return files.map(f=>[value(f),f]).filter(x=>x[0]>0).sort((a,b)=>b[0]-a[0])[0]?.[1]
}
// The picture a website shows when somebody shares its link. No key goes along, and only to a normal https address.
export async function sharePicture(home,request=fetch){
 const ok=u=>{try{const x=new URL(u);return x.protocol==='https:'&&!x.port&&/\.[a-z]{2,}$/i.test(x.hostname)&&!/\.(local|internal|home|lan)$/i.test(x.hostname)?x.href:null}catch{return null}};
 // One step at a time: where a page sends us on to is looked at before anything goes there.
 const load=async u=>{
  for(let step=0;step<5;step++){
   const at=ok(u);if(!at)return null;const r=await request(at,{redirect:'manual',signal:AbortSignal.timeout(9000)}),next=r.status>300&&r.status<400&&r.headers.get('location');
   if(!next)return r.ok?{r,at}:null;u=new URL(next,at).href
  }
  return null};
 try{
  const {r:page,at:from}=await load(home)||{};if(!page||!/html/.test(page.headers.get('content-type')||''))return;
  const tag=(await page.text()).slice(0,4e5).match(/<meta[^>]+(?:property|name)=["'](?:og:image|twitter:image)["'][^>]*>/i)?.[0],at=tag?.match(/content=["']([^"']+)/i)?.[1];
  const r=at&&(await load(new URL(at.replaceAll('&amp;','&'),from).href))?.r,data=r&&Buffer.from(await r.arrayBuffer());
  if(data&&data.length<MAX&&kindOf(data))return data
 }catch{}
}
// What a saved copy holds. A copy from before gets read in full once: what identifies a finished change has become stricter since.
export const MADE=11;
// Everything of a project that has words from GitHub in it.
export const WORDS=['board','todo','pulls','drafts','releases','news','milestones','about','changes','made','history','words'];
export const bare=t=>word(String(t||'').replace(MARK,''));
// All that is private: what has the mark, whatever names one of those in its title or its text, whatever names that one, and so on.
export function reach(links,marked,but=[]){
 const no=new Set(but),all=new Set([...marked].filter(x=>!no.has(x)));
 for(let size=-1;size<all.size;){size=all.size;for(const [n,...more] of links||[])if(!all.has(n)&&!no.has(n)&&more.some(l=>l?.some(x=>all.has(x))))all.add(n)}
 return all
}
// Puts the mark on everything of a project that names something private, on every list with words. A private job on the board that gets a new name there is
// still the same one.
function settle(d,quiet,names){
 const is=(t,all)=>(all||[]).some(n=>quiet.has(n))||names.has(bare(t)),label=(t,all)=>withMark(t,is(t,all)),told=l=>l.map(([t,x,n])=>[label(t,n),x,...(n?[n]:[])]),plan=l=>l.map(x=>({...x,title:label(x.title,x.of)})),own=x=>is(x.title,[x.issue,...(x.of||[])])?{...x,secret:true}:x;
 for(const k of ['pulls','drafts'])if(d[k])d[k]=d[k].map(x=>({...x,title:label(x.title,[x.number,...(x.refs||[])])}));
 if(d.todo)d.todo=d.todo.map(x=>({...x,title:label(x.title,[x.issue,...(x.of||[])])})).slice(0,60);
 if(d.changes)d.changes=d.changes.map(([t,x,n,r])=>[label(t,[n,...(r||[])]),x,n,r||[]]);
 if(d.history)d.history=d.history.map(([t,x,n,r])=>[label(t,[n,...(r||[])]),x,...(r?[n,r]:n?[n]:[])]);
 if(d.news)d.news=told(d.news);if(d.milestones)d.milestones=plan(d.milestones);
 if(d.releases)d.releases=d.releases.map(x=>({...x,name:label(x.name,x.of)}));
 if(d.about)d.about={...d.about,line:label(d.about.line,d.about.lineOf),intro:label(d.about.intro,d.about.of),points:told(d.about.points||[])};
 if(d.board)d.board={...d.board,focus:label(d.board.focus||'',d.board.of),steps:plan(d.board.steps||[]),jobs:(d.board.jobs||[]).map(own),asks:(d.board.asks||[]).map(own)}
}
// The names of all that has the mark in a project's lists.
const marks=d=>[d.about?.line,d.about?.intro,d.board?.focus,...[...(d.news||[]),...(d.about?.points||[]),...(d.changes||[]),...(d.history||[])].map(x=>x[0]),...(d.releases||[]).map(x=>x.name),...[...(d.milestones||[]),...(d.board?.steps||[]),...(d.todo||[]),...(d.pulls||[]),...(d.drafts||[])].map(x=>x.title)].filter(x=>MARK.test(x||'')).map(bare).concat([...(d.board?.jobs||[]),...(d.board?.asks||[])].filter(x=>x.secret).map(x=>bare(x.title))).filter(Boolean);
// The name GitHub knows a project by, for "somebody/kit#12".
export const nameOf=(p,owner)=>p.repo?(p.repo.includes('/')?p.repo:owner+'/'+p.repo).toLowerCase():'';
const repoOf=x=>x.slice(0,x.lastIndexOf('#'));
// All names a project ever had on GitHub, kept for good: the first one stands for all of them.
const naming=(feed,projects,owner)=>{
 let all=(feed.called||[]).map(x=>[...x]);
 const join=(...x)=>{const names=[...new Set(x.filter(Boolean))],same=all.filter(g=>g.some(x=>names.includes(x)));if(names.length)all=[...all.filter(g=>!same.includes(g)),[...new Set([...same.flat(),...names])]]};
 for(const p of projects)if(p.repo)join(nameOf(p,owner),feed.projects?.[p.id]?.named);
 for(const [a,b] of feed.moved||[])join(a,b);
 return all
};
// One way to write a number, whichever project names it: "somebody/kit#12". What only looks like a project, as in "fix/doors#12", is a number of its own.
export const numbering=(feed,projects,owner,more=[])=>{
 const now=new Map(naming(feed,projects,owner).flatMap(g=>g.map(x=>[x,g[0]]))),mine=owner?owner.toLowerCase()+'/':'';
 const known=new Set([...now.keys(),...[...(feed.others||[]),...more].map(x=>nameOf({repo:x},owner)),...(feed.marked||[]).map(repoOf)]),first=x=>now.get(x)||x;
 return Object.assign((p,x)=>typeof x==='string'&&(known.has(repoOf(x))||mine&&x.startsWith(mine))?first(repoOf(x))+x.slice(x.lastIndexOf('#')):first(nameOf(p,owner))+'#'+String(x).split('#').at(-1),{first,again:x=>first(repoOf(x))+x.slice(x.lastIndexOf('#'))})
};
// One project can name private work of another one, so all of them are looked at together. What was private once stays so, also when its project is
// taken off the page.
function across(projects,out,feed,others,found,owner){
 // GitHub's own number of a project never changes, so a new name is known even when the project itself doesn't answer.
 const ids={...feed.ids},moved=[];for(const [id,name] of [...found.map(x=>[x.id,nameOf(x,owner)]),...projects.map(p=>[out[p.id]?.gid,out[p.id]?.named])])if(id&&name){if(ids[id]&&ids[id]!==name)moved.push([ids[id],name]);ids[id]??=name}
 const called=naming({called:feed.called,projects:feed.projects,moved},projects,owner),list=projects.filter(p=>p.repo&&out[p.id]),names={others,marked:feed.marked,projects:out,called},full=numbering(names,projects,owner);
 const marked=new Set([...(feed.marked||[]).map(full.again),...list.flatMap(p=>(out[p.id].quiet||[]).map(x=>full(p,x)))]);
 const all=reach([...list,...Object.keys(feed.away).map(repo=>({repo}))].flatMap(p=>((p.id?out[p.id]:feed.away[p.repo]).links||[]).map(([n,...more])=>[full(p,n),...more.map(l=>l.map(x=>full(p,x)))])),[...marked,...(feed.near||[]).map(full.again)]);
 for(const p of list){
  // The name of a private issue is private too, also on a line that doesn't have its number.
  const at=out[p.id];at.names=[...new Set([...(at.names||[]),...Object.entries(at.titles||{}).filter(([n,t])=>t&&all.has(full(p,+n))).map(x=>x[1])])];
  const d=out[p.id],quiet={has:x=>x!==undefined&&x!==null&&all.has(full(p,x))};settle(d,quiet,new Set(d.names));
  // What got a mark since the last full reading goes from the lists of that one as well.
  if(d.safe){d.safe={...d.safe};settle(d.safe,quiet,new Set([...(d.names||[]),...marks(d)]))}
 }
 return {marked:[...marked],near:[...all].filter(x=>!marked.has(x)),called:naming(names,projects,owner),ids}
}
// A project's own work is a plain number in all it says: "somebody/kit#12" and its address are "#12" there.
const atHome=(get,names)=>{
 const own=names.map(x=>x.replace(/[.]/g,'\\.')).join('|'),site=new RegExp(`(<?)(?:https?:\\/\\/)?(?:www\\.)?github\\.com\\/(?:${own})\\/(?:issues|pull)\\/(\\d+)(?:[/?#][^\\s)\\]>"'*]*)?>?`,'gi'),short=new RegExp(`(?<![A-Za-z0-9./-])(_*)(?:${own})(?=#\\d)`,'gi');
 const text=x=>typeof x==='string'?x.replace(site,(m,open,n)=>(m.endsWith('>')&&!open?'#'+n+'>':'#'+n)).replace(short,'$1'):x,one=x=>{if(!x||typeof x!=='object')return x;const y={...x};for(const k of ['title','body','name','tag_name','description','message'])if(typeof y[k]==='string')y[k]=text(y[k]);if(y.commit)y.commit=one(y.commit);return y};
 return Object.assign(async(...x)=>{const got=await get(...x);return typeof got==='string'?text(got):Array.isArray(got)?got.map(one):Buffer.isBuffer(got)||got instanceof Uint8Array?got:one(got)},{one})
};
// One project. What can't be read keeps its last good copy, and says why.
export async function readProject(p,old={},get,{zone,owner,savePicture,hasPicture=()=>true,request,called=[]}){
 const base=`/repos/${p.repo?.includes('/')?p.repo:owner+'/'+p.repo}`;let now={...old,problems:{}};
 if(!p.repo)return {...now,ok:false,problems:{repo:'none'}};
 let repo;
 try{repo=await get(base);get=atHome(get,[...new Set([...(called.find(g=>g.includes(nameOf(p,owner)))||[]),nameOf(p,owner),(repo.full_name||nameOf(p,owner)).toLowerCase()])]);repo=get.one(repo)}catch(e){return {...now,ok:false,problems:{repo:e.message}}}
 // A new repository can take a deleted one's name. Its work starts from scratch.
 if(repo.id&&old.gid&&repo.id!==old.gid){old={};now={problems:{}}}
 now.ok=true;if(repo.id)now.gid=repo.id;now.named=(repo.full_name||nameOf(p,owner)).toLowerCase();now.saved=repo.pushed_at;now.read=new Date().toISOString();now.home=/^https:\/\/[^\s"<>]+$/.test(repo.homepage||'')?repo.homepage:'';
 // With a board, the board tells what is going on. What is expected to have one and doesn't is read again as a project without.
 const teamed=!!(old.board||p.board&&!old.todo);now.team=teamed;
 // A game with a board has its own pages for what is new and for pictures. An app or a website with one still shows what its project holds.
 const lean=teamed&&p.kind==='Games';now.lean=lean;
 const from=day(Date.now()-40*864e5,zone),people=Object.fromEntries(Object.entries(old.people||{}).map(([k,v])=>[k,new Set(v)])),add=(who,t)=>(people[who]??=new Set()).add(day(t,zone));
 const part=async(name,fn)=>{try{now[name]=await fn()}catch(e){if(e.message==='missing'&&name!=='board'){delete now[name]}else now.problems[name]=e.message}};
 // hushed: the numbers of all issues with the owner's mark, open or closed, for whatever reason.
 // links: what each pull request names, in its title and in its text. GitHub has pull requests in its lists of issues too.
 const jobs=[],hushed=[],links=[];let listed=false;
 const titles={},note=list=>{for(const x of list){if(MARK.test(even(x.title))){hushed.push(x.number);heard.push(changeName(even(x.title)))}if(x.pull_request)link(x);else if(!/^(BOARD|DIRECTIONS|PCS) \|/.test(x.title))titles[x.number]=bare(changeName(x.title)),links.push([x.number,numbers(x.title),[]])}},link=x=>{if(MARK.test(even(x.title)))hushed.push(x.number);links.push([x.number,numbers(x.title),numbers(x.body)])};
 // The marks on a board count from the moment it's here, whatever fails after that.
 const heard=[],hear=raw=>{const all=carryMarks(raw||'');hushed.push(...all.quiet,...all.raw.split('\n').filter(x=>MARK.test(x)).flatMap(numbers));try{const b=parseBoard(raw||'');for(const x of b.jobs)if(x.issue)links.push([x.issue,[],x.of||[]]);for(const x of b.done)if(x[2])links.push([x[2],[],x[3]||[]]);heard.push(...[...b.jobs,...b.asks].filter(x=>x.secret).map(x=>x.title),...b.done.map(x=>x[0]).filter(t=>MARK.test(t)))}catch{}};
 // Only a complete look through open issues can retire a board. A missing page of issues is a failed read.
 jobs.push(part('board',async()=>{
  const isBoard=x=>x&&!x.pull_request&&x.state==='open'&&x.title?.startsWith('BOARD |'),open=[];let issue;
  if(Number.isSafeInteger(old.board?.issue))try{const x=await get(`${base}/issues/${old.board.issue}`);if(isBoard(x)){issue=x;hear(x.body)}}catch(e){if(e.message!=='missing')throw e}
  // Every open issue with the owner's mark counts, also one that never gets on the page, and also when the next hundred don't come.
  for(let page=1;repo.has_issues!==false;page++){if(page>100)throw Error('many');const x=await get(`${base}/issues?state=open&per_page=100&page=${page}`);issue??=x.find(isBoard);open.push(...x);note(x);for(const b of x)if(isBoard(b))hear(b.body);if(x.length<100)break}
  listed=true;
  if(!issue){now.todo=open.filter(x=>!x.pull_request&&!/^(BOARD|DIRECTIONS|PCS) \|/.test(x.title)).map(x=>({title:changeName(x.title),issue:x.number,...of(x.title,x.number),busy:!!x.assignees?.length||(x.labels||[]).some(l=>/progress|doing|building/i.test(l.name||l))}));return}
  const board=parseBoard(issue.body||'',open);delete now.todo;
  return {...board,game:/^\s*\**One page that says where this game is right now\./i.test(issue.body),issue:issue.number,updated:issue.updated_at}
 }));
 // Jobs whose own issue was closed as completed. The board keeps only its last few finished rows. Closing one saves nothing to Git, so look every
 // time, at everything since the last look. All the older ones come once, the oldest first, ten pages at a time: "back" is the page to go on with, 0 when
 // it's done. That order never changes, and the last page is read twice, so none is missed when one is opened again meanwhile.
 // Asking again from the same moment is free on GitHub, so that moment only moves on when something was closed.
 if(teamed||repo.has_issues!==false)jobs.push(part('closed',async()=>{
  const begun=new Date(Date.now()-3e5).toISOString(),list=[];let back=old.made===MADE?old.back??1:1;
  const pages=async(how,from,most)=>{let page=from;for(;page<from+most;page++){const x=await get(`${base}/issues?state=closed&${how}&per_page=100&page=${page}`);list.push(...x);note(x);if(x.length<100)return 0}return page-1};
  if(old.looked&&await pages('sort=updated&direction=desc&since='+old.looked,1,20))back=1;
  if(back)back=await pages('sort=created&direction=asc',back,10);
  Object.assign(now,{looked:old.looked&&!back&&!list.length?old.looked:begun,back});
  return list.filter(x=>!x.pull_request&&x.state_reason==='completed'&&!/^(BOARD|DIRECTIONS|PCS) \|/.test(x.title)).map(x=>[jobName(x.title.replace(/^\d{3}[A-Z]?\s*[|:]\s*/,'')),day(x.closed_at,zone),x.number,...about(x.title)])
 }));
 // Finished and waiting for a look. Drafts are still being worked on.
 jobs.push(part('pulls',async()=>{
  const list=await get(`${base}/pulls?state=open&per_page=50`),all=list.map(x=>({number:x.number,title:changeName(x.title),since:x.created_at,who:x.user?.login,refs:numbers(x.title),draft:!!x.draft}));
  list.forEach(link);now.drafts=all.filter(x=>x.draft);return all.filter(x=>!x.draft).map(({draft,...x})=>x)
 }));
 // GitHub's own milestones and releases change without a push, so they are looked at every time. Asking again costs nothing while they're the same.
 let shipped;const releases=()=>shipped??=get(`${base}/releases?per_page=5`),planned=async()=>(await get(`${base}/milestones?state=all&sort=due_on&direction=asc&per_page=20`).catch(e=>{if(e.message==='missing')return [];throw e})).sort((a,b)=>a.number-b.number).map(x=>({title:plain(x.title),can:plain(x.description||''),done:x.state==='closed',...of(x.title+' '+x.description)}));
 const fromReleases=async()=>(await releases()).filter(x=>!x.draft).slice(0,3).flatMap(x=>{const on=MARK.test(even(x.name))||MARK.test(even(x.tag_name));return parseChangelog(`## ${x.tag_name}\n${(x.body||'').replace(/^\*\*what['’]s new:?\*\*:?\s*/gim,'- ')}`).map(([t,more,n])=>[withMark(t,on),more,...(all=>all.length?[all]:[])([...new Set([...(n||[]),...numbers(x.name+' '+x.tag_name)])])])}).slice(0,6);
 jobs.push(part('releases',async()=>(await releases()).filter(x=>!x.draft&&x.published_at).map(x=>({name:plain(x.name||x.tag_name),tag:plain(x.tag_name),when:x.published_at,...of(x.name+' '+x.tag_name)}))));
 // The rest only changes when something is saved to GitHub.
 if(old.saved!==repo.pushed_at||!old.complete||old.made!==MADE||old.team!==teamed||old.lean!==lean||[...(old.pictures||[]),old.icon].some(x=>x&&!hasPicture(x))){
  // All files, only when something needs to be looked for. Also when there are too many for one answer: then it's the first part of them.
  let list;const files=()=>list??=get(`${base}/git/trees/${encodeURIComponent(repo.default_branch||'main')}?recursive=1`).then(x=>(x.tree||[]).filter(f=>f.type==='blob'));
  const text=path=>get(`${base}/contents/${path.split('/').map(encodeURIComponent).join('/')}`,'text'),maybe=x=>x.catch(e=>{if(e.message==='missing')return undefined;throw e});
  const named=async re=>(await files()).filter(f=>re.test(f.path)&&!AWAY.test(f.path)&&f.size<4e5).sort((a,b)=>a.path.length-b.path.length)[0]?.path;
  const readme=maybe(get(`${base}/readme`,'text')).then(x=>x===undefined?undefined:parseReadme(x));readme.catch(()=>{});
  jobs.push(part('about',async()=>{const x=await readme;return {intro:x?.intro||'',points:x?.points||[],...(x?.of&&{of:x.of}),head:x?.head||''}}));
  // The app team also has a manifest. Only the game team's counts here.
  jobs.push(part('gameTeam',async()=>{
   const raw=await maybe(text('.team/manifest.json'));if(!raw)return false;
   const team=JSON.parse(raw);return !!team?.version&&!Object.hasOwn(team,'app_files')
  }));
  jobs.push(part('milestones',async()=>{
   const own=await maybe(text('docs/milestones.md'));if(own!==undefined){now.plan='own';return parseMilestones(own)}
   const road=!lean&&await named(/^(docs\/)?roadmap\.md$/i);now.road=road?parseRoadmap(await text(road)):[];
   const all=await planned();now.plan='github';return all.length?all:now.road
  }));
  jobs.push(part('news',async()=>{
   now.told='own';const own=await maybe(text('Launcher/whats-new.txt'));if(own!==undefined)return parseNews(own);if(lean)return [];
   const log=await named(/^(docs\/)?(changelog|changes|whats-new)\.(md|txt)$/i),said=log?parseChangelog(await text(log)):[];if(said.length)return said;
   now.told='releases';return fromReleases()
  }));
  jobs.push(part('changes',async()=>{
   // Newest first, over a few pages when most of them were closed without a merge. A repo without merges shows its commits. A number in
   // a commit's text can be any issue, so it's never taken for the pull request it came from: that one stays unknown.
   const pulls=[];// A project without a board gets all of them once: they are its finished work.
   const all=!teamed&&(old.made!==MADE||old.team!==teamed||!old.history?.length);
   for(let page=1;page<=(all?20:5)&&(all||pulls.length<12);page++){const x=await get(`${base}/pulls?state=closed&sort=updated&direction=desc&per_page=50&page=${page}`);x.forEach(link);pulls.push(...x.filter(x=>x.merged_at).map(x=>[changeName(x.title),x.merged_at,x.number,numbers(x.title)]));if(x.length<50)break}
   const commits=pulls.length&&(teamed||pulls.length>11)?[]:(await get(`${base}/commits?per_page=${teamed?6:100}`)).filter(x=>x.parents.length<2&&!/^Merge /.test(x.commit.message)).map(x=>{return [changeName(x.commit.message),x.commit.committer.date,null,numbers(x.commit.message)]}).filter(x=>x[0]);
   const list=pulls.length&&teamed?pulls:[...pulls,...commits.filter(x=>!pulls.some(y=>word(y[0])===word(x[0])))];
   if(!teamed)now.past=list.map(([t,d,...x])=>[t,day(d,zone),...x]);
   now.made=MADE;return list.sort((a,b)=>b[1].localeCompare(a[1])).slice(0,12)
  }));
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
  if(savePicture){
   const keep=async(f,old,icon)=>{
    const was=(old||[]).find(x=>x.startsWith(`${p.id}-${f.sha.slice(0,12)}.`)&&hasPicture(x));if(was)return was;
    const data=await get(`${base}/contents/${f.path.split('/').map(encodeURIComponent).join('/')}`,'file'),kind=kindOf(data,icon);if(!kind)return;
    const name=`${p.id}-${f.sha.slice(0,12)}.${kind}`;savePicture(name,data);return name};
   // Which files the README keeps private. One from before that nobody knows the place of counts as private then. Without an answer nobody knows
   // which ones they are, so then all stays as it was.
   const SITE='the website',hush=async()=>{const quiet=(await readme)?.quiet;return path=>!!quiet&&path!==SITE&&(!path||quiet.some(q=>q===path||q.endsWith('/'+path)||path.endsWith('/'+q)))};
   jobs.push(part('pictures',async()=>{
    // First of all: one that is private by now goes, whatever comes or doesn't come after this. Without the README nobody knows which ones
    // are, so then the pictures from before stay.
    const secret=await hush(),calm=l=>l.filter(f=>!secret(f.path)),from={};now.pictures=(old.pictures||[]).filter(x=>!secret(old.from?.[x]));
    // The project's own showcase, else what looks like a screenshot, else what its website shows.
    let list=(await maybe(get(`${base}/contents/docs/showcase`))||[]).filter(x=>x.type==='file'&&/^\d\.(jpe?g|png|webp)$/.test(x.name)&&x.size<MAX).sort((a,b)=>a.name.localeCompare(b.name)).slice(0,6).map(x=>({...x,path:'docs/showcase/'+x.name}));
    list=calm(list);
    if(!list.length&&!lean)list=findPictures(calm(await files()),(await readme)?.pictures);
    const out=[];for(const f of list){const x=await keep(f,old.pictures);if(x&&!out.includes(x)){out.push(x);from[x]=f.path}}
    if(!out.length&&now.home){const data=await sharePicture(now.home,request);if(data){const name=`${p.id}-${createHash('sha256').update(data).digest('hex').slice(0,12)}.${kindOf(data)}`;savePicture(name,data);out.push(name);from[name]=SITE}else for(const x of old.pictures||[])if(old.from?.[x]===SITE&&hasPicture(x)&&!out.length){out.push(x);from[x]=SITE}}
    now.from=from;return out
   }));
   // A game with a board gets no new icon here, but one it has from before goes when it's private by now.
   jobs.push(part('icon',async()=>{const secret=await hush();if(old.icon&&secret(old.iconFrom))delete now.icon;if(lean)return now.icon;const f=findIcon((await files()).filter(f=>!secret(f.path))),x=f&&await keep(f,[old.icon].filter(Boolean),true);now.iconFrom=x?f.path:'';return x||undefined}));
  }
 }else{
  if(old.plan==='github')jobs.push(part('milestones',async()=>{const all=await planned();return all.length?all:old.road||[]}));
  if(old.told==='releases')jobs.push(part('news',fromReleases))
 }
 await Promise.all(jobs);
 // A private job that left the board, and nothing finished has its name or its number: it can be any of the new finished rows without a number.
 if(now.board&&now.board!==old.board){
  const had=new Set((old.board?.done||[]).map(x=>bare(x[0]))),fresh=now.board.done.filter(x=>!had.has(bare(x[0]))),left=x=>now.board.jobs.some(j=>x.issue?j.issue===x.issue:bare(j.title)===bare(x.title));
  if((old.board?.jobs||[]).some(x=>x.secret&&!left(x)&&!fresh.some(f=>bare(f[0])===bare(x.title)||x.issue&&[f[2],...(f[3]||[])].includes(x.issue)))){
   now.board.done=now.board.done.map(x=>x[2]||!fresh.includes(x)?x:[withMark(x[0],true),...x.slice(1)]);heard.push(...fresh.filter(x=>!x[2]).map(x=>x[0]))}
 }
 if(now.problems.activity&&repo.pushed_at)add(owner,repo.pushed_at);
 // Everything finished so far. It only grows, so what the board drops stays here.
 const today=day(Date.now(),zone);
 // "Dec 20" on a board means the last one there was.
 const iso=d=>{if(!/^[A-Z][a-z]{2,8} \d{1,2}$/.test(d))return d;const at=y=>{const t=new Date(`${d} ${y} 12:00 UTC`);return isNaN(t)?d:t.toISOString().slice(0,10)},x=at(+today.slice(0,4));return x>today&&x!==d?at(today.slice(0,4)-1):x};
 // What was marked private once stays private: when its issue is closed, whatever that one is called, and in the pull requests that belong to it.
 // Only what the owner marked counts here. What else belongs to it is worked out again every time, so it never grows by itself. A saved copy from
 // before there were names is searched once.
 const past0=old.names?{}:old,boards=[past0.board].filter(Boolean),before=[...(past0.history||[]),...(past0.changes||[]),...[...(past0.pulls||[]),...(past0.drafts||[]),...(past0.todo||[])].map(x=>[x.title,'',x.number||x.issue]),...boards.flatMap(b=>b.done||[])].filter(x=>MARK.test(x[0]));
 const finished=(now.closed||[]).filter(x=>MARK.test(x[0])),kept=[...before,...finished];
 now.quiet=[...new Set([...(old.quiet||[]),...hushed,...boards.flatMap(b=>[...(b.quiet||[]),...(b.jobs||[]).filter(j=>j.secret).map(j=>j.issue)]),...kept.map(x=>x[2])].filter(Boolean))];
 // What each of them names: in its title, or on the board or in a list of finished work, and in its text.
 const tied=new Map(),tie=(n,title,text)=>{if(!n)return;const x=tied.get(n)||[new Set(),new Set()];[title,text].forEach((l,i)=>l?.forEach(m=>m!==n&&x[i].add(m)));if(x[0].size+x[1].size)tied.set(n,x)};
 for(const x of [...(old.links||[]),...links])tie(...x);for(const x of [...(now.pulls||[]),...(now.drafts||[])])tie(x.number,x.refs);for(const x of [...(now.changes||[]),...(now.past||[]),...(old.history||[]),...(now.board?.done||[]),...(now.closed||[])])tie(x[2],x[3]);
 // An issue goes by its title, and by all that its row on the board names.
 for(const x of [...(now.board?.jobs||[]),...(now.todo||[])])tie(x.issue,x.of);
 now.links=[...tied].map(([n,x])=>[n,[...x[0]],[...x[1]]]);
 // Without a number it's known by its name, with or without the mark.
 now.names=[...new Set([...(old.names||[]),...[...heard,...boards.flatMap(b=>(b.jobs||[]).filter(j=>j.secret).map(j=>j.title)),...kept.map(x=>x[0])].map(bare).filter(Boolean)])];
 // Two lines with one name are the same work. The first one stays, with the numbers of both. A line without a number gets that of the issue with its name.
 const byName=new Map(Object.entries({...old.titles,...titles}).map(([n,t])=>[t,+n]));
 const lines=new Map();for(const [t,d,n,r] of [...(now.board?.done||[]).map(([t,d,...x])=>[t,iso(d),...x]),...(now.closed||[]),...(now.past||[]),...(old.history||[])].map(x=>x[2]||!byName.has(bare(x[0]))?x:[x[0],x[1],byName.get(bare(x[0]))]))if(t){
  const was=lines.get(bare(t));if(!was)lines.set(bare(t),r?[t,d,n,r]:n?[t,d,n]:[t,d]);else if(n&&!was[2])was.splice(2,2,n,...(r?[r]:[]));else if(n&&n!==was[2])was[3]=[...new Set([...(was[3]||[]),n,...(r||[])])].filter(x=>x!==was[2])}
 now.history=[...lines.values()].sort((a,b)=>String(b[1]).localeCompare(String(a[1]))).slice(0,5000);delete now.closed;delete now.past;
 // What GitHub says the project is counts at every reading, it changes without a push. Without it the README's first sentence is used.
 now.words=repo.description||'';if(now.about||plain(now.words))now.about={intro:'',points:[],...now.about,...(plain(now.words)?{line:plain(now.words),lineOf:numbers(now.words)}:now.about?.head!==undefined?{line:now.about.head,lineOf:now.about.of||[]}:{})};
 // Without all issues, open and closed, nobody knows which of the new things are private. So until a full reading works again, viewers get these
 // lists as they were at the last one: "safe". The owner always sees the newest. When there never was one, viewers get none of them.
 now.whole=listed&&!now.back&&!now.problems.closed;now.titles=now.whole?titles:{...old.titles,...titles};
 if(now.whole)delete now.safe;else{
  now.safe={...(old.whole===false?old.safe:Object.fromEntries(WORDS.filter(k=>k in old).map(k=>[k,old[k]])))};
  // What GitHub says it is has changed since: that is known, whatever else didn't come.
  if(now.safe.about&&'words' in now.safe&&now.safe.words!==now.words)now.safe.about={...now.safe.about,line:''};
 }
 // How long a question waits: the day this page first saw it.
 const was=new Map((old.board?.asks||[]).map(a=>[a.title,a.since]));now.board?.asks.forEach(a=>{a.since??=was.get(a.title)||new Date().toISOString()});
 now.complete=now.whole&&!Object.keys(now.problems).length;
 now.people=Object.fromEntries(Object.entries(people).map(([k,v])=>[k,[...v].filter(x=>x>=from).sort()]).filter(([,v])=>v.length));

 return now
}
// Does this key open the owner's GitHub? With projects on the page it has to see one of them, without any it only has to be a real key.
export async function works(token,projects,data,request=fetch){
 if(projects.some(p=>p.repo))return projects.some(p=>data.projects[p.id]?.ok);
 return reader(token,request)('/user').then(x=>!!x.login,()=>false)
}
// Pictures from one place for many projects, like the folder of the owner's website: "kit-list-home.webp" belongs to the project kit-list.
// Each picture belongs to one project, the one with the longest name that fits: "kit-pro-1.webp" is kit-pro's, never kit's.
async function readGallery(gallery,projects,others,out,feed,get,{owner,savePicture,hasPicture=()=>true}){
 if(!gallery?.repo||!savePicture)return;
 const base=`/repos/${gallery.repo.includes('/')?gallery.repo:owner+'/'+gallery.repo}/contents/${gallery.folder||'images'}`;
 let files;try{files=(await get(base)).filter(x=>x.type==='file'&&x.size<MAX&&/\.(jpe?g|png|webp)$/i.test(x.name))}catch{}
 const startOf=p=>(p.look||p.repo||'').split('/').at(-1).toLowerCase(),starts=[...new Set([...projects.map(startOf),...others.map(x=>x.toLowerCase())])].filter(Boolean).sort((a,b)=>b.length-a.length);
 const whose=f=>starts.find(s=>f.name.toLowerCase().startsWith(s+'-'));
 // No list of files: each project keeps only what is known to be its own.
 if(!files){for(const p of projects){const d=out[p.id],start=startOf(p);if(d?.gallery)d.gallery=d.gallery.filter(x=>d.galleryFrom?.[x]&&whose({name:d.galleryFrom[x]})===start)}return}
 for(const p of projects){
  // Which file each picture came from: one that doesn't come now keeps the picture it had, and only that one.
  const start=startOf(p),was=feed.projects?.[p.id]?.gallery||[],from=feed.projects?.[p.id]?.galleryFrom||{},list=[],now={},add=(x,f)=>{list.push(x);now[x]=f.name};if(!start||!out[p.id])continue;
  for(const f of files.filter(f=>whose(f)===start).sort((a,b)=>nice(b.name)-nice(a.name)||a.name.localeCompare(b.name)).slice(0,6)){
   const old=was.find(x=>x.startsWith(`${p.id}-${f.sha.slice(0,12)}.`)&&hasPicture(x));if(old){add(old,f);continue}
   try{const data=await get(`${base}/${encodeURIComponent(f.name)}`,'file'),kind=kindOf(data);if(kind){const name=`${p.id}-${f.sha.slice(0,12)}.${kind}`;savePicture(name,data);add(name,f)}}catch{const x=was.find(x=>from[x]===f.name&&hasPicture(x)&&!list.includes(x));if(x)add(x,f)}
  }
  out[p.id].gallery=list;out[p.id].galleryFrom=now
 }
}
const known=new Map();
export async function readAll(projects,feed,token,options,request=fetch){
 const get=reader(token,request,options.known||known),out={};let owner=options.owner||feed.owner;
 if(!owner)try{owner=(await get('/user')).login}catch{}
 options={...options,owner,request};
 let others=feed.others||[],found=[],inventory;
 try{
  const all=[];let next='/user/repos?affiliation=owner&sort=pushed&per_page=100';
  for(let page=0;next;page++){
   if(page>=100)throw Error('many');
   const part=await get(next,'page');all.push(...part.list);next=part.next
  }
  const active=all.filter(x=>!x.archived&&!x.fork);
  found=active.map(x=>({...(x.id&&{id:x.id}),repo:x.name,line:cut(plain(x.description||''),140),saved:x.pushed_at||x.created_at,game:/^(GDScript|ShaderLab|HLSL)$/.test(x.language||'')||(x.topics||[]).some(t=>/game/.test(t))}));
  others=active.map(x=>x.name);
  inventory=new Set(all.flatMap(x=>[x.id,x.name.toLowerCase()]).filter(Boolean))
 }catch{}
 // A newly discovered repo may belong to an existing game. Read each ID just once, with its repo.
 if(options.discover)projects=[...new Map([...projects,...options.discover({...feed,owner,found})].map(p=>[p.id,p])).values()];
 // What was private in a project that is taken off the page is kept, for when it comes back and for the others that name its work.
 const full=numbering(feed,projects,owner),at=p=>full.first(nameOf(p,owner)),here=new Set(projects.filter(p=>p.repo).map(at)),away={...feed.away};
 for(const [id,d] of Object.entries(feed.projects||{}))if(d.named&&!projects.some(p=>p.id===id)){const k=full.first(d.named);if(!here.has(k))away[k]={quiet:d.quiet||[],links:d.links||[],names:d.names||[]}}
 await Promise.all(projects.map(async p=>{out[p.id]=await readProject(p,feed.projects?.[p.id]||(p.repo&&away[at(p)])||undefined,get,{...options,called:feed.called})}));
 for(const k of here)delete away[k];
 const pcs=await readPcs(projects,feed.pcs,get,owner);
 // A 404 can mean lost access. Hide only previously read repos missing twice from both places.
 // Keep checking them so restored access brings back the same settings.
 for(const p of projects){
  const d=out[p.id],name=nameOf(p,owner);
  if(d.ok||inventory?.has(d.gid)||inventory?.has(name.split('/')[1]))delete d.absent;
  else if(inventory&&d.named&&owner&&name.startsWith(owner.toLowerCase()+'/')&&d.problems.repo==='missing')d.absent=Math.min(2,(d.absent||0)+1)
 }
 const {marked,near,called,ids}=across(projects,out,{...feed,away},others,found,owner);
 await readGallery(options.gallery,projects,others,out,feed,get,options);
 return {checked:new Date().toISOString(),owner,projects:out,others,found,pcs,marked,near,called,ids,away}
}
