# TSQX 几何作图手册

[阅读 PDF](book/examples/tsqx_example.pdf) · [中文指南](book/README.md) · [English](book/README_EN.md) · [迁移演练](migration/README.md)

语言与 CLI 以 [上游 v2.0.0](https://github.com/vEnhance/tsqx/tree/v2.0.0) 为准。本项目保留手册、主题、例图和构建脚本。许可证见 LICENSE。

## 在线教程

需要 Node 22+、Poppler 和 Python 3。运行 npm ci、npm run build、npm start，打开 http://127.0.0.1:8090/ 。另开终端用已安装 Playwright 和系统 Chromium 的 Python 运行 python3 site/check.py。

七章教程从 book/README.md 和 book/docs 提取安装、V2 语法、断言、AI 工作流、主题、排版与排错内容。AI 实战题干和提问模板来自 TeX，示例直接读取 reflection.tsqx。首页搜索覆盖教程、例题和源码。

页面从 TeX 的八个例题小节提取标题和正文，KaTeX 在构建时处理公式。源码、下载内容与高亮共用同一份 .tsqx。插图由随书 PDF 转 SVG，保留 classic 设定。修改构造后请同步复核归档插图。自定义元素 tsqx-example 的 data-source 为相对源码地址，data-mode 为 static。未来组件应在工作线程返回可用结果后再替换图像，加载失败保留图与下载。尚无编辑或拖拽。

## 排印

Python 3.11+ 虚拟环境内安装上游和 pytest，再准备 Asymptote、latexmk、XeLaTeX、ctex、Noto CJK 和常用 LaTeX 扩展包。

    python3 -m pip install git+https://github.com/vEnhance/tsqx.git@v2.0.0 pytest
    python3 -m pytest book/tests
    sh book/examples/build.sh

新图使用 book/scripts/tsqx_theme.py 注入 ldgeo，默认 Okabe–Ito。原 fork 702e3be 的 CLI 默认为 V1，可传 --v2。旧项目需在单独环境固定该版本，不能把此参数直接传给上游。详见 [浏览器试验](lab/README.md)。

## 重绘 AI 章节的静态图

在已安装上游 CLI 和排印依赖的环境中，从仓库根目录执行以下命令。验证断言通过后，再运行 npm run build。

    stage=$(mktemp -d)
    tsqx -p book/examples/figures/reflection.tsqx > "$stage/reflection.asy"
    (cd "$stage" && asy -f pdf reflection.asy)
    pdftocairo -svg "$stage/reflection.pdf" site/reflection.svg
