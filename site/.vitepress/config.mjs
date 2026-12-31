import { defineConfig } from "vitepress";
import sidebar from "./nav.json";
export default defineConfig({
  lang: "zh-CN",
  title: "TSQX 作图手册",
  base: "/tsqx-guide/",
  srcDir: "content",
  outDir: "../dist",
  description: "中文几何作图教程与竞赛例题",
  markdown: {
    math: true,
    languages: [
      {
        name: "tsqx",
        scopeName: "source.tsqx",
        patterns: [
          { match: "#.*$", name: "comment.line" },
          { match: "^!\\w+", name: "keyword.control" },
          {
            match:
              "~\\w+|\\b(dir|foot|midpoint|incenter|circumcircle|circumcenter|orthocenter|second|refl|reflpoint|extension|otherPt|incircle|IP|CP|rightanglemark|cycle)\\b",
            name: "entity.name.function",
          },
          {
            match:
              "\\b(key|aux2?|mark|circ2?|given|fill[12]|accent|dashed|blue|red)\\b",
            name: "constant.language",
          },
          { match: "-?\\b[0-9]+(\\.[0-9]+)?\\b", name: "constant.numeric" },
        ],
      },
    ],
  },
  themeConfig: {
    sidebar,
    outline: { level: [2, 3], label: "本页目录" },
    docFooter: { prev: "上一章", next: "下一章" },
    sidebarMenuLabel: "章节目录",
    returnToTopLabel: "回到顶部",
    darkModeSwitchLabel: "外观",
    lightModeSwitchTitle: "浅色模式",
    darkModeSwitchTitle: "深色模式",
    nav: [
      { text: "手册 PDF", link: "/tsqx-guide/manual.pdf", target: "_blank" },
      {
        text: "配套工具",
        items: [
          { text: "上游 TSQX", link: "https://github.com/vEnhance/tsqx" },
          {
            text: "VS Code 扩展",
            link: "https://github.com/YZDame/tsqx-compiler",
          },
          {
            text: "AI 作图技能",
            link: "https://github.com/YZDame/tsqx-gen-skill",
          },
        ],
      },
    ],
    search: {
      provider: "local",
      options: {
        miniSearch: {
          options: {
            // MiniSearch uses prefix matching. Index Chinese word starts even without spaces.
            tokenize(text) {
              const terms =
                text.match(/[\p{Script=Han}]+|[\p{L}\p{N}_]+/gu) || [];
              return terms.flatMap((term) =>
                /^\p{Script=Han}/u.test(term)
                  ? Array.from(term, (_, i) => term.slice(i, i + 12))
                  : [term, ...term.split("_")],
              );
            },
          },
        },
        translations: {
          button: { buttonText: "搜索全书", buttonAriaLabel: "搜索全书" },
          modal: {
            displayDetails: "显示详情",
            resetButtonTitle: "清空",
            noResultsText: "没有匹配的内容",
            footer: {
              selectText: "选择",
              navigateText: "切换",
              closeText: "关闭",
            },
          },
        },
      },
    },
  },
});
