// Run locally after the staging and blog builds. Never touch production files.
import {readFileSync,writeFileSync,mkdirSync,copyFileSync,readdirSync} from 'node:fs';
import {join,relative,dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {roles,general,faq} from './roles.mjs';
import {form} from './forms.mjs';
const src=dirname(fileURLToPath(import.meta.url)),root=join(src,'../../dist'),out=join(root,'careers');
const placeholder='<span aria-disabled="true" title="Page not available yet">Careers</span>';
const files=[...readdirSync(root).filter(f=>f.endsWith('.html')),
 ...readdirSync(join(root,'blog'),{recursive:true}).filter(f=>f.endsWith('.html')).map(f=>join('blog',f))];
const updated=files.map(file=>{
 const path=join(root,file),html=readFileSync(path,'utf8');
 const href=relative(dirname(path),join(out,'index.html')).replaceAll('\\','/');
 const link='<a href="'+href+'">Careers</a>';
 if(!html.includes('noindex')||(!html.includes(placeholder)&&!html.includes(link))) throw Error(file);
 return [path,html.replace(placeholder,link)];
});
const shell=updated.find(([f])=>f===join(root,'about.html'))[1]
 .replace(' aria-current="page"','').replace('About us page header','Careers header')
 .replace(/<main[\s\S]*?<\/main>/,'<main id="main-content" class="jobs"></main>');
const list=items=>'<ul>'+items.map(x=>'<li>'+x+'</li>').join('')+'</ul>';
const whatsapp=r=>`<a class="ask" href="https://wa.me/601128194900?text=${encodeURIComponent('Hi MyBizDigital, could you help me apply for '+r.title+'?')}" target="_blank" rel="noopener noreferrer">WhatsApp us ↗</a>`;
const benefits=[
 ['M12 2a10 10 0 1 0 .01 0M12 6v6l4 2','Work flexibly','Explore independent opportunities that fit your skills and availability.'],
 ['M3 12h5l3-8 3 16 3-8h4','Make an impact','Solve practical problems for Malaysian businesses.'],
 ['M3 18l7-7 4 4 7-10M14 5h7v7','Grow with us','Build your skills as you take on new projects and technologies.']
];
const process=[['Apply','Complete the form for your chosen opportunity.'],['Review','We review your skills, experience and fit.'],['Meet','Shortlisted applicants join an online interview and, where relevant, a short practical assessment.'],['Get started','Successful applicants receive project or engagement terms to review.']];
const landing=`<section class="intro"><div class="eyebrow">Careers</div>
<h1>Build the future with us.</h1>
<p>Help Malaysian businesses grow through technology, creativity and meaningful connections.</p>
<a class="pill" href="#open">Explore opportunities ↓</a></section>
<section class="why"><h2>Why work with MyBizDigital?</h2><div class="columns">${benefits.map(([path,h,p])=>`<div><svg aria-hidden="true" width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round"><path d="${path}"/></svg><h3>${h}</h3><p>${p}</p></div>`).join('')}</div></section>
<section id="open"><h2>Open opportunities</h2>
${roles.map((r,i)=>`<details id="${r.slug}"><summary><span class="number">0${i+1}</span><span>${r.title}<small>${r.meta}</small></span></summary>
<div class="description"><p>${r.intro}</p><h3>What you’ll do</h3>${list(r.tasks)}<h3>What we’re looking for</h3>${list(r.skills)}
<p>${r.terms||'Fresh graduates and self-taught developers with strong portfolios are welcome. Projects depend on client needs. We cannot guarantee continuous work.'}</p>
<p><strong>Compensation</strong> · ${r.pay||'Fixed fee agreed before each project begins.'}</p>
<div class="actions"><a class="pill" href="${r.slug}/index.html">Apply now ↗</a>${whatsapp(r)}</div></div></details>`).join('')}</section>
<section><h2>How to apply</h2><div class="columns steps">${process.map(([h,p],i)=>`<div><span class="number">0${i+1}</span><h3>${h}</h3><p>${p}</p></div>`).join('')}</div></section>
<section class="questions"><h2>Frequently asked questions</h2>${faq.map(([q,a])=>`<details><summary>${q}</summary><p>${a}</p></details>`).join('')}</section>
<section class="interest"><h2>Don’t see the right opportunity?</h2><p>Tell us about your skills and how you could contribute to MyBizDigital.</p><a class="pill" href="general/index.html">Submit your interest ↗</a><p>Recruitment enquiries · <a class="ask" href="mailto:careers@mybizdigital.my">careers@mybizdigital.my</a></p></section>`;
mkdirSync(out,{recursive:true});
for(const asset of ['careers.css','preview.js'])copyFileSync(join(src,asset),join(out,asset));
for(const role of [null,...roles,general]){
 const prefix=role?'../../':'../',folder=role?join(out,role.slug):out;
 const title=(role?role.title:'Careers')+' | MyBizDigital';
 const desc=role?.intro|| (role?'Introduce yourself for future opportunities at MyBizDigital.':'Explore field sales opportunities in Malaysia and remote freelance web and SaaS development projects at MyBizDigital.');
 const html=shell.replace('https://mybizdigital.my/about.html','https://mybizdigital.my/careers/'+(role?role.slug+'/':''))
 .replace(/<title>.*?<\/title>/,'<title>'+title+'</title>')
 .replace(/<meta name="description".*?>/,'<meta name="description" content="'+desc+'">')
 .replace(/(href|src)="(?=(?:assets\/|blog\/|careers\/|[\w-]+\.html))/g,'$1="'+prefix)
 .replace('</head>',`<link rel="stylesheet" href="${role?'../':''}careers.css">${role?'<script defer src="../preview.js"></script>':''}</head>`)
 .replace('href="'+prefix+'index.html#top">Back to Home',role?'href="../index.html#open">Back to Careers':'href="../index.html#top">Back to Home')
 .replace('</main>',()=> (role?form(role,whatsapp(role)):landing)+'</main>');
 mkdirSync(folder,{recursive:true});
 writeFileSync(join(folder,'index.html'),html);
}
for(const [path,html] of updated)writeFileSync(path,html);
