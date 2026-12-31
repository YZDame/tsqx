# TSQX 语法速查手册

这份手册按你真正写图的顺序组织：先看懂一张完整的图，再查点、线、圆、几何构造函数，最后了解算式细节、原生 Asymptote 和常用命令行参数。
想从头搭配例题学习，也可以阅读[完整中文手册 PDF](../examples/tsqx_example.pdf)。

## 1. 第一张完整例子

下面 6 行同时用到了点、线段、圆和高线：

```text
# 三角形、外接圆和高线
~triangle A B C
O = circumcenter A B C
D 270 = foot A B C

A--B--C--cycle / 0.1 lightcyan / blue
circumcircle A B C / red
A--D / dashed gray
```

把上面内容保存为新建的 `demo_alt.tsqx`，编译它只需要两条命令：

```bash
tsqx -p demo_alt.tsqx > demo_alt.asy
asy -f pdf demo_alt.asy
```

打开生成的 `.asy`，你会看到 TSQX 把每条简短语句翻译成了标准的 Asymptote 代码，然后由 `asy` 算出精确坐标并输出矢量 PDF。
`#` 开头的是注释，不会被当成绘图指令。
你也可以直接拿仓库里的 [`demo.txt`](../examples/figures/demo.txt) 练手，`.txt` 和 `.tsqx` 后缀效果完全一样。

记住 TSQX 最核心的一条规则就够读懂大半代码：**空格用来分隔参数，连在一起写的内容结合更紧。** 例如 `foot A B C` 等价于 `foot(A, B, C)`，`midpoint B--C` 等价于 `midpoint(B--C)`。

## 2. 定义点、控制黑点与标签位置

### 2.1 点定义与黑点/标签开关

定义一个点的通用写法是：`点名 [方向] [开关]= 表达式`。开关决定是否画小黑点和字母标签：

| 写法 | 默认含义          | 加 `-b`（`--soft-label`）后 |
| ---- | ----------------- | --------------------------- |
| `=`  | 画黑点 + 贴标签   | 仅贴标签                    |
| `:=` | 都不画（隐藏点）  | 都不画                      |
| `.=` | 仅画黑点          | 仅画黑点                    |
| `;=` | 仅贴标签          | 画黑点 + 贴标签             |
| `d=` | 仅画黑点          | 仅画黑点                    |
| `l=` | 仅贴标签          | 仅贴标签                    |
| `dl=`| 画黑点 + 贴标签   | 画黑点 + 贴标签             |

计算辅助方向或中间结果时，常用 `:=` 把它藏起来，例如 [`reflection.tsqx`](../examples/figures/reflection.tsqx) 里的 `V := C - B`。

### 2.2 标签方向

不写方向时，TSQX 默认沿 `dir(点名)`（从原点指向该点的方向）往外放标签。要手动避开线段，可以在等号前加上方向：

| 写法类型   | 示例     | 翻译结果              | 常见用途                  |
| ---------- | -------- | --------------------- | ------------------------- |
| 角度       | `30`     | `dir(30)`             | 最精准，顺时针/逆时针微调 |
| 罗盘方位   | `NE`     | `plain.NE`            | 快速放在右上、左下等八方  |
| 加权罗盘   | `4E2N`   | `4*plain.E+2*plain.N` | 向特定方向拉得更远        |
| 极径 + 角度| `1.5R30` | `1.5*dir(30)`         | 沿 30° 方向按 1.5 倍偏移  |

罗盘方位由 `N`、`S`、`E`、`W` 组合而成（如 `NW`、`S`、`SE`）。

### 2.3 特殊点名

点名默认按 LaTeX 数学模式渲染：

- `A_1`、`M_a`、`I_A`：直接显示为下标 $A_1$、$M_a$、$I_A$。
- `F'`：显示为带撇号的 $F'$（底层变量名自动转义）。
- `F&`：显示为带星号的 $F^{\ast}$。

### 2.4 快捷宏：`~triangle` 与 `~regular`

