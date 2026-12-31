# TSQX 中文入门指南

TSQX 是一种简洁的平面几何纯文本作图语言：你只需用几行文字写出点、圆、垂足、交点等几何关系，它就能通过 Asymptote 渲染出锐利、精确的矢量 PDF。
无论是日常备课、整理竞赛讲义，还是让 AI 帮忙画题图，它都比手算坐标省心得多。

本书使用上游 [vEnhance/tsqx](https://github.com/vEnhance/tsqx) `v2.0.0`；`book/` 目录额外提供这套中文手册、可运行示例、配色主题库（`book/templates/tsqx/ldgeo.asy`）和辅助脚本（`book/scripts/tsqx_theme.py`、`book/scripts/build_tsqx.py`）。

## 第 1 步：配置环境

按你的使用习惯选一条路线即可。

### 路线 A：用 VS Code 插件最快上手（推荐新手）

1. 在 VS Code 扩展市场安装 [TSQX Compiler](https://marketplace.visualstudio.com/items?itemName=LYDT.tsqx-compiler)（源码见 [YZDame/tsqx-compiler](https://github.com/YZDame/tsqx-compiler)）。
2. 新建或打开任意 `.tsqx` 文件，侧边栏就会实时显示 SVG 预览——边改代码边看图，不需要先装 Python。
3. 如果想在保存时自动导出 PDF，还需要本机装好 [Asymptote](https://asymptote.sourceforge.io/) 和 TeX 发行版（含 `pdflatex`，如 TeX Live、MacTeX 或 MiKTeX）；
   如需 SVG/PNG 导出或 Asymptote 预览回退，建议同时安装 Poppler（`pdftocairo`）。

常用扩展设置（大多数情况保持默认即可）：

- `tsqx.theme`：主题名称，默认 `auto`（根据项目配置或代码自动选择）。
- `tsqx.scale`：画布宽度预设，可选 `default`、`compact`、`standard`、`wide`。
- `tsqx.extraTsqxArgs`：传给 `tsqx` 的参数数组，默认 `["-p"]`。
- `tsqx.transpilerBackend`：默认 `"typescript"`（内置即时转译），也可改为 `"auto"` 或 `"python"`。
- `tsqx.themeScriptPath`：可选，指向 `book/scripts/tsqx_theme.py`（支持 `${workspaceFolder}` / `${fileDirname}`；留空时会自动查找环境变量 `TSQX_THEME_SCRIPT`，以及从源文件向上到工作区根目录的各级目录）。
- `tsqx.pythonPath` / `tsqx.customLdgeoPath`：按需指定 Python 解释器或自定义 `ldgeo.asy` 路径。

### 路线 B：命令行安装

先确认本机有 Python 3.11+、Asymptote（`asy`）和 TeX（`pdflatex`），然后安装 `tsqx`：

```bash
# 方式 1：在上游 tsqx 源码根目录安装
python3 -m pip install -e .

# 方式 2：不克隆仓库，直接从上游安装
python3 -m pip install "git+https://github.com/vEnhance/tsqx.git@v2.0.0"
```

运行下面两条命令确认就绪：

```bash
tsqx --version   # 应输出 2.0.0
asy --version
```

## 第 2 步：3 分钟画出第一张图

新建一个文件 `tri.tsqx`，写入下面 4 行：

```text
~triangle A B C
D 270 = foot A B C
A--B--C--cycle / 0.1 lightcyan / blue
A--D / dashed gray
```

逐行看它在干什么：

1. `~triangle A B C`：在单位圆上摆出一个现成的三角形 `ABC`，自动画点并贴上字母标签。
2. `D 270 = foot A B C`：求 `A` 到直线 `BC` 的垂足 `D`，并把标签放在 `D` 的正下方（`270` 度）。
3. `A--B--C--cycle / 0.1 lightcyan / blue`：画出封闭三角形，内部填 10% 透明浅青色，边框用蓝色。
4. `A--D / dashed gray`：用灰色虚线画出高线 `AD`。

在终端运行这两条命令，就能得到矢量图 `tri.pdf`：

```bash
tsqx -p tri.tsqx > tri.asy
asy -f pdf tri.asy
```

也可以直接试试仓库里现成的例子 [`examples/figures/demo.txt`](examples/figures/demo.txt)（`.txt` 后缀同样能编译）。

想系统掌握点、线、圆、标签方向和常见几何构造函数，继续读[语法速查手册](docs/syntax-reference.md)或直接翻阅[完整中文手册 PDF](examples/tsqx_example.pdf)。

## 第 3 步：搭配 AI 画几何题

与其让 AI 手算坐标、吐出上百行难改的 TikZ，不如让它先写十几行声明式 TSQX——你几秒钟就能看懂构造对不对，还能顺手微调标签。

配合 [YZDame/tsqx-gen-skill](https://github.com/YZDame/tsqx-gen-skill)（技能名 `$tsqx-gen`）只需 4 步：

1. **安装技能**：把仓库克隆到你的技能目录（其他支持 `SKILL.md` 的 AI 编程助手也可直接导入该仓库）：

   ```bash
   git clone https://github.com/YZDame/tsqx-gen-skill.git "${CODEX_HOME:-$HOME/.codex}/skills/tsqx-gen-skill"
   ```

2. **贴入题目与朝向要求**：把题干发给 AI，并顺手交代画图用途、底边朝向等细节。可以直接复制下面的模板：

   ```text
   请用 $tsqx-gen 为下面这道几何题生成 TSQX 代码：
   - 题目：在锐角三角形 ABC 中，D 是 A 在 BC 上的垂足，M 是 BC 中点……（替换为你的题干）
   - 用途：仅画题干原图，不要提前画出解题辅助线
   - 朝向：底边 BC 水平，AB < AC，标签不要压线
   - 验证：请附上关键几何关系的断言（如垂直、共线、等距）
   ```

3. **在 VS Code 里预览并核对断言**：技能默认按 `Assumptions`、`Geometry Parse`、`TSQX`、`Checks`、`Open Questions` 五段输出，
   方便你一眼分清哪些是题设条件、哪些是绘图取向猜测。把 `TSQX` 代码存成 `.tsqx` 文件放进 VS Code 预览，再看断言是否通过。

4. **微调标签并导出**：若某个字母挡住线段，只改那一行的方向角（如把 `M 270` 改成 `M 235`），然后导出 PDF。

如果需要用命令行批量复核生成结果，可在 `tsqx-gen-skill` 目录下运行：

```bash
# 纯原生检查
python3 scripts/verify_tsqx_pipeline.py --theme none --no-cache --output-dir /tmp/tsqx-check testdata/v2.tsqx

# 带配色主题检查
python3 scripts/verify_tsqx_pipeline.py --theme okabe-ito \
  --theme-script /path/to/tsqx-guide/book/scripts/tsqx_theme.py \
  --output-dir /tmp/tsqx-themed testdata/pedal.tsqx
```

## 第 4 步：进阶——统一配色与批量出图

画一两张草图时，直接写 `blue`、`red`、`dashed` 就够用了。
当你准备整份讲义或试卷、希望所有图风格统一且能随时切换彩色版与黑白打印版时，可以用 `book/scripts/tsqx_theme.py`（仅依赖 Python 3.11+ 标准库）：

```bash
python3 book/scripts/tsqx_theme.py -p book/examples/figures/fig1.tsqx > fig1.asy
asy -f pdf fig1.asy
```

主题脚本内置 5 种主配色（默认为色盲友好的 `okabe-ito`）：

- `okabe-ito`（默认）：对比清晰，色盲友好，适合大多数讲义和电子文档。
- `latte`：柔和清新的浅色纸感配色。
- `tol-muted`：沉稳克制的低饱和配色，适合学术风格。
- `matlab`：经典工程蓝橙绿配色，辨识度高。
- `colormath`：偏深沉稳重的印刷感配色。

黑白打印试卷可直接用 `--theme print`。更多细节（语义画笔、项目配置文件、1:1 尺寸匹配）见[主题与排版指南](docs/theme-guide.md)。

常用进阶命令：

```bash
# 批量编译目录中的所有 .tsqx（可加 --scale compact|standard|wide 或 -j 并行）
python3 book/scripts/build_tsqx.py book/examples/figures/ --theme okabe-ito --standalone

# 查看全部可选主题名
python3 book/scripts/tsqx_theme.py --list-themes

# 重新构建本手册 PDF（需 Python 3.11+、Asymptote、pdfLaTeX、XeLaTeX 与中文字体、latexmk）
sh book/examples/build.sh
```

## 常用文档导航

- [完整中文手册 PDF](examples/tsqx_example.pdf)：从入门、AI 实战例题到 8 个经典几何构型图鉴。
- [语法速查手册](docs/syntax-reference.md)：点、线、圆、几何构造函数与容易踩坑的细节。
- [主题与排版指南](docs/theme-guide.md)：语义画笔、配色对比、批量构建与 LaTeX 尺寸规范。
- [常见问题排查](docs/troubleshooting.md)：按报错类型速查解决办法。
- [English Guide](README_EN.md)：英文精简入门。
- 上游语言文档：[SPEC.md](https://github.com/vEnhance/tsqx/blob/v2.0.0/docs/SPEC.md) · [FUNCTIONS.md](https://github.com/vEnhance/tsqx/blob/v2.0.0/docs/FUNCTIONS.md)
