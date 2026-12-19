# ba37：可读题干与证明

## 题干

在复平面中取 $A$ 为原点、$B$ 在实轴上。以下公式依次定义原题点：

- $D=A+2(C-A)$
- $E=\overline{D}$
- $F=A+D-E$
- $G=C-\frac{1}{2}i(E-C)$
- $H=C-i(F-C)$
- $I=F+\frac{1}{2}(G-F)$

求证有向角关系 $\dfrac{AF}{CH}=\dfrac{DE}{GH}$（模 $\pi$）。

## 辅助点构造

下列点是求解器新增的构造点，不属于原题点：

- $J=C+2i(H-C)$
- $K=F+\frac{1}{2}(J-F)$

## 证明路径与局部支撑

记 $XY/UV=\arg((X-Y)/(U-V))$，所有角均按模 $\pi$ 理解。搜索得到的证明路径为：

$$\dfrac{AF}{CH}\longrightarrow\dfrac{AB}{CF}\longrightarrow\dfrac{AB}{CK}\longrightarrow\dfrac{AB}{EJ}\longrightarrow\dfrac{DE}{GH}$$

逐步写出如下；括号内是该步实际展开的局部定义支撑：

1. $\dfrac{AF}{CH}=\dfrac{AB}{CF}$；局部支撑为 E、F、H（`EFH`）。
2. $CF\parallel CK$，即 $\dfrac{AB}{CF}=\dfrac{AB}{CK}$；局部支撑为 H、J、K（`HJK`）。
3. $CK\parallel EJ$，即 $\dfrac{AB}{CK}=\dfrac{AB}{EJ}$；局部支撑为 D、F、K（`DFK`）。
4. $\dfrac{AB}{EJ}=\dfrac{DE}{GH}$；局部支撑为 E、G、J（`EGJ`）。

这些等式给出一条从原题目标到目标常角或目标有向角的完整证明链；每一步均已由独立多项式恒等式重放器检查。

## 独立核验与搜索范围

- 本结果共有 1 个模板，1 个模板产生证明，共 1 份证书。
- 独立重放成功 1 份证书，共检查 4 条证明边；本文展示其中最短的一份。
- 本题没有可比的旧单点参考表，或使用了顺序多点模板；此处只报告独立重放，不虚构参考差分。
- 尚有 5 个未分解正维分支，不能排除其中隐藏其他孤立构造。
- 搜索使用统一 `multi` 求解器、2 个顺序构造点，模板为 rot、line，每步最多展开 3 个点定义；结果不外推为任意辅助点的全集结论。
- 参数、证明路径和局部支撑由纯符号搜索产生；已知构造只在求解后用于差分审计。