写三角形或正多边形顶点时不用每次手敲角度：

- `~triangle A B C`：生成 `A = dir(110)`、`B = dir(210)`、`C = dir(330)`（`BC` 水平在下方，`AB < AC`）。
- `~regular A B C D E`：在单位圆上按逆时针生成正 $n$ 边形顶点，$P_k = \operatorname{dir}(90 + 360(k-1)/n)$。

宏生成的每个点默认都会画黑点并贴标签。

## 3. 画线、多边形、圆与样式

没有 `=`、不以 `~` 或 `!` 开头的行就是绘图行。斜杠 `/` 用来把路径和样式分开（**斜杠两侧必须有空格**）：

- **一个 `/`**（仅描边）：`路径 / 描边画笔` -> `draw(路径, 描边画笔);`
- **两个 `/`**（填充 + 描边）：`路径 / 填充画笔 / 描边画笔` -> `filldraw(路径, 填充画笔, 描边画笔);`
  - 填充区里直接写一个数字，表示透明度 `opacity(数字)`。
  - 留空填充区表示不填色；留空描边区表示用默认画笔。
  - 如果只想填色、完全不要边框，在描边区写 `nullpen`。

```text
A--B--C--cycle / 0.1 lightcyan / blue     # 10% 浅青色填充 + 蓝色边框
circumcircle A B C / red                  # 红色圆周，不填色
A--B--C--cycle / 0.15 lightgray / nullpen # 仅填淡灰，不描边
A--D / dashed gray linewidth(0.8)         # 多个画笔属性用空格隔开，自动用 + 连接
```

### 常用连接符、颜色与线型

- **路径连接符**：`--` 折线段、`..` 平滑曲线、`^^` 断开但合在同一路径、`cycle` 闭合回起点。
- **常见原生颜色**：`black`、`gray`、`gray(0.55)`、`red`、`blue`、`green`、`orange`、`brown`、`cyan`、`lightcyan`、`lightyellow`、`lightgray`、`paleblue`、`lightgreen`。
- **常见线型与笔宽**：`dashed`、`dotted`、`dashdotted`、`linewidth(1.2)`、`opacity(0.2)`。

> 绘图按书写顺序从下往上叠放：先写的填色会在底层，后写的线条压在最上面更清晰。多图层时，建议先把所有填色（`/ nullpen`）写在前面，再画圆周和线段。

## 4. 常用几何构造函数

下表汇总了 TSQX 内置与 Asymptote `geometry` 模块自带的常用函数：

### 4.1 返回点（`pair`）

| 写法                    | 含义                                                  |
| ----------------------- | ----------------------------------------------------- |
| `dir 110`               | 单位圆上从正东逆时针 110° 的点                        |
| `midpoint A--B`         | 路径（线段或圆弧）的中点                              |
| `foot P A B`            | 点 `P` 到直线 `AB` 的垂足                             |
| `extension A B C D`     | 直线 `AB` 与直线 `CD` 的交点                          |
| `IP p q`                | 路径 `p` 与 `q` 的第一个交点                          |
| `OP p q`                | 路径 `p` 与 `q` 的第二个交点                          |
| `circumcenter A B C`    | 外心                                                  |
| `orthocenter A B C`     | 垂心                                                  |
| `incenter A B C`        | 内心                                                  |
| `centroid A B C`        | 重心                                                  |
| `excenter A B C`        | 与边 `AB` 相切的旁心（即顶点 `C` 所对的旁心）         |
| `refl P A B`            | 点 `P` 关于直线 `AB` 的对称点                         |
| `reflpoint X M`         | 点 `X` 关于点 `M` 的中心对称点                        |
| `second O A P`          | 过 `A`、`P` 的直线与圆 `(O, OA)` 除 `A` 外的第二交点  |

**为什么推荐用 `second O A P` 而不是 `OP`？**

