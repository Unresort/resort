// Node 20+. Run: node scripts/check-save-tools.mjs [--live] [origin]
import fs from 'node:fs/promises';
import path from 'node:path';
const live=process.argv.includes('--live');
const origin=process.argv.find(x=>x.startsWith('https://'))||'https://resrtx.vercel.app';
const tools=['decrypt-save','encrypt-save','filesystem-browser','hex-inspector','region-changer','save-resign','sfo-viewer','title-id-lookup'];
const expected=['save-tools/index.html','save-tools/style.css','save-tools/app.js',...tools.map(x=>'save-tools/'+x+'.html'),'saves/manifest.json'];
let fail=0;
async function get(file){
 if(!live)return await fs.readFile(path.resolve(file),'utf8');
 const url=new URL('/'+file,origin);
 if(file==='save-tools/index.html')url.pathname='/save-tools/';
 const r=await fetch(url,{redirect:'manual',signal:AbortSignal.timeout(15000)});
 if(!r.ok)throw Error('HTTP '+r.status);
 return await r.text();
}
let manifest;
for(const file of expected){
 try{const data=await get(file);if(!data.trim())throw Error('empty file');
 if(file.endsWith('.html')&&!/<html[\s>]/i.test(data))throw Error('not HTML');
 if(file.endsWith('.json')){manifest=JSON.parse(data);if(!manifest||Array.isArray(manifest)||typeof manifest!=='object')throw Error('manifest must be an object');}
 console.log('PASS',file);}
 catch(e){console.error('FAIL',file,e.message);fail++;}
}
if(manifest){for(const [slug,name] of Object.entries(manifest)){
 try{
 if(!/^[a-z0-9]+(?:-[a-z0-9]+)*-?$/.test(slug)||typeof name!=='string'||!/^[A-Za-z0-9_.-]+\.zip$/i.test(name)||name.includes('..'))throw Error('invalid manifest entry');
 if(live){const r=await fetch(new URL('/saves/'+encodeURIComponent(name),origin),{method:'HEAD',redirect:'manual',signal:AbortSignal.timeout(15000)});if(!r.ok||/text\/html/i.test(r.headers.get('content-type')||''))throw Error('missing ZIP or HTML fallback');}
 else{const s=await fs.stat(path.join('saves',name));if(!s.isFile()||!s.size)throw Error('empty or missing ZIP');}
 console.log('PASS catalog',slug);
 }catch(e){console.error('FAIL catalog',slug,e.message);fail++;}
}
if(!Object.keys(manifest).length)console.warn('WARN: catalog has no downloadable saves');}
console.log('Route/file checks only; real console save compatibility, payment enforcement and analytics require separate acceptance tests.');
process.exitCode=fail?1:0;
