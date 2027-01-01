// Run on the build PC only. Read status columns, never thread contents.
import {DatabaseSync} from 'node:sqlite';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import {randomUUID,sign} from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {modelKey} from './models.mjs';

export function activeAgents(root,file=path.join(os.homedir(),'.t3','userdata','statev2.sqlite')){
 const db=new DatabaseSync(file,{readOnly:true});
 try{
  // One helper can be reused across turns. Its child run and its delegation
  // describe the same worker. A remote delegation may have no local child.
  const row=db.prepare(`SELECT count(DISTINCT coalesce(s.child_thread_id,s.subagent_id)) AS agents
   FROM projection_projects p
   JOIN orchestration_v2_projection_threads t ON t.project_id=p.project_id
   LEFT JOIN orchestration_v2_projection_subagents s ON s.thread_id=t.thread_id
    AND s.status='running' AND s.completed_at IS NULL
   WHERE p.workspace_root=? ${process.platform==='win32'?'COLLATE NOCASE':''}
    AND p.deleted_at IS NULL AND p.archived_at IS NULL
    AND t.deleted_at IS NULL AND t.archived_at IS NULL
   GROUP BY p.project_id`).get(path.resolve(root));
  if(!row)return;
  // Don't keep publishing a frozen count after T3 closes.
  const stamp=db.prepare("SELECT updated_at FROM orchestration_v2_projection_metadata WHERE projection_name='thread-projections'").get();
  if(row.agents===0||Math.abs(Date.now()-Date.parse(stamp?.updated_at))<120000)return row.agents
 }finally{db.close()}
}

export async function publishAgents(folder,key,agents,time=Date.now()){
 if(agents===undefined)return;
 const message='agents:'+time+':'+agents,proof=sign(null,Buffer.from(message),key).toString('base64url');
 const tmp=path.join(folder,randomUUID()+'.part');
 await fs.writeFile(tmp,message+':'+proof,{flag:'wx',mode:0o600});
 try{await fs.rename(tmp,path.join(folder,'.agents'))}finally{await fs.unlink(tmp).catch(()=>{})}
}

// Independent of Blender so a long render won't stall the count.
export function watchAgents(root,folder,key){
 async function tick(){
  try{await publishAgents(folder,key,activeAgents(root))}
  catch{console.warn('Agent count unavailable. Retrying.')}
  setTimeout(tick,10000)
 }
 tick()
}
if(process.argv[1]&&path.resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 const [root,folder,file]=process.argv.slice(2);
 if(!root||!folder||!file)throw Error('Use node agents.mjs <game folder> <gallery folder> <private model key path>');
 watchAgents(root,folder,await modelKey(file))
}
