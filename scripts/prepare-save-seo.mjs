// Run after recovering the newer save-tools source. No third-party packages.
// node scripts/prepare-save-seo.mjs
import fs from 'node:fs/promises';
const file='save-tools/index.html', sitemap='sitemap.xml';
let html=await fs.readFile(file,'utf8'), xml=await fs.readFile(sitemap,'utf8');
if(!/<\/head>/i.test(html)||!/<\/urlset>/i.test(xml))throw Error('Unexpected HTML or sitemap; no files changed.');
const origin='https://resrtx.vercel.app';
const description="Explore Resort's PS4 and PS5 save tools, free save catalog, GTA and Black Ops services, and PlayStation trophy support.";
if(!/<meta\b[^>]*\bname\s*=\s*["']description["']/i.test(html))html=html.replace(/<\/head>/i,'<meta name="description" content="'+description+'">\n</head>');
if(!/<link\b[^>]*\brel\s*=\s*["']canonical["']/i.test(html))html=html.replace(/<\/head>/i,'<link rel="canonical" href="'+origin+'/save-tools/">\n</head>');
if(!xml.includes('<loc>'+origin+'/save-tools/</loc>'))xml=xml.replace(/<\/urlset>/i,'  <url><loc>'+origin+'/save-tools/</loc></url>\n</urlset>');
await fs.writeFile(file,html);await fs.writeFile(sitemap,xml);
console.log('Added missing hub metadata and sitemap entry. Review heading hierarchy manually; preserve visual CSS and semantic section order.');
