# a4：可读题干与证明

## 题干

在复平面中取 $A$ 为原点、$B$ 在实轴上。以下公式依次定义原题点：

- $D=A-\frac{1}{2}i(B-A)$
- $E=A+i(B-A)$
- $F=B+\frac{1}{2}(D-B)$
- $G=E+2(C-E)$
- $H=D-\frac{1}{2}i(C-D)$
- $I=A+\frac{1}{2}(G-A)$

求证有向角关系 $\dfrac{AC}{BF}=\dfrac{DI}{BD}$（模 $\pi$）。

## 辅助点构造

下列点是求解器新增的构造点，不属于原题点：

- $J=A-i(B-A)$

## 证明路径与局部支撑

记 $XY/UV=\arg((X-Y)/(U-V))$，所有角均按模 $\pi$ 理解。搜索得到的证明路径为：

$$\dfrac{AC}{BF}\longrightarrow\dfrac{AC}{BD}\longrightarrow\dfrac{GJ}{BD}\longrightarrow\dfrac{DI}{BD}$$

逐步写出如下；括号内是该步实际展开的局部定义支撑：

1. $BF\parallel BD$，即 $\dfrac{AC}{BF}=\dfrac{AC}{BD}$；局部支撑为 F（`F`）。
2. $AC\parallel GJ$，即 $\dfrac{AC}{BD}=\dfrac{GJ}{BD}$；局部支撑为 E、G、J（`EGJ`）。
3. $GJ\parallel DI$，即 $\dfrac{GJ}{BD}=\dfrac{DI}{BD}$；局部支撑为 D、I、J（`DIJ`）。

这些等式给出一条从原题目标到目标常角或目标有向角的完整证明链；每一步均已由独立多项式恒等式重放器检查。

## 独立核验与搜索范围

- 本结果共有 72 个模板，6 个模板产生证明，共 6 份证书。
- 独立重放成功 6 份证书，共检查 18 条证明边；本文展示其中最短的一份。
- 旧参考缺失 0 个构造，新增锚点反转等价类 0 个；缺失数不为零时不声称完全覆盖旧参考。
- 搜索使用统一 `multi` 求解器、1 个顺序构造点，模板为 plane，每步最多展开 3 个点定义；结果不外推为任意辅助点的全集结论。
- 参数、证明路径和局部支撑由纯符号搜索产生；已知构造只在求解后用于差分审计。
