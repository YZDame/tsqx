import {
  readFileSync as read,
  writeFileSync as write,
  cpSync as cp,
  mkdirSync,
} from "node:fs";
import { execFileSync } from "node:child_process";
import katex from "katex";
import assert from "node:assert/strict";

const base = "book/examples/",
  out = "dist/";
mkdirSync(out, { recursive: true });
for (const file of ["fonts", "katex.min.css"])
  cp("node_modules/katex/dist/" + file, out + file, { recursive: true });
cp("node_modules/katex/LICENSE", out + "KaTeX-LICENSE");
cp(base + "tsqx_example.pdf", out + "manual.pdf");
cp("site/style.css", out + "style.css");
const escape = (s) =>
  s.replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;");
function inline(s) {
  return escape(s.replaceAll("\\textasciitilde{}", "~").replaceAll("\\_", "_"))
    .replace(/\\code\{([^{}]*)\}/g, "<code>$1</code>")
    .replace(/\\textbf\{([^{}]*)\}/g, "<strong>$1</strong>")
    .replace(/\\\((.*?)\\\)/g, (_, m) =>
      katex.renderToString(m.replaceAll("&lt;", "<").replaceAll("&gt;", ">")),
    );
}
const lessons = read(base + "tsqx_example.tex", "utf8")
  .split("\\section{")
  .filter((x) => /^例 \d+：/.test(x))
  .map((x, i) => {
    const title = x
      .split("\n")[0]
      .slice(0, -1)
      .split("：")[1]
      .replace("\\code{otherPt}", "otherPt");
    const file = x.match(/\\lstinputlisting.*?\{figures\/(\w+)\.tsqx\}/)[1];
    const src = read(base + "figures/" + file + ".tsqx", "utf8");
    write(out + file + ".tsqx", src);
    execFileSync("pdftocairo", [
      "-svg",
      base + "figures/" + file + ".pdf",
      out + file + ".svg",
    ]);
    const paragraphs = [
      ...x
        .split("\\end{itemize}")[0]
        .matchAll(/\\item \\textbf\{(.+?)\}：(.+)/g),
    ].map(
      ([, label, text]) => "<h2>" + label + "</h2><p>" + inline(text) + "</p>",
    );
    assert.equal(paragraphs.length, 3);
    return {
      title,
      file,
      src,
      paragraphs,
      url: "lesson-" + (i + 1) + ".html",
      num: "0" + (i + 1),
    };
  });
assert.equal(lessons.length, 8);
const link = (l) =>
  '<a href="' + l.url + '"><b>' + l.num + "</b>" + l.title + "</a>";
function save(file, title, body) {
  write(
    out + file,
    '<!doctype html><html lang="zh-CN"><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>' +
      title +
      ' · TSQX</title><link rel=stylesheet href=katex.min.css><link rel=stylesheet href=style.css><header><a href=index.html>TSQX <small>几何作图手册</small></a><nav><a href=index.html#contents>目录与搜索</a><a href="https://github.com/vEnhance/tsqx">上游</a><a href="https://github.com/YZDame/tsqx-compiler">Compiler</a><a href="https://github.com/YZDame/tsqx-gen-skill">Skill</a><a href=manual.pdf>PDF ↗</a></nav></header><main>' +
      body +
      "</main></html>",
  );
}
import MarkdownIt from "markdown-it";
import { basename } from "node:path";
const md = new MarkdownIt();
md.inline.ruler.before("escape", "math", (state, silent) => {
  const m = state.src.slice(state.pos).match(/^\$([^$\n]+)\$/);
  if (!m) return false;
  if (!silent) state.push("math", "", 0).content = m[1];
  state.pos += m[0].length;
  return true;
});
md.renderer.rules.math = (tokens, i) => katex.renderToString(tokens[i].content);
const routes = {
  "README.md": "start.html",
  "syntax-reference.md": "syntax.html",
  "theme-guide.md": "themes.html",
  "troubleshooting.md": "help.html",
  "tsqx_example.pdf": "manual.pdf",
};
md.normalizeLink = (url) =>
  /^https:/.test(url) ? url : routes[basename(url)] || basename(url);
