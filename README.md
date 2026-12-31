# TSQX 几何作图手册

[阅读 PDF](book/examples/tsqx_example.pdf) · [中文指南](book/README.md) · [English](book/README_EN.md)

语言与 CLI 以 [上游 v2.0.0](https://github.com/vEnhance/tsqx/tree/v2.0.0) 为准。本项目保留手册、主题、例图和构建脚本。许可证见 LICENSE。

## 在线教程

需要 Node 22+、Poppler 和 Python 3。运行 `npm ci` 和 `npm run build` 使用 VitePress 默认文档主题生成 dist/。GitHub Pages 的发布源选择 GitHub Actions，推送 main 会触发构建、浏览器检查和发布。部署后的网址以 Actions 的 github-pages 环境为准。

七章教程从 book/README.md 和 book/docs 提取安装、V2 语法、断言、AI 工作流、主题、排版与排错内容。AI 实战题干和提问模板来自 TeX，示例直接读取 reflection.tsqx。首页搜索覆盖教程、例题和源码。

页面从 TeX 的八个例题小节提取标题和正文，VitePress 通过 MathJax 在构建时排版公式，Shiki 负责 TSQX 代码高亮。源码、下载内容与高亮共用同一份 .tsqx。插图由随书 PDF 转 SVG，保留 classic 设定。修改构造后请同步复核归档插图。页面提供静态图和源码下载，编辑请使用本地工具。

## 排印

Python 3.11+ 虚拟环境内安装上游和 pytest，再准备 Asymptote、latexmk、XeLaTeX、ctex、Noto CJK 和常用 LaTeX 扩展包。

    python3 -m pip install git+https://github.com/vEnhance/tsqx.git@v2.0.0 pytest
    python3 -m pytest book/tests
    sh book/examples/build.sh

新图使用 book/scripts/tsqx_theme.py 注入 ldgeo，默认 Okabe–Ito。[原 fork 702e3be](https://github.com/YZDame/tsqx/tree/702e3be451848b75dc6296a033b3b30f1409864b) 的 CLI 默认为 V1，可传 --v2。旧项目需在单独环境固定该版本，不能把此参数直接传给上游。详见 [浏览器试验](lab/README.md)。

## 重绘 AI 章节的静态图

在已安装上游 CLI 和排印依赖的环境中，从仓库根目录执行以下命令。验证断言通过后，再运行 npm run build。

    stage=$(mktemp -d)
    tsqx -p book/examples/figures/reflection.tsqx > "$stage/reflection.asy"
    (cd "$stage" && asy -f pdf reflection.asy)
    pdftocairo -svg "$stage/reflection.pdf" site/reflection.svg