求直线和圆的“另一个交点”时，`IP`/`OP` 只是取 `plain.intersectionpoints(p, q)` 数组的第 `0` 或第 `1` 项，
顺序可能随参数化或线段长度改变而翻转，甚至因为线段不够长漏掉交点。
而 `second O A P` 展开为 `-A+2*(projection(A, P)*O)`，直接利用垂足对称精准求出第二个交点，既不会选错，也不会越界。

如果遇到更一般的情况（圆是现成 `path w`，直线由两点 `A`、`B` 确定），可以使用 `ldgeo.asy` 提供的 `otherPt w A B`（详见第 6 节）。

### 4.2 返回路径（`path`）

| 写法                  | 含义                                |
| --------------------- | ----------------------------------- |
| `circumcircle A B C`  | 三角形 `ABC` 的外接圆               |
| `incircle A B C`      | 三角形 `ABC` 的内切圆               |
| `CP O P`              | 以 `O` 为圆心、经过点 `P` 的圆      |
| `CR O r`              | 以 `O` 为圆心、半径为 `r` 的圆      |
| `unitcircle`          | 原点为圆心、半径为 `1` 的单位圆     |

### 4.3 多元算术简写

`plus`、`minus`、`mult`、`divide` 分别把多个参数拼成加、减、乘、除表达式（例如 `plus A B C` 展开为 `(A+B+C)`），
适合想少写括号的时候使用；日常直接写 `(A+B)/2` 或 `2*L - I` 通常更直观。

## 5. 坐标、算式与容易踩坑的细节

掌握下面 5 条细节，能避开 90% 的语法报错：

1. **坐标对必须加括号**：写成 `A = (1, 2)`，不要写成 `A = 1, 2`。
2. **常规四则运算可直接写**：`M = (A+B)/2`、`I_A = (2*L-I)`、`P = (A)+B` 都完全合法。但在复杂表达式里把函数调用和乘法混写时，请用括号或函数调用形式明确范围：
   - 错误：`-X+2*foot A B C`（解析器会拒绝）
   - 正确：`-X + 2*foot(A, B, C)` 或 `-X + 2*(foot A B C)`
3. **函数名和 `(` 之间不要有空格**：
   - `f(A, B)`（无空格）表示双参数函数调用。
   - `f (A, B)`（有空格）表示把二元组 `(A, B)` 当作**单个参数**传给 `f`（即 `f((A, B))`）。
4. **看清减号的空格**：负号前有空格、后无空格时，表示传入一个**新的负参数**；其他情况都是**减法**。
   - `f A -B` -> `f(A, -B)`（两个参数：`A` 和 `-B`）
   - `f A - B` -> `f(A-B)`（一个参数：差向量 `A-B`）
   - `rotate -30 E` -> `rotate(-30, E)`
5. **除法 `/` 不留空格，样式分隔 `/` 两侧留空格**：
   - `A--B/2 / red` 会画从 `A` 到 `B/2` 的红线。
   - `A--B /red`（只有一侧有空格）会直接报语法错误。
   - 另外，TSQX 表达式不支持 `^` 作为幂运算符；需要乘方时请改写为 `x*x` 或放进 `!` 原生行里。

## 6. `!` 原生 Asymptote、断言、`ldgeo.asy` 与命令行参数

### 6.1 `!` 插入原生 Asymptote 代码

以 `!` 开头的行会原样复制到生成的 `.asy` 文件中（包括该行里的 `#` 也不会被当成注释）。它常用于三件事：

- **画原生标记**（返回 `void`，只能放 `!` 行）：

  ```text
  !markrightangle(A, D, C);
  !markangle(B, A, C);
  ```

- **定义临时路径或写数值求解**：如 `!path w = circumcircle(A, B, C);`，然后就可以在 TSQX 行里直接引用 `w`。

- **写几何断言验算**：

  ```text
  !assert(abs(X-D) < 1e-7);
  ```

  如果条件不成立，编译时 `asy` 会立即报错中止，防止把画错的图当成成品交出去。

