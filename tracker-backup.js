(()=>{'use strict';
const KEY='resort-gta6-checklist-v1';
const boxes=[...document.querySelectorAll('.task input')];
const msg=document.getElementById('message');
const anchor=document.getElementById('reset-tracker');
if(!boxes.length||!anchor)return;
const say=t=>{if(msg)msg.textContent=t;};
function snapshot(){return Object.fromEntries(boxes.map(b=>[b.id,b.checked]));}
function exportFile(){
  const data={app:'resort-gta6-checklist',version:1,exported:new Date().toISOString(),tasks:snapshot()};
  const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));
  const a=document.createElement('a');a.href=url;a.download='gta6-checklist-backup.json';document.body.append(a);a.click();a.remove();
  setTimeout(()=>URL.revokeObjectURL(url),1000);say('Backup downloaded. Keep the file to restore progress on another browser or device.');
}
function applyImport(obj){
  if(!obj||obj.app!=='resort-gta6-checklist'||typeof obj.tasks!=='object'||!obj.tasks)throw new Error('bad');
  let n=0;for(const b of boxes){const v=obj.tasks[b.id]===true;b.checked=v;if(v)n++;}
  try{localStorage.setItem(KEY,JSON.stringify(snapshot()));}catch{}
  // let the main tracker script refresh the progress bar
  boxes[0].dispatchEvent(new Event('change',{bubbles:true}));
  say('Imported '+n+' completed tasks.');
}
const file=document.createElement('input');file.type='file';file.accept='application/json,.json';file.hidden=true;
file.addEventListener('change',async()=>{
  const f=file.files&&file.files[0];file.value='';if(!f)return;
  if(f.size>100000){say('That file is too large to be a checklist backup.');return;}
  try{applyImport(JSON.parse(await f.text()));}catch{say('That file is not a valid Resort checklist backup. Nothing was changed.');}
});
const mk=(label,fn)=>{const b=document.createElement('button');b.type='button';b.textContent=label;b.addEventListener('click',fn);return b;};
anchor.after(' ',mk('Export backup',exportFile),' ',mk('Import backup',()=>file.click()),file);
})();