for (const path of [
  "examples/build.sh",
  "examples/figures/demo.txt",
  "examples/figures/.tsqxrc.json",
  "examples/figures/reflection.tsqx",
  "examples/figures/theme_demo.tsqx",
  "scripts/build_tsqx.py",
  "scripts/tsqx_theme.py",
  "templates/tsqx/ldgeo.asy",
]) {
  cp("book/" + path, out + basename(path));
}
cp("site/reflection.svg", out + "reflection.svg");
const source = (path) => read("book/" + path, "utf8");
const intro = source("README.md").split(/^## 第 3 步：.*$/m);
const syntax = source("docs/syntax-reference.md").split(/(?=^## 6\. )/m);
const theme = source("docs/theme-guide.md").split(/(?=^## 5\. )/m);
const exercise = source("examples/tsqx_example.tex")
  .split("\\section{完整中文例题实战}")[1]
  .split("\\section{用校验脚本")[0];
const prompt = exercise.match(
  /\\begin\{lstlisting\}.*\n([\s\S]*?)\\end\{lstlisting\}/,
)[1];
function highlight(s) {
  return escape(s).replace(
    /^#.*$|^!.*$|\b(?:dir|foot|incenter|extension|midpoint|circumcircle|orthocenter|circumcenter|otherPt|given|key|aux|mark|cycle|reflpoint|refl|second)\b/gm,
    (m) =>
      m[0] === "#"
        ? "<i>" + m + "</i>"
        : m[0] === "!"
          ? "<em>" + m + "</em>"
          : "<strong>" + m + "</strong>",
  );
}
md.options.highlight = highlight;
const ai =
  "<h2>从题干到源码</h2>" +
  md.render(intro[1].split("## 第 4 步")[0]) +
  "<h2>实战 · 对称点与第二交点</h2><p>" +
  inline(exercise.match(/\\noindent(.*)/)[1]) +
  "</p><details><summary>查看提问模板</summary><pre>" +
  escape(prompt) +
  '</pre></details><img src=reflection.svg alt="直线 BC 上的垂足 D、对称点 P 和 Q、第二交点 T"><p>核对几何关系时，先区分轴对称与中心对称。圆与直线已有公共点 B，所以用 <code>second</code> 求另一个交点。脚本中的四条断言按数值容差检查结果。</p><a download href="reflection.tsqx">下载 reflection.tsqx ↓</a><pre>' +
  highlight(source("examples/figures/reflection.tsqx")) +
  "</pre>";
function chapter(id, title, body) {
  const items = [];
  const html = body
    .replace(/<h2>(.*?)<\/h2>/g, (_, t) => {
      const anchor = "part-" + (items.length + 1);
      items.push(
        '<a href="#' + anchor + '">' + t.replace(/^\d+\. /, "") + "</a>",
      );
      return '<h2 id="' + anchor + '">' + t.replace(/^\d+\. /, "") + "</h2>";
    })
    .replaceAll("<table>", "<div class=scroll tabindex=0><table>")
    .replaceAll("</table>", "</table></div>");
  return {
    title,
    url: id + ".html",
    body:
      "<div class=reading><aside><b>本章内容</b>" +
      items.join("") +
      "</aside><div class=prose>" +
      html +
      "</div></div>",
  };
}
const render = (s) => md.render(s.replace(/^# .*\n/, ""));
const guides = [
  chapter("start", "安装与第一张图", render(intro[0])),
  chapter("syntax", "V2 基础语法与几何构造", render(syntax[0])),
  chapter("checks", "原生代码与几何断言", render(syntax[1])),
  chapter("ai", "用 AI 画几何题", ai),
  chapter("themes", "语义画笔与主题", render(theme[0])),
  chapter("export", "批量导出与 LaTeX 排版", render(theme[1])),
  chapter("help", "常见问题排查", render(source("docs/troubleshooting.md"))),
].map((x, i) => ({ ...x, num: "0" + (i + 1) }));
for (const lesson of lessons) {
  const { file, title, num, src, paragraphs } = lesson;
  lesson.body =
    "<section><div>" +
    paragraphs.join("") +
    '</div><tsqx-example data-source="' +
    file +
    '.tsqx" data-mode="static"><img src="' +
    file +
    '.svg" alt="' +
    title +
    '"><small>图 ' +
    num +
    '　·　手册静态图</small></tsqx-example></section><div class=bar><h2>示例源码</h2><a download href="' +
    file +
    '.tsqx">下载 ' +
    file +
    ".tsqx ↓</a></div><pre>" +
    highlight(src) +
    "</pre>";
}
const pages = [...guides, ...lessons];
pages.forEach((page, i) => {
  const { title, num, url, body } = page;
  save(
    url,
    title,
    '<a href="index.html#contents">← 全书目录</a>　<b>' +
      (i < guides.length ? "教程" : "例题") +
      " / " +
      num +
      "</b><h1>" +
      title +
      "</h1>" +
      body.replaceAll(
        "<pre>",
        "<small class=hint>长行可左右滑动</small><pre tabindex=0>",
      ) +
      "<footer>" +
      (i
        ? '<a href="' + pages[i - 1].url + '">← ' + pages[i - 1].title + "</a>"
        : "<span></span>") +
      (pages[i + 1]
        ? '<a href="' + pages[i + 1].url + '">' + pages[i + 1].title + " →</a>"
        : "<a href=index.html>返回目录</a>") +
      "</footer>",
  );
});
function list(title, group) {
  return (
    "<div class=group><h2>" +
    title +
    "</h2><article>" +
    group
      .map(
        (page) =>
          '<div data-key="' +
          escape(
            page.body.replace(/<[^>]+>/g, " ").replace(/\s+/g, " "),
          ).replaceAll('"', "&quot;") +
          '">' +
          link(page) +
          "</div>",
      )
      .join("") +
    "</article></div>"
  );
}
save(
  "index.html",
  "在线教程",
  '<section><div><b>TSQX　/　V2　　在线教程</b><h1>从三角形到九点圆</h1><p>从第一行点定义开始，学习构造、验证和排版。对照八道例题的矢量图阅读源码，下载后在本地练习。</p><a class=start href=start.html>阅读第一章　→</a></div><img src="' +
    lessons[3].file +
    '.svg" alt="九点圆"></section><div class=bar id=contents><h2>全书目录</h2><input type=search aria-label="搜索全书" placeholder="搜索章节、例题或代码"></div>' +
    list("教程", guides) +
    list("经典几何构型", lessons) +
    '<p hidden role=status>没有匹配的内容</p><script src="search.js"></script>',
);
cp("site/search.js", out + "search.js");
