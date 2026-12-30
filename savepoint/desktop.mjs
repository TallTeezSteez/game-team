// Save Point as a program on your own computer: node desktop.mjs opens it in a window of its own and starts it first when needed.
// --install puts it on the desktop, in the start menu and in what starts with the computer. --remove takes those away again.
import {spawn,spawnSync} from 'node:child_process';
import fs from 'node:fs';import os from 'node:os';import path from 'node:path';
import {fileURLToPath} from 'node:url';

const me=fileURLToPath(import.meta.url),root=path.dirname(me),url='http://127.0.0.1:48172',has=x=>process.argv.includes(x),home=os.homedir();
const into=has('--into')?path.resolve(process.argv[process.argv.indexOf('--into')+1]):'',system=into&&process.env.SP_SYSTEM||process.platform;// only for tests: a folder that plays the desktop
const up=()=>fetch(url+'/app.webmanifest',{signal:AbortSignal.timeout(1500)}).then(r=>r.ok?'new':'old',()=>''),wait=ms=>new Promise(ok=>setTimeout(ok,ms));

// Keeps the server going, without a window: again after newer files, and again after a crash, but not without end.
async function serve(){
 const notes=process.env.SAVEPOINT_NOTES||[path.join(home,'Documents','Drift')].find(x=>fs.existsSync(x))||'',data=path.resolve(process.env.SAVEPOINT_DATA||path.join(root,'data'));
 fs.mkdirSync(data,{recursive:true});
 for(let bad=0;bad<5;){
  const log=fs.openSync(path.join(data,'log.txt'),'w'),from=Date.now();
  const code=await new Promise(ok=>spawn(process.execPath,['--no-warnings',path.join(root,'server.mjs'),'--local'],{cwd:root,stdio:['ignore',log,log],windowsHide:true,env:{...process.env,SAVEPOINT_RESTART:'1',...(notes&&{SAVEPOINT_NOTES:notes})}}).on('exit',ok).on('error',()=>ok(1)));
  fs.closeSync(log);if(code===75)continue;
  if(await up())return;
  bad=Date.now()-from>6e5?1:bad+1;await wait(2000*bad)
 }
}
async function start(){
 if(await up())return true;
 spawn(process.execPath,[me,'--serve'],{cwd:root,detached:true,stdio:'ignore',windowsHide:true}).unref();
 for(let i=0;i<40;i++){await wait(400);if(await up())return true}
 return false
}
function show(){
 const run=(file,args)=>spawn(file,args,{detached:true,stdio:'ignore'}).on('error',()=>{}).unref(),app='--app='+url;
 if(system==='win32'){
  const places=[process.env['ProgramFiles(x86)'],process.env.ProgramFiles,process.env.LOCALAPPDATA].filter(Boolean),found=['Microsoft\\Edge\\Application\\msedge.exe','Google\\Chrome\\Application\\chrome.exe','BraveSoftware\\Brave-Browser\\Application\\brave.exe'].flatMap(x=>places.map(p=>path.join(p,x))).find(x=>fs.existsSync(x));
  return found?run(found,[app]):run('explorer.exe',[url])
 }
 if(system==='darwin'){const found=['Google Chrome','Microsoft Edge','Brave Browser'].find(x=>fs.existsSync(`/Applications/${x}.app`));return found?run('open',['-na',found,'--args',app]):run('open',[url])}
 const found=['google-chrome','chromium','chromium-browser','microsoft-edge','brave-browser'].find(x=>spawnSync('which',[x]).status===0);return found?run(found,[app]):run('xdg-open',[url])
}
// The icon of a Mac program: one file with our picture in it.
function macIcon(){
 const png=fs.readFileSync(path.join(root,'icon-512.png')),head=(name,size)=>{const b=Buffer.alloc(8);b.write(name,0,'latin1');b.writeUInt32BE(size,4);return b};
 return Buffer.concat([head('icns',png.length+16),head('ic09',png.length+8),png])
}
const quote=x=>`"${x}"`;
// Where this system keeps its icons, and what goes there.
function places(){
 if(system==='darwin'){
  const app=path.join(into||path.join(home,'Applications'),'Save Point.app'),x=t=>t.replace(/&/g,'&amp;').replace(/</g,'&lt;');
  return [[path.join(app,'Contents','Info.plist'),`<?xml version="1.0" encoding="UTF-8"?>\n<plist version="1.0"><dict><key>CFBundleName</key><string>Save Point</string><key>CFBundleIdentifier</key><string>local.savepoint</string><key>CFBundlePackageType</key><string>APPL</string><key>CFBundleExecutable</key><string>run</string><key>CFBundleIconFile</key><string>icon</string><key>LSUIElement</key><true/></dict></plist>\n`],
   [path.join(app,'Contents','MacOS','run'),`#!/bin/sh\nexec ${quote(process.execPath)} ${quote(me)}\n`,0o755],
   [path.join(app,'Contents','Resources','icon.icns'),macIcon()],
   [path.join(into||path.join(home,'Library','LaunchAgents'),'local.savepoint.plist'),`<?xml version="1.0" encoding="UTF-8"?>\n<plist version="1.0"><dict><key>Label</key><string>local.savepoint</string><key>ProgramArguments</key><array><string>${x(process.execPath)}</string><string>${x(me)}</string><string>--serve</string></array><key>RunAtLoad</key><true/></dict></plist>\n`]]
 }
 const entry=more=>`[Desktop Entry]\nType=Application\nName=Save Point\nExec=${quote(process.execPath)} ${quote(me)}${more}\nIcon=${path.join(root,'icon-512.png')}\nTerminal=false\n`;
 return [[path.join(into||path.join(home,'.local','share','applications'),'save-point.desktop'),entry(''),0o755],[path.join(into?path.join(into,'autostart'):path.join(home,'.config','autostart'),'save-point.desktop'),entry(' --serve'),0o755]]
}
function windows(remove){
 // conhost runs it without a black window.
 const run=`$ErrorActionPreference='Stop'
$places=if($env:SP_INTO){@("$env:SP_INTO\\desktop","$env:SP_INTO\\menu","$env:SP_INTO\\startup")}else{@([Environment]::GetFolderPath('Desktop'),[Environment]::GetFolderPath('Programs'),[Environment]::GetFolderPath('Startup'))}
$n=0
foreach($p in $places){$n++;$file=Join-Path $p 'Save Point.lnk'
 if($env:SP_REMOVE){if(Test-Path -LiteralPath $file){Remove-Item -LiteralPath $file};continue}
 New-Item -ItemType Directory -Force -Path $p|Out-Null
 $s=(New-Object -ComObject WScript.Shell).CreateShortcut($file)
 $s.TargetPath="$env:SystemRoot\\System32\\conhost.exe"
 $s.Arguments='--headless "'+$env:SP_NODE+'" "'+$env:SP_FILE+'"'+$(if($n -eq 3){' --background'}else{''})
 $s.WorkingDirectory=$env:SP_ROOT;$s.IconLocation="$env:SP_ROOT\\icon.ico";$s.Description='All your games and apps on one page';$s.Save()}`;
 const done=spawnSync('powershell.exe',['-NoProfile','-NonInteractive','-Command',run],{encoding:'utf8',windowsHide:true,env:{...process.env,SP_INTO:into,SP_REMOVE:remove?'1':'',SP_NODE:process.execPath,SP_FILE:me,SP_ROOT:root}});
 if(done.status!==0)throw Error((done.stderr||'').trim()||'Windows did not make the icons.')
}
function install(remove){
 if(system==='win32')return windows(remove);
 for(const [file,text,mode] of places())if(remove){
  fs.rmSync(file,{force:true});
  // The program's own folders go too, once nothing is left in them.
  if(file.includes('Save Point.app'))for(let d=path.dirname(file);d.includes('Save Point.app');d=path.dirname(d))try{fs.rmdirSync(d)}catch{break}
 }else{fs.mkdirSync(path.dirname(file),{recursive:true});fs.writeFileSync(file,text,{mode:mode||0o644})}
}
try{
 if(has('--serve'))await serve();
 else if(has('--remove')){install(true);console.log('The icons are gone, and it no longer starts by itself. Your data is still in this folder.')}
 else{
  if(has('--install')){install();console.log('\n Save Point is on your desktop and in your start menu now.\n It starts by itself with the computer, without a window.\n')}
  if(!into){
   const was=await up();
   if(was==='old'){console.error(' An older Save Point is still running. Close its black window, then start this again.');process.exitCode=1}
   else if(!await start()){console.error(` It didn't start. What went wrong is in ${path.join(root,'data','log.txt')}`);process.exitCode=1}
   else if(!has('--background'))show()
  }
 }
}catch(e){console.error(' '+e.message);process.exitCode=1}
