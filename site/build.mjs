import {readFileSync as read,writeFileSync as write,cpSync as cp,mkdirSync} from 'node:fs'
import {execFileSync} from 'node:child_process'
import katex from 'katex'
import assert from 'node:assert/strict'

const base='book/examples/', out='dist/'
mkdirSync(out,{recursive:true})
for(const file of ['fonts','katex.min.css']) cp('node_modules/katex/dist/'+file,out+file,{recursive:true})
cp('node_modules/katex/LICENSE',out+'KaTeX-LICENSE')
cp(base+'tsqx_example.pdf',out+'manual.pdf')
cp('site/style.css',out+'style.css')
const escape=s=>s.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
function inline(s){
 return escape(s.replaceAll('\\textasciitilde{}','~').replaceAll('\\_','_'))
 .replace(/\\code\{([^{}]*)\}/g,'<code>$1</code>')
 .replace(/\\textbf\{([^{}]*)\}/g,'<strong>$1</strong>')
 .replace(/\\\((.*?)\\\)/g,(_,m)=>katex.renderToString(m.replaceAll('&lt;','<').replaceAll('&gt;','>')))
}
const lessons=read(base+'tsqx_example.tex','utf8').split('\\section{').filter(x=>/^例 \d+：/.test(x)).map((x,i)=>{
 const title=x.split('\n')[0].slice(0,-1).split('：')[1].replace('\\code{otherPt}','otherPt')
 const file=x.match(/\\lstinputlisting.*?\{figures\/(\w+)\.tsqx\}/)[1]
 const src=read(base+'figures/'+file+'.tsqx','utf8')
 write(out+file+'.tsqx',src)
 execFileSync('pdftocairo',['-svg',base+'figures/'+file+'.pdf',out+file+'.svg'])
 const paragraphs=[...x.split('\\end{itemize}')[0].matchAll(/\\item \\textbf\{(.+?)\}：(.+)/g)].map(([,label,text])=>'<h2>'+label+'</h2><p>'+inline(text)+'</p>')
 assert.equal(paragraphs.length,3)
 return {title,file,src,paragraphs,url:'lesson-'+(i+1)+'.html',num:'0'+(i+1)}
})
assert.equal(lessons.length,8)
const link=l=>'<a href="'+l.url+'"><b>'+l.num+'</b>'+l.title+'</a>'
function save(file,title,body){
 write(out+file,'<!doctype html><html lang="zh-CN"><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>'+title+' · TSQX</title><link rel=stylesheet href=katex.min.css><link rel=stylesheet href=style.css><header><a href=index.html>TSQX <small>几何作图手册</small></a><nav><a href="https://github.com/vEnhance/tsqx">上游</a><a href="https://github.com/YZDame/tsqx-compiler">Compiler</a><a href="https://github.com/YZDame/tsqx-gen-skill">Skill</a><a href=manual.pdf>PDF ↗</a></nav></header><main>'+body+'</main></html>')
}
save('index.html','例题选读','<section><div><b>TSQX　/　V2　　例题选读</b><h1>从三角形到九点圆</h1><p>用八道例题学习几何作图。对照图形读构造，再下载源码，试着改变一个点的位置。</p><a class=start href=lesson-1.html>从内切圆开始　→</a></div><img src="'+lessons[3].file+'.svg" alt="九点圆"></section><div class=bar><h2>例题目录</h2><input type=search aria-label="搜索例题" placeholder="搜索题目或代码"></div><article>'+lessons.map(l=>'<div data-key="'+escape(l.src).replaceAll('"','&quot;')+'">'+link(l)+'</div>').join('')+'</article><p hidden>没有匹配的例题</p><script>document.querySelector("input").oninput=e=>{let n=0;for(const d of document.querySelectorAll("[data-key]")){d.hidden=!(d.textContent+d.dataset.key).toLowerCase().includes(e.target.value.trim().toLowerCase());if(!d.hidden)n++}document.querySelector("p[hidden], main>p").hidden=!!n}</script>')
lessons.forEach(({title,file,src,paragraphs,url,num},i)=>{
 const code=escape(src).replace(/^#.*$|^!.*$|\b(?:dir|foot|incenter|extension|midpoint|circumcircle|orthocenter|circumcenter|otherPt|given|key|aux|mark|cycle)\b/gm,m=>m[0]==='#'?'<i>'+m+'</i>':m[0]==='!'?'<em>'+m+'</em>':'<strong>'+m+'</strong>')
 save(url,title,'<a href=index.html>← 例题目录</a>　<b>'+num+' / 08</b><h1>'+title+'</h1><section><div>'+paragraphs.join('')+'</div><tsqx-example data-source="'+file+'.tsqx" data-mode="static"><img src="'+file+'.svg" alt="'+title+'"><small>图 '+num+'　·　手册静态图</small></tsqx-example></section><div class=bar><h2>示例源码</h2><a download href="'+file+'.tsqx">'+file+'.tsqx ↓</a></div><pre>'+code+'</pre><footer>'+(i?link(lessons[i-1]):'')+(i<7?link(lessons[i+1]):'<a href=index.html>返回目录</a>')+'</footer>')
})