> 注意：TSQX 内置简写（如 `foot`、`CR`、`CP`、`IP`、`OP`、`second`、`refl`、`reflpoint`）只会在 TSQX 行里展开。
> 写进 `!` 原生行时，必须改用 Asymptote 原生写法（例如 `projection(A, B)*P`、`reflect(A, B)*P`、`circle(O, r)`）。

### 6.2 `ldgeo.asy` 常用辅助函数与断言

如果通过 [`book/scripts/tsqx_theme.py`](../scripts/tsqx_theme.py) 编译，会自动注入 [`book/templates/tsqx/ldgeo.asy`](../templates/tsqx/ldgeo.asy)，提供下面这些常用几何工具：

| 函数                                        | 说明                                                          |
| ------------------------------------------- | ------------------------------------------------------------- |
| `otherPt w A B`                             | 直线 `AB` 与圆/曲线 `w` 除 `A` 外的另一交点（自动延长射线）   |
| `other c l X`                               | 路径 `c` 与 `l` 交点中距已知点 `X` 最远的一个                 |
| `perpPt P A B` / `paraPt P A B`             | 过 `P` 且垂直 / 平行于 `AB` 的辅助点                          |
| `bisectorPt A B C` / `extBisectorPt A B C`  | `∠ABC` 内 / 外角平分线上的单位辅助点                          |
| `tangentPt P O A n` / `tangentPtR P O r n`  | 圆外点 `P` 向圆作切线的切点（`n=1` 逆时针，`n=2` 顺时针）     |
| `rightanglemark A B C [s]`                  | 在顶点 `B` 画直角记号（返回 `path`，可直接加 `/ mark` 绘制）  |
| `anglemark A B C [r]`                       | 在顶点 `B` 画不超过 180° 的角弧记号（返回 `path`）            |
| `pathtick A B [n]`                          | 在线段 `AB` 中点画 `n` 道等长刻度线                           |
| `radicalAxis O1 r1 O2 r2 [halfLen]`         | 两圆根轴线段路径                                              |
| `!check_perp(A, B, C, D, "msg")`            | 断言 `AB ⊥ CD`                                                |
| `!check_parallel(A, B, C, D, "msg")`        | 断言 `AB ∥ CD`                                                |
| `!check_collinear(A, B, C, "msg")`          | 断言 `A, B, C` 三点共线                                       |
| `!check_on_circle(P, O, A, "msg")`          | 断言 `P` 在以 `O` 为圆心过 `A` 的圆上                         |
| `!check_cyclic(A, B, C, D, "msg")`          | 断言 `A, B, C, D` 四点共圆                                    |
| `!check_equal_dist(A, B, C, D, "msg")`      | 断言 `AB = CD`                                                |

关于配色画笔与主题切换，见[主题与排版指南](theme-guide.md)。

### 6.3 常用命令行参数

上游 `tsqx` v2.0.0 支持以下参数：

| 参数                 | 作用                                                          |
| -------------------- | ------------------------------------------------------------- |
| `-p`, `--pre`        | 输出编译 PDF 所需的导言（`import geometry;`、`size(...)` 等） |
| `-s`, `--size 长度`  | 设置图像宽度（默认 `8cm`，如 `-s 7.5cm`、`--size 5.5cm`）     |
| `-b`, `--soft-label` | 默认只贴标签不画点（此时 `;=` 反过来表示画点并贴标签）        |
| `-t`, `--terse`      | 省略末尾附带的 TSQX 源码注释块                                |
| `-v`, `--version`    | 打印版本号（`2.0.0`）                                         |

需要更完整的形式语法定义，可查阅上游文档 [`docs/SPEC.md`](https://github.com/vEnhance/tsqx/blob/v2.0.0/docs/SPEC.md) 和 [`docs/FUNCTIONS.md`](https://github.com/vEnhance/tsqx/blob/v2.0.0/docs/FUNCTIONS.md)。遇到报错时请看[常见问题排查](troubleshooting.md)。
