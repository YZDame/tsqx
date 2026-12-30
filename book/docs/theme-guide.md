# 主题与排版指南

当你只画一两张练习草图时，直接写 `blue`、`red`、`dashed` 就足够快了。
但如果你要整理一整套讲义、试卷或课件，希望几十张图看起来像出自同一本出版物——而且随时能在彩色电子版和黑白打印版之间一键切换——
用语义画笔配合 [`ldgeo.asy`](../templates/tsqx/ldgeo.asy) 会省心很多。

## 1. 什么时候用原生颜色，什么时候用语义画笔

- **用原生颜色（`blue`、`gray(0.55)`、`dashed`）**：单张临时示意图、给学生快速发的一道解答、或者不想引入主题脚本的纯原生 `.tsqx` 文件。
- **用语义画笔（`given`、`aux`、`key`、`circ`……）**：讲义/试卷/课件等成套插图，或希望同一份源码按用途切换配色和黑白打印效果。

思路很简单：在 `.tsqx` 里不写死“红色粗线”或“深蓝细线”，只写“这条线是题设骨架（`given`）还是核心结论（`key`）”。具体颜色、线宽和虚实全交给编译时的主题决定。

## 2. 语义画笔令牌表

[`book/templates/tsqx/ldgeo.asy`](../templates/tsqx/ldgeo.asy) 共定义了 15 个语义画笔令牌。下面是它们的作用及默认主题 `okabe-ito` 下的实际视觉参数：

### 核心 11 令牌（覆盖绝大多数平面几何图）

| 令牌      | 角色与典型用途                  | `okabe-ito` 默认色值与线型     |
| --------- | ------------------------------- | ------------------------------ |
| `given`   | 题设主骨架（主三角形、已知边）  | `#222222` 实线，`0.75`         |
| `aux`     | 常规辅助线（高线、中线、连线）  | `#808080` 虚线，`0.55`         |
| `aux2`    | 次级辅助线（半径、中位三角形）  | `#808080` 点线，`0.55`         |
| `key`     | 核心焦点（欧拉线、根轴、极线）  | `#D55E00` 实线，`1.05`         |
| `accent`  | 次要焦点（切线、对称关系、角）  | `#A66B00` 实线，`0.95`         |
| `circ`    | 主圆（如外接圆）                | `#0072B2` 实线，`0.70`         |
| `circ2`   | 次圆或垂足/中点辅助图形         | `#009E73` 实线，`0.52`         |
| `mark`    | 直角记号、角弧、等长刻度线      | `#555555` 实线，`0.55`         |
| `fill1`   | 第一层淡填色（多用于主三角形）  | `#0072B2`，透明度 `0.10`       |
| `fill2`   | 第二层淡填色（内切圆、垂足等）  | `#009E73`，透明度 `0.10`       |
| `fillkey` | 强调淡填色（重点区域或第三圆）  | `#D55E00`，透明度 `0.10`       |

### 扩展 4 令牌（按对象角色或结论状态区分）

| 令牌      | 角色与用途                     | 默认映射（`okabe-ito`）         |
| --------- | ------------------------------ | ------------------------------- |
| `maintri` | 主三角形专用描边               | 同 `given`                      |
| `incirc`  | 内切圆专用描边                 | `#009E73` 实线，`0.70`          |
| `related` | 关联几何对象                   | 同 `accent`                     |
| `claim`   | 待证结论或猜想中的线段         | `key + dashed`                  |

> 提醒：多个图层叠加时，建议先把所有填色写在前面（如 `A--B--C--cycle / fill1 / nullpen`），再画圆周和线段，避免半透明色块盖住线条。样本代码可看 [`examples/figures/theme_demo.tsqx`](../examples/figures/theme_demo.tsqx)。

## 3. 五种主配色与黑白打印

默认主题为 `okabe-ito`，基础字号 `9.5pt`，黑点系数 `dotfactor = 4.2`。以下是 5 种主配色的核心色值对比（均摘自 `ldgeo.asy`）：

