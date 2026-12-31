import {
  readFileSync as read,
  writeFileSync as write,
  cpSync as cp,
  mkdirSync,
} from "node:fs";
import { execFileSync } from "node:child_process";

import assert from "node:assert/strict";

const base = "book/examples/",
  out = "site/content/public/";
mkdirSync(out, { recursive: true });
cp(base + "tsqx_example.pdf", out + "manual.pdf");

const tick = String.fromCharCode(96);
function inline(s) {
  return s
    .replaceAll("\\textasciitilde{}", "~")
    .replaceAll("\\_", "_")
    .replace(/\\code\{([^{}]*)\}/g, (_, m) => tick + m + tick)
    .replace(/\\textbf\{([^{}]*)\}/g, "**$1**")
    .replace(/\\\((.*?)\\\)/g, (_, m) => "$" + m + "$");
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
    ].map(([, label, text]) => "## " + label + "\n\n" + inline(text));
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
import { basename } from "node:path";
const routes = {
  ".tsqxrc.json": "tsqxrc.json",
  "README.md": "start.html",
  "syntax-reference.md": "syntax.html",
  "theme-guide.md": "themes.html",
  "troubleshooting.md": "help.html",
  "tsqx_example.pdf": "manual.pdf",
};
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
  cp("book/" + path, out + (routes[basename(path)] || basename(path)));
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
const fence = (code, lang = "tsqx") =>
  tick.repeat(3) + lang + "\n" + code.trimEnd() + "\n" + tick.repeat(3);
function example(file, title, src) {
  return (
    '<Example file="' +
    file +
    '" title="' +
    title +
    '"/>\n\n## 示例源码\n\n' +
    fence(src)
  );
}
function chapter(id, text, body) {
  const md = body
    .replace(/^# .*\n/, "")
    .replace(/^## \d+\. /gm, "## ")
    .replace(
      /\]\((?!https?:)([^)]+)\)/g,
      (_, path) => "](/" + (routes[basename(path)] || basename(path)) + ")",
    )
    .replace(
      /\[([^\]]+)\]\(\/([\w.-]+\.(?:tsqx|asy|py|sh))\)/g,
      (_, label, file) =>
        '<a download href="/tsqx-guide/' +
        file +
        '">' +
        label.replaceAll(tick, "") +
        "</a>",
    )
    .replace(
      /^(\s*)\x60{3}text\n(?=[ \t]*[#~A-Z!])/gm,
      (_, space) => space + tick.repeat(3) + "tsqx\n",
    );
  write("site/content/" + id + ".md", "# " + text + "\n\n" + md.trim() + "\n");
  return { text, link: id === "index" ? "/" : "/" + id };
}
const ai =
  "## 从题干到源码\n\n" +
  intro[1].split("## 第 4 步")[0] +
  "\n## 实战 · 对称点与第二交点\n\n" +
  inline(exercise.match(/\\noindent(.*)/)[1]) +
  "\n\n::: details 查看提问模板\n" +
  fence(prompt, "text") +
  "\n:::\n\n核对几何关系时，先区分轴对称与中心对称。圆与直线已有公共点 B，所以用 " +
  tick +
  "second" +
  tick +
  " 求另一个交点。脚本中的四条断言按数值容差检查结果。\n\n" +
  example(
    "reflection",
    "对称点与第二交点",
    source("examples/figures/reflection.tsqx"),
  );
const guides = [
  chapter("start", "安装与第一张图", intro[0]),
  chapter("syntax", "V2 基础语法与几何构造", syntax[0]),
  chapter("checks", "原生代码与几何断言", syntax[1]),
  chapter("ai", "用 AI 画几何题", ai),
  chapter("themes", "语义画笔与主题", theme[0]),
  chapter("export", "批量导出与 LaTeX 排版", theme[1]),
  chapter("help", "常见问题排查", source("docs/troubleshooting.md")),
];
const gallery = lessons.map(({ title, file, src, paragraphs }, i) =>
  chapter(
    "lesson-" + (i + 1),
    title,
    paragraphs.join("\n\n") + "\n\n" + example(file, title, src),
  ),
);
const home = chapter(
  "index",
  "TSQX 几何作图手册",
  intro[0].split("\n")[2] +
    "\n\n## 从第一张图开始\n\n先读[安装与第一张图](start.html)，再查阅 [V2 语法](syntax.html)。已有基础的读者可以直接进入[经典例题](lesson-1.html)，或[下载完整 PDF](manual.pdf)。\n\n## 九点圆\n\n![九点圆](/fig4_ninepoint.svg)\n\n三边中点、三高垂足和三个欧拉中点位于同一个圆上。对照[九点圆例题](lesson-4.html)，查看各点的构造和共圆断言。\n\n## 配套工具\n\n- [上游语言与 CLI](https://github.com/vEnhance/tsqx)\n- [VS Code 扩展](https://github.com/YZDame/tsqx-compiler)\n- [AI 作图技能](https://github.com/YZDame/tsqx-gen-skill)",
);
write(
  "site/.vitepress/nav.json",
  JSON.stringify([
    home,
    { text: "教程", items: guides },
    { text: "经典几何构型", items: gallery },
  ]),
);
