# c72：可读题干与证明

## 题干

在复平面中取 $A$ 为原点、$B$ 在实轴上。以下公式依次定义原题点：

- $D=C-\frac{1}{2}i(B-C)$
- $E=D+2(C-D)$
- $F=E+i(D-E)$
- $G=B-(F-B)$
- $H=\overline{G}$

求证有向角关系 $\dfrac{DE}{EG}=\dfrac{DF}{FG}$（模 $\pi$，对应题目的共圆结论）。

## 辅助点构造

下列点是求解器新增的构造点，不属于原题点：

- $I=D+(1-\frac{1}{2}i)(E-D)$

## 证明路径与局部支撑

记 $XY/UV=\arg((X-Y)/(U-V))$，所有角均按模 $\pi$ 理解。搜索得到的证明路径为：

$$\dfrac{DE}{EG}\longrightarrow\dfrac{DE}{BI}\longrightarrow\dfrac{BC}{CI}\longrightarrow\dfrac{BC}{DF}\longrightarrow\dfrac{DF}{BF}\longrightarrow\dfrac{DF}{FG}$$

逐步写出如下；括号内是该步实际展开的局部定义支撑：

1. $EG\parallel BI$，即 $\dfrac{DE}{EG}=\dfrac{DE}{BI}$；局部支撑为 F、G、I（`FGI`）。
2. $\dfrac{DE}{BI}=\dfrac{BC}{CI}$；局部支撑为 D、E、I（`DEI`）。
3. $CI\parallel DF$，即 $\dfrac{BC}{CI}=\dfrac{BC}{DF}$；局部支撑为 E、F、I（`EFI`）。
4. $\dfrac{BC}{DF}=\dfrac{DF}{BF}$；局部支撑为 D、E、F（`DEF`）。
5. $BF\parallel FG$，即 $\dfrac{DF}{BF}=\dfrac{DF}{FG}$；局部支撑为 G（`G`）。

这些等式给出一条从原题目标到目标常角或目标有向角的完整证明链；每一步均已由独立多项式恒等式重放器检查。

## 独立核验与搜索范围

- 本结果共有 56 个模板，2 个模板产生证明，共 2 份证书。
- 独立重放成功 2 份证书，共检查 10 条证明边；本文展示其中最短的一份。
- 旧参考缺失 0 个构造，新增锚点反转等价类 1 个；缺失数不为零时不声称完全覆盖旧参考。
- 搜索使用统一 `multi` 求解器、1 个顺序构造点，模板为 plane，每步最多展开 3 个点定义；结果不外推为任意辅助点的全集结论。
- 参数、证明路径和局部支撑由纯符号搜索产生；已知构造只在求解后用于差分审计。