| 主题名      | 视觉气质                   | `given`   | `key`     | `accent`  | `circ`    | `circ2`   | `fill1` / `fill2` 透明度 |
| ----------- | -------------------------- | --------- | --------- | --------- | --------- | --------- | ------------------------ |
| `okabe-ito` | 色盲友好、对比明快（默认） | `#222222` | `#D55E00` | `#A66B00` | `#0072B2` | `#009E73` | `0.10` / `0.10`          |
| `latte`     | 柔和清新、纸感轻松         | `#4C4F69` | `#D20F39` | `#8839EF` | `#1E66F5` | `#31801E` | `0.10` / `0.10`          |
| `tol-muted` | 低饱和克制、学术沉稳       | `#25262B` | `#882255` | `#AA4499` | `#332288` | `#117733` | `0.10` / `0.10`          |
| `matlab`    | 清晰工程风、蓝橙辨识高     | `#222222` | `#D95319` | `#7E2F8E` | `#0072BD` | `#567E1E` | `0.10` / `0.10`          |
| `colormath` | 偏深稳重、适合印刷排版     | `#1B2028` | `#973F05` | `#802487` | `#08468B` | `#0B582B` | `0.08` / `0.09`          |

其余内置预设：

| 预设名         | 适用场景与特点                                                                                     |
| -------------- | -------------------------------------------------------------------------------------------------- |
| `print`        | 黑白激光打印专用：用纯灰阶填充（`gray(0.94/0.86/0.78)`，无半透明），用线宽与虚实区分层级           |
| `classic`      | 经典教材蓝红绿配色，示例目录的 `.tsqxrc.json` 当前指定了它                                         |
| `flexoki`      | 温暖米纸风格（深墨黑 + 砖红 + 群青）                                                               |
| `slides`       | 教室投影放大版：字号 `11pt`、线宽加粗（`0.75`–`1.55`，主线 `1.05`–`1.55`）、黑点 `dotfactor = 5.0` |
| `evan`         | 原生 Asymptote 鲜明配色（`black`/`red`/`blue`/`orange`），`maintri` 加粗                           |
| `okabe-ito-v1` | 可选 Okabe–Ito 变体（`circ2` 线宽 `0.70`，`mark` 为 `#808080`）                                    |
| `none`         | 不注入 `ldgeo.asy`，输出纯原生上游结果                                                             |
| `auto`         | 按项目配置和源码内容自动判断（见第 4 节）                                                          |

## 4. 使用 `tsqx_theme.py` 的三种方式

[`book/scripts/tsqx_theme.py`](../scripts/tsqx_theme.py) 仅依赖 Python 3.11+ 标准库，把 `ldgeo.asy` 直接内联到生成的 `.asy` 文件里，不污染你的 `.tsqx` 源码。

### 方式一：直接端到端运行

最简单的一步到位用法：

```bash
# 使用默认自动判断（检测到语义画笔时启用 okabe-ito）
python3 book/scripts/tsqx_theme.py -p book/examples/figures/fig1.tsqx > fig1.asy
asy -f pdf fig1.asy

# 显式指定主题和画幅宽度
python3 book/scripts/tsqx_theme.py -p -s 7.5cm --theme print book/examples/figures/theme_demo.tsqx > demo_print.asy
asy -f pdf demo_print.asy

# 查看全部 11 个命名主题与 none（加 --json 还会列出 auto）
python3 book/scripts/tsqx_theme.py --list-themes
```

### 方式二：项目配置文件（`.tsqxrc.json` / `project.yaml`）

在整套讲义目录下放一个 `.tsqxrc.json`，就能给全目录设统一主题，也可以对个别文件单独指定：

```json
{
  "theme": "okabe-ito",
  "fileThemes": {
    "fig1.tsqx": "classic",
    "print_sheet.tsqx": "print"
  }
}
```

也可以在项目根目录的 `project.yaml` 里写一行：

```yaml
tsqx_theme: okabe-ito
```

解析优先级从高到低为：

1. 命令行 `--theme` 参数（不为 `auto` 时）
2. 从源文件所在目录逐层向上遍历，**同一目录内**依次检查：`.tsqxrc.json` 的 `fileThemes`（精确匹配相对路径）→ 同文件的 `theme` → 同目录 `project.yaml` 的 `tsqx_theme:`
   （命中即停止，更近目录的 `project.yaml` 会覆盖更上层目录的 `.tsqxrc.json`）
