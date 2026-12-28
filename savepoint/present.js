// The presenting view: a page or a board from the owner's notes, one slide at a time or as a whole.
// It shares $ and e with app.js. Everything from a note is escaped before it becomes part of the page.
let deck=null;const spot={};
const PAPER='#fbf8f1',FONT='Nunito,"Segoe UI",system-ui,sans-serif',pen=document.createElement('canvas').getContext('2d');
const colour=(x,or)=>/^(#[0-9a-f]{3,8}|[a-z]+)$/i.test(x||'')?x:or,num=x=>Number.isFinite(+x)?Math.round(x*100)/100:0;

// Words
const inline=s=>e(s).replace(/`([^`]+)`/g,'<code>$1</code>').replace(/!?\[\[([^\]|]+)(?:\|([^\]]+))?\]\]/g,(_,a,b)=>`<em class="ref">${b||a}</em>`)
 .replace(/!\[[^\]]*\]\([^)]*\)/g,'').replace(/\[([^\]]+)\]\((https:[^)\s]+)\)/g,'<a class="link" href="$2" target="_blank" rel="noopener noreferrer">$1</a>').replace(/\[([^\]]+)\]\([^)]*\)/g,'$1')
 .replace(/\*\*(.+?)\*\*/g,'<b>$1</b>').replace(/(^|[^\w*])\*([^*\s][^*]*?)\*(?!\w)/g,'$1<i>$2</i>').replace(/(^|\W)_([^_\s][^_]*?)_(?!\w)/g,'$1<i>$2</i>').replace(/==(.+?)==/g,'<mark>$1</mark>');
function words(md){
 const out=[],L=md.split('\n');let i=0;
 const item=/^(\s*)(?:[-*+]|(\d+)[.)])\s+(.*)$/;
 while(i<L.length){
  const l=L[i];
  if(!l.trim()){i++;continue}
  if(/^\s*(```|~~~)/.test(l)){const body=[];for(i++;i<L.length&&!/^\s*(```|~~~)/.test(L[i]);i++)body.push(L[i]);i++;out.push(`<pre>${e(body.join('\n'))}</pre>`);continue}
  const h=/^(#{1,6})\s+(.*)$/.exec(l);if(h){const n=Math.min(h[1].length+1,5);out.push(`<h${n}>${inline(h[2])}</h${n}>`);i++;continue}
  if(/^\s*([-*_])(\s*\1){2,}\s*$/.test(l)){out.push('<hr>');i++;continue}
  if(l.trim().startsWith('|')&&/^\s*\|?[\s:|-]*-[\s:|-]*$/.test(L[i+1]||'')){const rows=[];for(;i<L.length&&L[i].trim().startsWith('|');i++)rows.push(L[i].trim().replace(/^\||\|$/g,'').split(/(?<!\\)\|/));
   out.push(`<div class="wide"><table><tr>${rows[0].map(c=>`<th>${inline(c.trim())}</th>`).join('')}</tr>${rows.slice(2).map(r=>`<tr>${r.map(c=>`<td>${inline(c.trim())}</td>`).join('')}</tr>`).join('')}</table></div>`);continue}
  if(/^\s*>/.test(l)){const body=[];for(;i<L.length&&/^\s*>/.test(L[i]);i++)body.push(L[i].replace(/^\s*>\s?/,''));out.push(`<blockquote>${words(body.join('\n'))}</blockquote>`);continue}
  if(item.test(l)){const tag=item.exec(l)[2]?'ol':'ul',from=item.exec(l)[2];let h='';for(let m;i<L.length&&((m=item.exec(L[i]))||/^\s{2,}\S/.test(L[i]));i++)h+=m?`${h?'</li>':''}<li class="${m[1].length>1?'in':''}">${inline(m[3].replace(/^\[ \]/,'☐').replace(/^\[x\]/i,'☑'))}`:' '+inline(L[i].trim());
   out.push(`<${tag}${from>1?` start="${+from}"`:''}>${h}</li></${tag}>`);continue}
  const p=[];for(;i<L.length&&L[i].trim()&&!/^(#{1,6}\s|\s*>|\s*\||\s*(```|~~~))/.test(L[i])&&!(p.length&&item.test(L[i]));i++)p.push(L[i]);
  if(!p.length)p.push(L[i++]);
  out.push(`<p>${p.map(inline).join('<br>')}</p>`)
 }
 return out.join('')
}
// Cut at --- lines, or else before every heading down to the third level.
function cut(md){
 const L=md.split('\n'),rules=L.some((l,i)=>/^-{3,}\s*$/.test(l)&&!L[i-1]?.trim()),out=[];let part='',now={title:'',kicker:'',body:[]},fence=false;
 const push=()=>{if(now.title||now.body.join('').trim())out.push({...now,body:now.body.join('\n').trim()})};
 for(const l of L){
  if(/^\s*(```|~~~)/.test(l))fence=!fence;
  const h=!fence&&/^(#{1,3})\s+(.*)$/.exec(l);
  if(!fence&&rules&&/^-{3,}\s*$/.test(l)){push();now={title:'',kicker:'',body:[]}}
  else if(h&&(!rules||!now.title&&!now.body.join('').trim())){if(!rules)push();if(h[1].length<3)part=h[1].length===2?h[2]:'';now={title:h[2],kicker:h[1].length===3?part:'',big:h[1].length<3,body:[]}}
  else now.body.push(l)
 }
 push();return out
}
const bare=x=>x.toLowerCase().replace(/[^\p{L}\p{N}]+/gu,' ').replace(/^(the|a) /,'').trim();
// "07 · The bridge" finds the storyboard frame "07  The bridge", and "Anna, the pilot" finds "Anna".
function artFor(title){
 const n=/^\s*(\d+)\b/.exec(title)?.[1],t=bare(title);
 return deck.art.find(([name])=>n?+/^\s*(\d+)\b/.exec(name)?.[1]===+n:bare(name.split(/\s{2,}/).pop()).length>3&&(t+' ').startsWith(bare(name.split(/\s{2,}/).pop())+' '))?.[1]
}

// Boards. Shapes, words, arrows and pictures of a board, drawn as one picture that stays sharp at any size.
function shape(x){
 const w=num(x.width),h=num(x.height),X=num(x.x),Y=num(x.y),line=colour(x.strokeColor,'none'),fill=colour(x.backgroundColor,'none'),sw=num(x.strokeWidth)||1;
 const look=`stroke="${line}" stroke-width="${sw}" fill="${fill}"${x.strokeStyle==='dashed'?` stroke-dasharray="${sw*4} ${sw*3}"`:x.strokeStyle==='dotted'?` stroke-dasharray="${sw} ${sw*2}"`:''}`;
 let s='';
 if(x.type==='rectangle'){const r=x.roundness?Math.min(32,Math.min(w,h)/4):0;s=`<rect x="${X}" y="${Y}" width="${w}" height="${h}" rx="${r}" ${look}/>`}
 else if(x.type==='ellipse')s=`<ellipse cx="${X+w/2}" cy="${Y+h/2}" rx="${w/2}" ry="${h/2}" ${look}/>`;
 else if(x.type==='diamond')s=`<polygon points="${X+w/2},${Y} ${X+w},${Y+h/2} ${X+w/2},${Y+h} ${X},${Y+h/2}" ${look}/>`;
 else if(x.type==='image')s=x.fileId?`<image href="${e(deck.at)}/${e(encodeURIComponent(x.fileId))}" x="${X}" y="${Y}" width="${w}" height="${h}" preserveAspectRatio="xMidYMid slice"/>`:'';
 else if(['line','arrow','freedraw'].includes(x.type)&&Array.isArray(x.points)&&x.points.length>1){
  const P=x.points.map(p=>[X+num(p[0]),Y+num(p[1])]),closed=x.type==='line'&&fill!=='none';s=`<polyline points="${P.map(p=>p.join()).join(' ')}" ${closed?look:look.replace(/fill="[^"]*"/,'fill="none"')} stroke-linecap="round" stroke-linejoin="round"/>`;
  const head=(a,b)=>{const t=Math.atan2(b[1]-a[1],b[0]-a[0]),z=Math.max(14,sw*4);return `<polygon points="${[[0,0],[-z,z/2],[-z,-z/2]].map(([p,q])=>[num(b[0]+p*Math.cos(t)-q*Math.sin(t)),num(b[1]+p*Math.sin(t)+q*Math.cos(t))].join()).join(' ')}" fill="${line}" stroke="${line}" stroke-width="${sw/2}" stroke-linejoin="round"/>`};
  if(x.endArrowhead)s+=head(P.at(-2),P.at(-1));if(x.startArrowhead)s+=head(P[1],P[0])
 }else if(x.type==='text'){
  const f=num(x.fontSize)||20,lh=f*(num(x.lineHeight)||1.25),side=x.textAlign==='center'?['middle',w/2]:x.textAlign==='right'?['end',w]:['start',0];pen.font=f+'px '+FONT;
  s=String(x.text||'').split('\n').map((t,i)=>t.trim()?`<text x="${num(X+side[1])}" y="${num(Y+i*lh+(lh-f*1.35)/2+f)}" font-size="${f}" text-anchor="${side[0]}" fill="${line==='none'?'#1e1e1e':line}"${pen.measureText(t).width>w+2?` textLength="${w}" lengthAdjust="spacingAndGlyphs"`:''}>${e(t)}</text>`:'').join('')
 }
 const o=x.opacity<100?` opacity="${num(x.opacity)/100}"`:'',turn=x.angle?` transform="rotate(${num(x.angle*180/Math.PI)} ${X+w/2} ${Y+h/2})"`:'';
 return s&&(o||turn)?`<g${o}${turn}>${s}</g>`:s
}
const sheet=(list,b,more='',label='')=>`<svg class="sheet" viewBox="${b.map(num).join(' ')}" ${label?`role="img" aria-label="${e(label)}"`:''} style="aspect-ratio:${num(b[2])}/${num(b[3])}" font-family="${e(FONT)}"><rect x="${num(b[0])}" y="${num(b[1])}" width="${num(b[2])}" height="${num(b[3])}" fill="${PAPER}"/>${list.map(shape).join('')}${more}</svg>`;
function whole(b){
 const all=[...b.elements,...b.frames],x0=Math.min(...all.map(x=>x.x)),y0=Math.min(...all.map(x=>x.y)),x1=Math.max(...all.map(x=>x.x+(x.width||0))),y1=Math.max(...all.map(x=>x.y+(x.height||0))),m=(x1-x0)*.015;
 return sheet(b.elements,[x0-m,y0-m,x1-x0+2*m,y1-y0+2*m],b.frames.map((f,i)=>`<rect class="spot" data-slide="${deck.words.length+i}" tabindex="0" role="button" aria-label="${e(tidyName(f.name)||'Frame '+(i+1))}" x="${num(f.x)}" y="${num(f.y)}" width="${num(f.width)}" height="${num(f.height)}" rx="16"/>`).join(''))
}
const tidyName=x=>x.replace(/\s{2,}/g,' · ');

async function present(p,n,button){
 const link=p.links[n],at=`/api/page/${p.id}/${n}`;button?.setAttribute('aria-busy','true');let x;
 try{const r=await fetch(at,{signal:AbortSignal.timeout(20000)});if(!r.ok)throw 0;x=await r.json()}catch{x=null}
 button?.removeAttribute('aria-busy');
 if(air||S?.stream)return; // the page went on stream while this was loading
 if(!x||!x.text.trim()&&!x.board){if(button)button.textContent=x?'This page is empty':'Can’t open it right now';return}
 deck={at,name:link.name,project:p.name,url:link.url,art:x.art||[],board:x.board,text:x.text,words:cut(x.text),all:false};
 const frames=x.board?x.board.frames.length?x.board.frames.map(f=>({frame:f})):[{frame:null}]:[];
 deck.slides=[...deck.words,...frames];deck.i=Math.min(spot[at]||0,deck.slides.length-1);
 const d=$('#show');turnTo(deck.i);if(!d.open)d.showModal();$('#stage').focus()
}
function slide(x){
 if('frame' in x)return x.frame?sheet(deck.board.elements.filter(y=>y.frameId===x.frame.id),[x.frame.x,x.frame.y,x.frame.width,x.frame.height],'',tidyName(x.frame.name)):whole(deck.board);
 const next=deck.slides[deck.i+1],pic=artFor(x.title)||(x.big&&!x.body&&next?.title&&artFor(next.title));
 return `<article class="card ${pic?'pic':''} ${x.big?'opener':''}"><div>${x.kicker?`<p class="kick">${inline(x.kicker)}</p>`:''}${x.title?`<h2>${inline(x.title)}</h2>`:''}${words(x.body)}</div>${pic?`<img src="${e(pic)}" alt="">`:''}</article>`
}
function turnTo(i){
 if(!deck)return;const last=deck.slides.length-1;deck.i=spot[deck.at]=Math.max(0,Math.min(last,i));const x=deck.slides[deck.i],s=$('#stage');
 s.className=deck.all?deck.board?'all':'all text':'frame' in x?'one':'one text';
 s.innerHTML=deck.all?(deck.board?whole(deck.board):'')+(deck.text.trim()?`<article class="read">${words(deck.text)}</article>`:''):slide(x);s.scrollTop=0;
 $('#show-name').textContent=deck.project+' · '+deck.name;$('#show-at').textContent=deck.all?'':'frame' in x&&x.frame?tidyName(x.frame.name):'';
 $('#show-all').textContent=deck.all?'One by one':deck.board?'Whole board':'Whole page';$('#show-link').href=deck.url;$('#show-link').textContent=deck.url.startsWith('drift:')?'Open in Drift':'Open the note';
 $('#show-full').hidden=!document.fullscreenEnabled;$('#show-nav').hidden=deck.all;$('#show-back').disabled=!deck.i;$('#show-next').disabled=deck.i===last;$('#show-count').textContent=`${deck.i+1} of ${last+1}`;$('#show-bar').style.width=(deck.i+1)/(last+1)*100+'%'
}
$('#show').addEventListener('click',ev=>{
 const s=ev.target.closest('[data-slide]');if(s){deck.all=false;return turnTo(+s.dataset.slide)}
 const id=ev.target.closest('button')?.id;
 if(id==='show-close')$('#show').close();else if(id==='show-back')turnTo(deck.i-1);else if(id==='show-next')turnTo(deck.i+1);
 else if(id==='show-all'){deck.all=!deck.all;turnTo(deck.i)}
 else if(id==='show-full')document.fullscreenElement?document.exitFullscreen():$('#show').requestFullscreen().catch(()=>{})
});
$('#show').addEventListener('keydown',ev=>{
 if(ev.ctrlKey||ev.metaKey||ev.altKey||!deck)return;const k=ev.key,s=ev.target.closest?.('[data-slide]');
 if(s&&(k==='Enter'||k===' ')){ev.preventDefault();deck.all=false;return turnTo(+s.dataset.slide)}
 if(k==='f'||k==='F')return $('#show-full').click();
 if(deck.all||k===' '&&ev.target.closest('button,a'))return;
 const g=$('#stage');if((k===' '||k==='PageDown')&&g.scrollTop+g.clientHeight<g.scrollHeight-4){ev.preventDefault();return g.scrollBy({top:g.clientHeight*.8})}
 const to={ArrowRight:deck.i+1,PageDown:deck.i+1,' ':deck.i+1,ArrowLeft:deck.i-1,PageUp:deck.i-1,Home:0,End:deck.slides.length-1}[k];
 if(to!==undefined){ev.preventDefault();turnTo(to)}
});
$('#show').addEventListener('close',()=>{if(document.fullscreenElement)document.exitFullscreen();$('#stage').innerHTML='';deck=null});
{let x=0,y=0;const s=$('#stage');s.addEventListener('touchstart',ev=>{x=ev.touches.length>1?NaN:ev.touches[0].clientX;y=ev.touches[0].clientY},{passive:true});
s.addEventListener('touchend',ev=>{const t=ev.changedTouches[0],dx=t.clientX-x;if(deck&&!deck.all&&Math.abs(dx)>60&&Math.abs(dx)>2*Math.abs(t.clientY-y))turnTo(deck.i+(dx<0?1:-1))},{passive:true})}
