// Register an authorized ZIP in the existing catalog. Node 20+.
// node scripts/register-save.mjs "Game title" /path/to/file.zip --confirm-distribution-rights
import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
const [title,input,confirmation]=process.argv.slice(2);
if(!title||!input||confirmation!=='--confirm-distribution-rights')throw Error('Provide game title, ZIP path and confirm distribution rights.');
const slug=title.toLowerCase().replace(/[^a-z0-9]+/g,'-');
if(!/[a-z0-9]/.test(slug))throw Error('Invalid title');
const data=await fs.readFile(input);
if(data.length<22||data.length>100*1024*1024||data.readUInt32LE(0)!==0x04034b50)throw Error('Expected nonempty ZIP up to 100 MiB; not a compatibility or malware check.');
const dir=path.resolve('saves'), manifestPath=path.join(dir,'manifest.json');
const manifest=JSON.parse(await fs.readFile(manifestPath,'utf8'));
if(!manifest||Array.isArray(manifest)||typeof manifest!=='object')throw Error('Invalid manifest');
if(Object.hasOwn(manifest,slug))throw Error('Slug already registered; review manually.');
const hash=crypto.createHash('sha256').update(data).digest('hex');
const name=slug+'-'+hash.slice(0,12)+'.zip';
await fs.writeFile(path.join(dir,name),data,{flag:'wx'});
const tmp=manifestPath+'.'+crypto.randomUUID()+'.tmp';
try{await fs.writeFile(tmp,JSON.stringify({...manifest,[slug]:name},null,2)+'\n',{flag:'wx'});await fs.rename(tmp,manifestPath);}
catch(e){await fs.rm(tmp,{force:true});await fs.rm(path.join(dir,name),{force:true});throw e;}
console.log('Registered',slug,name,'sha256='+hash);
console.warn('Verify malware scan, consent, game/region compatibility and hosting limits before deploying.');