3. 各级目录均未配置时，自动识别源码是否包含语义画笔或 `ldgeo.asy` 辅助函数：包含则选 `okabe-ito`，普通图保持 `none`

实际样例可参考 [`book/examples/figures/.tsqxrc.json`](../examples/figures/.tsqxrc.json)。

### 方式三：管道后处理（`--from-asy`）

如果上游 `tsqx` 已在别处跑完，只想给生成的 `.asy` 补上主题，可以用 `--from-asy`：

```bash
tsqx -p -s 7.5cm fig.tsqx | python3 book/scripts/tsqx_theme.py --from-asy --theme okabe-ito > fig.asy
```

通过标准输入传 `.asy` 时，如果想同时触发目录里的 `.tsqxrc.json` / `project.yaml` 发现，可加上 `--source /path/to/fig.tsqx`。
注意 `-p`、`-s`、`-b`、`-t`、`--tsqx-cmd` 不能与 `--from-asy` 同时传入。

### 在 VS Code 里使用主题

VS Code 扩展 `TSQX Compiler` 默认 `tsqx.theme` 为 `auto`，会自动从源文件向上到工作区根目录查找 `book/scripts/tsqx_theme.py`
（也可通过 `tsqx.themeScriptPath` 或环境变量 `TSQX_THEME_SCRIPT` 手动指定）。
你还可以设置 `tsqx.scale`、`tsqx.pythonPath` 和 `tsqx.customLdgeoPath`。

## 5. 批量出图：`build_tsqx.py`

目录里有几十张图时，用 [`book/scripts/build_tsqx.py`](../scripts/build_tsqx.py) 批量并行编译更省力：

```bash
# 编译整个目录并内联主题（方便单独分享 .asy）
python3 book/scripts/build_tsqx.py book/examples/figures/ --theme okabe-ito --standalone

# 按标准宽度输出到独立目录，并顺便生成 180 DPI PNG 供检查
python3 book/scripts/build_tsqx.py book/examples/figures/ --scale standard --output-dir /tmp/out --check-png
```

常用参数：

- `--theme <名称>`：统一覆盖配色主题。
- `--scale compact|standard|wide`：预设宽度（分别对应 `5.5cm`、`7.5cm`、`11.5cm`），也可直接用 `--size 8cm`。
- `--standalone`：将 `ldgeo.asy` 和当前主题内联进 `.asy`，脱离本仓库也能单独编译。
- `--no-pdf`：仅生成 `.asy`，不调用 `asy`。
- `-j <N>`：指定并行线程数。
- `--no-cache`：强制全部重编，跳过增量缓存。

如果想重建仓库自带的整本中文手册 PDF，在仓库根目录运行 `sh book/examples/build.sh` 即可。

## 6. 与 LaTeX 的 1:1 物理尺寸配合

给图设好正确宽度后，在 LaTeX 里**用同样的宽度插入**，字号（`9.5pt`）和线宽（`0.75` 等）才会与正文比例协调、不被意外缩放变形：

| 预设名     | 编译宽度 (`-s` / `--scale`) | 推荐用途                         | LaTeX 嵌入写法                                      |
| ---------- | --------------------------- | -------------------------------- | --------------------------------------------------- |
| `compact`  | `5.5cm`                     | 双栏试卷、并排对比、旁注小图     | `\includegraphics[width=5.5cm]{figures/fig.pdf}`    |
| `standard` | `7.5cm`                     | 单栏讲义、常规题图（最常用）     | `\includegraphics[width=7.5cm]{figures/fig.pdf}`    |
| `wide`     | `11.5cm`                    | 多圆交错、大场景复杂构型、题头图 | `\includegraphics[width=11.5cm]{figures/fig.pdf}`   |

切忌先按默认 `8cm` 渲染再在 LaTeX 里硬缩到 `4cm`，那样会让 `9.5pt` 的字母变成难以看清的蚂蚁字，线条也会发虚。

遇到颜色或编译问题，请查阅[常见问题排查](troubleshooting.md)。
