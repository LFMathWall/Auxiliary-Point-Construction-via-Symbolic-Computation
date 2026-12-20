# c60：可读题干与证明

## 题干

在复平面中取 $A$ 为原点、$B$ 在实轴上。以下公式依次定义原题点：

- $D=\overline{C}$
- $E=B+i(C-B)$
- $F=B+i(E-B)$
- $G=\overline{E}$
- $H=D+2(F-D)$
- $I=E+i(D-E)$

求证有向角关系 $\dfrac{EF}{DE}=\dfrac{FG}{DG}$（模 $\pi$，对应题目的共圆结论）。

## 辅助点构造

下列点是求解器新增的构造点，不属于原题点：

- $J=E+(\frac{1}{2}-\frac{1}{2}i)(G-E)$

## 证明路径与局部支撑

记 $XY/UV=\arg((X-Y)/(U-V))$，所有角均按模 $\pi$ 理解。搜索得到的证明路径为：

$$\dfrac{EF}{DE}\longrightarrow\dfrac{BE}{AB}\longrightarrow\dfrac{CE}{EJ}\longrightarrow\dfrac{GJ}{DG}\longrightarrow\dfrac{FG}{DG}$$

逐步写出如下；括号内是该步实际展开的局部定义支撑：

1. $\dfrac{EF}{DE}=\dfrac{BE}{AB}$；局部支撑为 D、E、F（`DEF`）。
2. $\dfrac{BE}{AB}=\dfrac{CE}{EJ}$；局部支撑为 E、G、J（`EGJ`）。
3. $\dfrac{CE}{EJ}=\dfrac{GJ}{DG}$；局部支撑为 D、G、J（`DGJ`）。
4. $GJ\parallel FG$，即 $\dfrac{GJ}{DG}=\dfrac{FG}{DG}$；局部支撑为 F、G、J（`FGJ`）。

这些等式给出一条从原题目标到目标常角或目标有向角的完整证明链；每一步均已由独立多项式恒等式重放器检查。

## 独立核验与搜索范围

- 本结果共有 72 个模板，2 个模板产生证明，共 4 份证书。
- 独立重放成功 4 份证书，共检查 16 条证明边；本文展示其中最短的一份。
- 旧参考缺失 3 个构造，新增锚点反转等价类 2 个；缺失数不为零时不声称完全覆盖旧参考。
- 尚有 12 个未分解正维分支，不能排除其中隐藏其他孤立构造。
- 搜索使用统一 `multi` 求解器、1 个顺序构造点，模板为 plane，每步最多展开 3 个点定义；结果不外推为任意辅助点的全集结论。
- 参数、证明路径和局部支撑由纯符号搜索产生；已知构造只在求解后用于差分审计。
