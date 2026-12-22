// Local-only overlay on the guarded staging build. Run after build-phase1-staging.mjs.
import {readFileSync as read, writeFileSync as write, mkdirSync, copyFileSync as copy} from 'node:fs';
import {join,dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
const src=dirname(fileURLToPath(import.meta.url)), root=join(src,'../../dist');
const origin='https://mybizdigital.my', home=origin+'/';
const pages=['index','about','business-apps','contact','order-support','privacy-policy','product-support','terms-and-conditions','web-development'];
const posts=[
 ['google-review-link','google','How to share your Google review link','Google reviews','google-review','should-you-use-a-link','A phone opens a review form at the counter. Guests choose whether to leave feedback.'],
 ['social-media-followers-for-business','social','Turn walk-in customers into followers','Social media','instagram','give-walk-in','A tap opens the café’s Instagram profile. Following is optional.'],
 ['qr-code-menu-vs-nfc-menu','menu','QR code or NFC menu for your restaurant?','Digital menus','food-menu','how-do-qr','A guest taps the stand to browse a menu. Ordering requires a separate restaurant system.']
].map(([slug,id,short,label,target,insert,transcript])=>{
 const [seo,desc,title,category,alt,caption,...lines]=read(join(src,slug+'.html'),'utf8').trim().split('\n');
 const body=lines.join('\n'), minutes=Math.ceil(body.replace(/<[^>]+>/g,'').split(/\s+/).length/220);
 return {slug,id,short,label,target,insert,transcript,seo,desc,title,category,alt,caption,body,minutes};
});
const placeholder='<span aria-disabled="true" title="Page not available yet">Blog</span>';
const blogLink='<a href="blog/index.html">Blog</a>';
const updated=pages.map(name=>{
 const file=join(root,name+'.html');
 let s=read(file,'utf8');
 if(!s.includes('noindex')||!(s.includes(placeholder)||s.includes(blogLink))) throw Error('Expected protected Phase 1 footer in '+name);
 s=s.replace(placeholder,blogLink);
 if(name==='index'&&!s.includes('id="stand-google-review"')){
   const ids=['google-review','facebook','instagram','tiktok','food-menu'];
   s=s.replace(/<article class="product-card( food-menu-fit)?"/g,tag=>tag+' id="stand-'+ids.shift()+'" style="scroll-margin-top:110px"');
   if(ids.length||s.includes('stand-undefined')) throw Error('Check product card order');
 }
 return {file,s};
});
const shell=updated[1].s.replace(' aria-current="page"','').replace('About us page header','Blog header');
const out=join(root,'blog');
mkdirSync(out,{recursive:true});
for(const file of ['blog.css','hiw-menu-browsing.mp4',...posts.map(p=>p.id+'.webp')]) copy(join(src,file),join(out,file));
const intro='Insights for Growing Your Business';
const description='Practical guides, digital tools and ideas to help Malaysian businesses grow.';
const link=p=>p.slug+'/index.html';
function card(p,depth){
 return `<a class="story" href="${depth+link(p)}"><div class="cover"><img width="1672" height="941" src="${depth+p.id}.webp" alt="${p.alt}"></div>
 <div class="meta">${p.label}<span>${p.minutes} min read</span></div>
 <h2>${p.short}</h2><span class="read">Read article <span aria-hidden="true">↗</span></span></a>`;
}
function article(p){
 const video=`<figure class="demo"><video controls playsinline preload="none" poster="../../assets/hiw-${p.id}-poster.jpg" aria-describedby="video-summary" aria-label="${p.label} demonstration" src="${p.id==='menu'?'../hiw-menu-browsing.mp4':'../../assets/hiw-'+p.id+'-demo.mp4'}"></video><figcaption id="video-summary">${p.transcript}</figcaption></figure>`;
 let body=p.body.replaceAll(home+'#products','../../index.html#stand-'+p.target)
 .replaceAll(home,'../../').replace(/\.\.\/\.\.\/blog\/([\w-]+)"/g,'../$1/index.html"')
 .replace(/<table>/g,'<div class="comparison"><table>').replaceAll('</table>','</table></div>')
 .replace(/<p><strong>About the author/,'<aside><p><strong>About the author')
 .replace(/<h3 [^>]+>(.*?)<\/h3>\s*<p>(.*?)<\/p>/gs,'<details><summary>$1</summary><p>$2</p></details>');
 const at=body.indexOf('<h2',body.indexOf('<h2 id="'+p.insert)+1);
 if(at<0||!body.includes('<aside>'))throw Error('Review article markers');
 body=body.slice(0,at)+video+body.slice(at);
 return `<article><nav aria-label="Breadcrumb"><a href="../../index.html">Home</a> / <a href="../index.html">Blog</a> / ${p.label}</nav>
 <h1>${p.title}</h1><div class="by">By <a href="../../about.html">MyBizDigital.my</a> · ${p.minutes} min read</div>
 <figure><img width="1672" height="941" src="../${p.id}.webp" alt="${p.alt}"><figcaption>${p.caption}</figcaption></figure>
 <div class="prose">${body}</aside></div></article>
 <section class="more"><h2>Related articles</h2><div class="stories">${posts.filter(q=>q!==p).map(q=>card(q,'../')).join('')}</div></section>`;
}
for(const p of [null,...posts]){
 const prefix=p?'../../':'../', url=home+'blog/'+(p?p.slug+'/':''), title=p?p.seo:'Blog | MyBizDigital', desc=p?p.desc:description;
 const image=home+'blog/'+(p||posts[0]).id+'.webp';
 const list=[['Home',home],['Blog',home+'blog/']];
 if(p)list.push([p.title,url]);
 const graph=[{'@type':'BreadcrumbList',itemListElement:list.map(([name,item],i)=>({'@type':'ListItem',position:i+1,name,item}))}];
 if(p) graph.push({'@type':'BlogPosting',headline:p.title,description:desc,mainEntityOfPage:url,image,inLanguage:'en-MY',author:{'@type':'Organization',name:'MyBizDigital.my',url:home+'about.html'}});
 const head=`<link rel="stylesheet" href="${p?'../':''}blog.css"><meta property="og:title" content="${title}"><meta property="og:image" content="${image}"><meta property="og:url" content="${url}"><meta property="og:description" content="${desc}"><meta property="og:type" content="${p?'article':'website'}"><script type="application/ld+json">${JSON.stringify({'@context':'https://schema.org','@graph':graph})}</script>`;
 const main=p?article(p):`<section class="lead"><div class="kicker">MyBizDigital Blog</div><h1>${intro}</h1><p>${description}</p></section><div class="stories">${posts.map(q=>card(q,'')).join('')}</div>`;
 let html=shell.replace(/<main[\s\S]*?<\/main>/,'<main id="main-content" class="journal"></main>')
 .replace('href="'+home+'about.html"','href="'+url+'"')
 .replace(/<title>.*?<\/title>/,'<title>'+title+'</title>')
 .replace(/<meta name="description".*?>/,'<meta name="description" content="'+desc+'">')
 .replace(/(href|src)="(?=(?:assets\/|blog\/|[\w-]+\.html))/g,'$1="'+prefix)
 .replace('</head>',head+'</head>').replace('</main>',()=>main+'</main>');
 if(p)html=html.replace('href="../../index.html#top">Back to Home','href="../index.html">Back to Blog');
 const folder=p?join(out,p.slug):out;
 mkdirSync(folder,{recursive:true});write(join(folder,'index.html'),html);
}
for(const {file,s} of updated)write(file,s);

// Keep the optional file-only newsletter simulator relative to the site root.
if(shell.includes('assets/local-check.js')){
 const check=join(root,'assets/local-check.js');
 const script=read(check,'utf8');
 if(!script.includes("consent.querySelector('a').href")) write(check,script.replace("const check = consent.querySelector",`consent.querySelector('a').href = document.querySelector('.mbd-f-nav a[href$="privacy-policy.html"]').href;
  const check = consent.querySelector`));
}
