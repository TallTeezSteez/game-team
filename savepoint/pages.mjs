// Shows pages of the owner's notes folder: read only, and only the pages a project links to.
// A page is a Markdown file. A drawing next to it (Page.md.excalidraw, as Drift keeps it, or a .excalidraw file) shows as a board.
import fs from 'node:fs';
import path from 'node:path';

const TYPES={'image/jpeg':1,'image/png':1,'image/webp':1,'image/gif':1};
// The file a notes link means, or null when it's anything but a page inside the folder.
export function locate(root,url){
 if(!root)return null;
 let name;
 try{const u=new URL(url);name=u.protocol==='drift:'?u.searchParams.get('page'):u.protocol==='obsidian:'?u.searchParams.get('file'):''}catch{return null}
 if(!name||/[\0:\\]/.test(name)||name.split('/').some(x=>!x||x.startsWith('.')))return null;
 if(!/\.(md|excalidraw)$/i.test(name))name+='.md';
 try{
  const base=fs.realpathSync(root),file=fs.realpathSync(path.join(base,name));
  return file.startsWith(base+path.sep)&&/\.(md|excalidraw)$/i.test(file)&&fs.statSync(file).isFile()?file:null
 }catch{return null}
}
// Boards are big, and most of that is pictures. The last few stay in memory until their file changes.
const kept=new Map();
function drawing(file){
 let at;try{at=fs.lstatSync(file);if(!at.isFile()||at.size>6e7)return null}catch{return null}
 const old=kept.get(file);if(old?.time===at.mtimeMs)return old;
 let raw;try{raw=JSON.parse(fs.readFileSync(file,'utf8'))}catch{return null}
 const all=(raw.elements||[]).filter(x=>x&&!x.isDeleted&&[x.x,x.y].every(Number.isFinite));if(!all.length)return null;
 const slim=x=>Object.fromEntries(['type','x','y','width','height','angle','strokeColor','backgroundColor','strokeWidth','strokeStyle','opacity','roundness','text','fontSize','fontFamily','textAlign','lineHeight','fileId','points','startArrowhead','endArrowhead','frameId'].filter(k=>x[k]!=null&&x[k]!=='transparent').map(k=>[k,x[k]]));
 const frames=order(all.filter(x=>x.type==='frame'||x.type==='magicframe')).map(f=>({id:f.id,name:String(f.name||''),x:f.x,y:f.y,width:f.width,height:f.height}));
 const now={time:at.mtimeMs,files:raw.files||{},board:{frames,elements:all.filter(x=>x.type!=='frame'&&x.type!=='magicframe').map(slim)}};
 kept.delete(file);kept.set(file,now);if(kept.size>4)kept.delete(kept.keys().next().value);
 return now
}
// Reading order: by number when every frame has its own, else row by row from the left.
function order(frames){
 const num=f=>+(/(\d+)/.exec(f.name||'')?.[1]??NaN);
 if(frames.every(f=>num(f)>=0)&&new Set(frames.map(num)).size===frames.length)return [...frames].sort((a,b)=>num(a)-num(b));
 const rows=[];
 for(const f of [...frames].sort((a,b)=>a.y-b.y)){const r=rows.find(r=>Math.abs(r[0].y-f.y)<Math.max(r[0].height,f.height)/2);r?r.push(f):rows.push([f])}
 return rows.flatMap(r=>r.sort((a,b)=>a.x-b.x))
}
const board=file=>drawing(/\.excalidraw$/i.test(file)?file:file+'.excalidraw');
export function readPage(file){
 const text=/\.md$/i.test(file)&&fs.statSync(file).size<2e6?fs.readFileSync(file,'utf8').replace(/^\uFEFF/,'').replace(/\r\n?/g,'\n').replace(/^---\n[\s\S]*?\n---\n/,''):'';
 return {text,board:board(file)?.board||null}
}
export function readPicture(file,id){
 const x=board(file)?.files,f=x&&Object.hasOwn(x,id)?x[id]:null,m=/^data:([a-z/+]+);base64,/.exec(f?.dataURL?.slice(0,60)||'');
 return m&&TYPES[m[1]]?{type:m[1],data:Buffer.from(f.dataURL.slice(m[0].length),'base64')}:null
}
// The largest picture of each frame, so a scene in a list can show its frame from the storyboard.
export function frameArt(file){
 const d=board(file);if(!d)return [];
 return d.board.frames.map(f=>[f.name,d.board.elements.filter(x=>x.type==='image'&&x.frameId===f.id&&d.files[x.fileId]).sort((a,b)=>b.width*b.height-a.width*a.height)[0]?.fileId]).filter(x=>x[0]&&x[1])
}
