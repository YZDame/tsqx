# TSQX 2.0.0 语法与几何函数

## 1. 表达式与求值

参照上游 [SPEC](https://github.com/vEnhance/tsqx/blob/v2.0.0/docs/SPEC.md) 和 [CHANGELOG](https://github.com/vEnhance/tsqx/blob/v2.0.0/docs/CHANGELOG.md)。按[安装说明](../README.md)选择入口。扩展 0.8.0 和上游默认 v2，Book CLI 须加 `--v2`。本地 Python 接口 `from tsqx import transpile` 后使用 `transpile(source, v2=True, preamble=True)`，省略 `v2=True` 使用 v1。主题由 CLI 处理。

- 坐标对写成 `(1, 2)`。`(A+B)/2` 是中点，`A - B` 是差向量。`f A -B` 传两个参数，`f A - B` 传一个差值。
- 中缀乘除优先于加减。路径可直接使用计算结果，`A--B/2` 的终点是 `B/2`。画笔分隔符两侧留空格。
- 交点数组从 0 编号。见[完整例题](../examples/figures/reflection.tsqx)中的 `intersectionpoints(B--C,A--P)[0]`。取值前确认交点存在。

```text
~triangle A B C
M = (A+B)/2
(foot A B C)--(foot B C A) / linewidth(2)
A--B/2 / dashed blue
```

---

## 2. 四类语句语法

### 2.1 点声明与修饰符

```text
点名 [标签方向] [点/标修饰]= 表达式
```

点修饰符对照（常规模式，未加 `-b`）：

| 写法         | 画圆点 | 画标签 | 常见用途                           |
| ------------ | :----: | :----: | ---------------------------------- |
| `=` 或 `dl=` |   是   |   是   | 默认顶点与主要交点                 |
| `:=`         |   否   |   否   | 仅参与计算的辅助点                 |
| `.=` 或 `d=` |   是   |   否   | 标记圆心、辅助点位而不贴字         |
| `;=` 或 `l=` |   否   |   是   | 仅贴字母、不压黑点（如垂足、中点） |

启用 `-b` 时，`=` 只贴字，`;=` 画点并贴字，`l=` 仍只贴字。标签方向可省略或指定：

| 写法                       | 生成的 Asymptote 方向 | 说明                                                              |
| -------------------------- | --------------------- | ----------------------------------------------------------------- |
| 省略                       | `dir(P)`              | 沿原点到 `P` 的射线外推；对单位圆上的点较准确，内部点建议显式指定 |
| 方位词：`N`、`NE`、`SW` 等 | `plain.NE`            | 8 方位简写，须匹配 `N?S?E?W?`                                     |
| 整数度数：`45`、`270`      | `dir(45)`             | 逆时针角度（度），最常用                                          |
| 线性偏移：`2S3E`、`1N2W`   | `2*plain.S+3*plain.E` | 远离密集线段                                                      |
| 极径偏移：`1.5R30`         | `1.5*dir(30)`         | 沿 `30°` 拉远 1.5 倍距离                                          |

特殊点名自动转义：

- 撇号：`P'` 转为变量 `P_prime`，标签渲染为 `$P'$`。
- 星号：`P&` 转为变量 `P_asterisk`，标签渲染为 `$P^{\ast}$`。
- 下标：`A_1`、`M_a` 保留原名，标签渲染为 `$A_1$`、`$M_a$`。

### 2.2 绘制语句

```text
几何路径或曲线 [/ 填充笔 / 描边笔]
几何路径或曲线 [/ 描边笔]
```

- **两个 `/`** 编译为 `filldraw(exp, fill, outline);`；第二个 `/` 后留空时 `outline` 自动取 `defaultpen`。
- **一个 `/`** 编译为 `draw(exp, outline);`。
- **省略 `/`** 编译为 `draw(exp);`，仅可绘制默认黑线，**不能直接跟颜色或线型**。
- 填充笔中的纯小数（如 `0.12`）自动翻译为 `opacity(0.12)`，相邻令牌以 `+` 连接。

### 2.3 快捷宏

| 宏                   | 展开结果                                    | 说明                               |
| -------------------- | ------------------------------------------- | ---------------------------------- |
| `~triangle A B C`    | `A = dir 110`、`B = dir 210`、`C = dir 330` | 仅定义三点，**不单独设置图幅尺寸** |
| `~regular A B C D E` | 从 `90°` 起按 `360°/n` 等分单位圆           | 任意正 `n` 边形                    |

### 2.4 注释与原生 Asymptote 逃生舱

普通行用 `#` 注释。`!` 行直接传给 Asymptote，用 `//` 注释。原生行不经过 TSQX 函数展开。

## 3. 原生几何与构造简写

| 类别   | 函数                                    | 说明                                                                    |
| ------ | --------------------------------------- | ----------------------------------------------------------------------- |
| 点构造 | `dir a`                                 | 单位圆上角度 `a`（度）的点                                              |
|        | `midpoint A--B`                         | 线段/路径中点                                                           |
|        | `foot P A B`                            | 点 `P` 到直线 `AB` 的垂足                                               |
|        | `extension A B C D`                     | 直线 `AB` 与直线 `CD` 的交点                                            |
|        | `circumcenter A B C`                    | 外心                                                                    |
|        | `orthocenter A B C`                     | 垂心                                                                    |
|        | `incenter A B C`                        | 内心                                                                    |
|        | `centroid A B C`                        | 重心                                                                    |
|        | `excenter A B C`                        | 旁心（`import geometry` 自带，Wiki 未列）                               |
|        | `IP p q` / `OP p q`                     | 两路径的第 0 / 第 1 个交点（**顺序不保证对应“另一交点”**）              |
| 路径   | `circumcircle A B C` / `incircle A B C` | 外接圆 / 内切圆                                                         |
|        | `CP O A` / `CR O r` / `unitcircle`      | 过 `A` 的圆 / 半径 `r` 的圆 / 单位圆                                    |
| 变换   | `refl P A B`                            | 轴对称，生成 `reflect(A,B)*P`                                           |
|        | `reflpoint P M`                         | 中心对称，生成 `-P+2*M`                                                 |
| 交点   | `second O A P`                          | 圆心 O，已知圆上点 A，直线 AP 与圆的另一交点。P 与 A 不同，相切时返回 A |

`second` 将 A 关于圆心到直线 AP 的垂足对称。用它替换旧版负点加两倍垂足的特殊简写。`IP` 和 `OP` 仅按下标取值，无法按几何身份排除已知点。

## 4. 迁移原生代码与扩展库

v2 导言不再定义旧辅助函数。TSQX 里的 `foot P A B`、`CP O A`、`CR O r` 仍可用。原生行分别写 `projection(A,B)*P`、`circle(O,abs(A-O))`、`circle(O,r)`。旧 `Line A B` 若需两端各延长六成，用 `(A-0.6*(B-A))--(B+0.6*(B-A))`。幂与复合路径可放到原生行中定义。

[ldgeo](../templates/tsqx/ldgeo.asy) 提供直角标 `rightanglemark`、角弧 `anglemark`、刻度 `pathtick`、角平分线辅助点 `bisectorPt`、切点 `tangentPtR`、根轴 `radicalAxis` 和几何断言。加载方法见[主题指南](theme-guide.md)。
