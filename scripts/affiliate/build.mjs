// Local, noindex overlay. Run after Careers.
import {readFileSync as read,writeFileSync as write,readdirSync,mkdirSync,copyFileSync} from 'node:fs';
import {dirname,join,relative} from 'node:path';
import {fileURLToPath} from 'node:url';
import {landing,application,terms} from './pages.mjs';
const src=dirname(fileURLToPath(import.meta.url)),root=join(src,'../../dist'),out=join(root,'affiliate');
const files=readdirSync(root,{recursive:true}).filter(p=>p.endsWith('.html')&&(!p.includes('/')||/^(blog|careers)\//.test(p)));
if(files.length!==18) throw Error('Build the blog and Careers first');
const placeholder='<span aria-disabled="true" title="Page not available yet">Affiliate Program</span>';
const updates=files.map(file=>{
 const path=join(root,file),html=read(path,'utf8');
 const href=relative(dirname(path),join(out,'index.html')).replaceAll('\\','/');
 const link='<a href="'+href+'">Affiliate Program</a>';
 if(!html.includes('noindex')||(!html.includes(placeholder)&&!html.includes(link)))throw Error(file);
 let page=html.replace(placeholder,link);
 if(file==='index.html'&&!page.includes('affiliate/shop-preview.js')){
   if(!page.includes('src="assets/phase1-site.js"')) throw Error('Check homepage script');
   page=page.replace('src="assets/phase1-site.js"','src="affiliate/shop-preview.js"')
     .replace('</head>','<link rel="stylesheet" href="affiliate/referral.css"></head>');
 }
 return [path,page];
});
const shell=updates.find(([path])=>path===join(root,'about.html'))[1]
 .replace(' aria-current="page"','').replace('About us page header','Affiliate Program header')
 .replace(/<main[\s\S]*?<\/main>/,'<main id="main-content" class="jobs partner"></main>')
 .replace(/(href|src)="(?=(?:assets\/|blog\/|careers\/|affiliate\/|[\w-]+\.html))/g,'$1="../');
mkdirSync(out,{recursive:true});
for(const file of ['affiliate.css','calculator.js','application.js','referral.css'])copyFileSync(join(src,file),join(out,file));
for(const [name,title,desc,content] of [
 ['index','Affiliate Program','Explore the MyBizDigital referral program in Malaysia and estimate 10% commission on eligible NFC Smart Stand sales.',landing],
 ['apply','Affiliate application preview','Preview the application requirements for MyBizDigital affiliates.',application],
 ['terms','Affiliate terms and commission policy','Review referral eligibility, the 10% commission, monthly payments and affiliate privacy information.',terms]
]){
 const home=name==='index';
 const html=shell.replace('https://mybizdigital.my/about.html','https://mybizdigital.my/affiliate/'+(home?'':name+'.html'))
 .replace(/<title>.*?<\/title>/,'<title>'+title+' | MyBizDigital</title>')
 .replace(/<meta name="description".*?>/,'<meta name="description" content="'+desc+'">')
 .replace('</head>','<link rel="stylesheet" href="../careers/careers.css"><link rel="stylesheet" href="affiliate.css">'+(home?'<script defer src="calculator.js"></script>':name==='apply'?'<script defer src="application.js"></script>':'')+'</head>')
 .replace('href="../index.html#top">Back to Home',home?'href="../index.html#top">Back to Home':'href="index.html">Back to program')
 .replace('</main>',()=>content+'</main>');
 write(join(out,name+'.html'),html);
}
for(const [path,html] of updates)write(path,html);

// Derive an isolated homepage script. All other pages retain the original script.
let shop=read(join(root,'assets/phase1-site.js'),'utf8');
function insert(before,code){
 if(shop.split(before).length!==2)throw Error('Review storefront hook '+before);
 shop=shop.replace(before,()=>code+'\n'+before);
}
insert('  const openWhatsApp =',read(join(src,'referral.js'),'utf8'));
insert('    const target = url(message);','    if (previewReferral) return previewReferral(message);');
insert('      const tooLong = url(message)', '      if (previewReferral) return previewReferral(message);');
write(join(out,'shop-preview.js'),shop);
