# p50：可读题干与证明

## 题干

在复平面中取 $A$ 为原点、$B$ 在实轴上，$C$ 为一般位置的点。依次构造

$$D=2A-C,\qquad E=C+i(A-C),\qquad F=E+2(D-E),$$

$$\overrightarrow{FG}=-i\,\overrightarrow{FD},\qquad H=B+2(D-B).$$

求证：$CE\perp EG$。这里 $D$ 是 $C$ 关于 $A$ 的中心对称点；本证书不使用 $H$。

## 自动发现的辅助点

新增点 $I$ 不在原题点、题面或结论中，其构造为

$$I=A-2i(C-A).$$

即把 $\overrightarrow{AC}$ 顺时针旋转 $90^\circ$ 并伸长为原来的两倍。它对应锚点 $(A,C)$ 和参数 $(u,v)=(0,-2)$。

## 证明路径与局部支撑

记 $XY/UV$ 为有向角 $\arg((X-Y)/(U-V))$（模 $\pi$）。证书路径为

$$\frac{CE}{EG}\longrightarrow\frac{AI}{EG}
\longrightarrow\frac{CI}{DE}\longrightarrow90^\circ.$$

三步使用的局部支撑依次为 `EI`、`FGI`、`DEI`，即分别展开 $E,I$、$F,G,I$、$D,E,I$ 的定义。

## 可读代数证明

由 $A=0$ 可得

$$D=-C,\qquad E=(1-i)C,\qquad F=2D-E=(-3+i)C,$$

$$G=F-i(D-F)=(-4-i)C,\qquad I=-2iC.$$

因此

$$E-C=-iC,\qquad I-A=-2iC,$$

故 $CE\parallel AI$，对应路径第一步。又有

$$G-E=-4C,\qquad I-C=-(1+2i)C,\qquad E-D=(2-i)C,$$

所以

$$\frac{I-A}{G-E}=\frac{i}{2},\qquad
\frac{I-C}{E-D}=-i.$$

两个复数比都是纯虚数，表示同一个有向直角；这就是路径的第二、第三步。于是 $AI\perp EG$，结合 $CE\parallel AI$，得到 $CE\perp EG$。

## 独立核验与范围

- 本题运行 56 个有序锚点平面模板，14 个模板产生证明，共 40 份有理参数证书。
- 40 份证书全部独立重放成功，共检查 134 条证明边；上文展示其中最短的一份三边证书。
- 相对旧参考有 4 个构造未恢复，因此不能声称本题完全覆盖旧参考；其余额外构造只按实际证书计数。
- 结论只适用于当前单平面辅助点模板、全有序锚点和最多三个定义块的搜索范围，不是任意辅助点构造的全集结论。
