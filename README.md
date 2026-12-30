# TSQX（中文增强版）

本仓库基于上游 [vEnhance/tsqx](https://github.com/vEnhance/tsqx) 维护，但项目定位更偏向“文档 + 实例”：

- 以中文教程文档为主入口
- 提供可直接运行的 examples 示例工程
- 保留 TSQX 核心代码，便于对照上游能力

英文说明请看 [README_EN.md](README_EN.md)。

## TSQX 工具与文档导航

这是 **TSQX 中文学习入口**，不是独立发布的新版 TSQX 编译器。

- **完全手册**：[《11 分钟学会 tsqx：竞赛几何作图完全手册》PDF](examples/tsqx_example.pdf) 及其 [LaTeX 源码](examples/tsqx_example.tex)
- **进阶参考**：[语法与几何函数参考](docs/syntax-reference.md) · [语义化主题指南](docs/theme-guide.md) · [编译与故障排查](docs/troubleshooting.md)
- **共享主题与几何库**：[`templates/tsqx/ldgeo.asy`](templates/tsqx/ldgeo.asy)（`latte` / `tol-muted` / `okabe-ito` / `matlab` / `colormath`，保留既有主题与几何断言）
- **VS Code 扩展**：[YZDame/tsqx-compiler](https://github.com/YZDame/tsqx-compiler)（编译、实时预览、主题切换、独立导出与词法防错诊断）
- **AI 作图 Skill**：[YZDame/ld-stack](https://github.com/YZDame/ld-stack)（`skills/tsqx-gen`，从自然语言或参考图生成带断言与语义样式的 TSQX）
- **上游语言实现**：[vEnhance/tsqx](https://github.com/vEnhance/tsqx)（语法与编译器实现的权威来源）

## 选择 v2 入口

[TSQX Compiler 0.8.0](https://marketplace.visualstudio.com/items?itemName=LYDT.tsqx-compiler) 在 VS Code 中默认使用 v2。打开 [反射与第二交点](examples/figures/reflection.tsqx) 即可预览。旧工作区在 `.vscode/settings.json` 中设置 `"tsqx.extraTsqxArgs": ["-p", "--v1"]`。迁移后移除 `--v1` 或换成 `--v2`。

命令行需要 Python 3.11+、Asymptote 和含 pdfLaTeX 的 TeX 发行版。以下两个 `tsqx` 程序请分开安装。

**上游 v2.0.0** 在仓库外使用独立虚拟环境，复制 `reflection.tsqx` 到当前目录。上游不接收 `--v2` 或 `--theme`。

```bash
python3 -m pip install 'git+https://github.com/vEnhance/tsqx.git@v2.0.0'
tsqx -p reflection.tsqx > reflection.asy
asy -f pdf reflection.asy
```

**Book 分支** 在另一虚拟环境中从仓库根目录运行。此入口保留 v1 默认值，旧图省略 `--v2`，不传 `--v1`。新语义图默认 Okabe–Ito，示例目录的历史图按配置保留 classic。

```bash
python3 -m pip install -e .
tsqx --v2 -p examples/figures/fig1.tsqx > lesson.asy
asy -f pdf lesson.asy
```

## 重建中文手册

另需 XeLaTeX、中文支持和 latexmk。在仓库根目录运行 `sh examples/build.sh`。脚本使用本地 v2 转换器，在临时目录渲染插图，成功后更新 [手册 PDF](examples/tsqx_example.pdf)，保留归档插图。`scripts/build_tsqx.py` 仍用于 v1。

## 上游与语法高亮

`tsqx/v2` 引入[上游 v2.0.0](https://github.com/vEnhance/tsqx/tree/v2.0.0) 的 MIT 解析器与操作模块，并调整了导入路径。PyPI 上的 `tsqx` 由上游发布。编辑器另可使用 [NeoVim TreeSitter](https://github.com/extouchtriangle/tree-sitter-tsqx) 或 [Vim 语法文件](https://github.com/vEnhance/dotfiles/blob/main/vim/after/syntax/tsqx.vim)。
