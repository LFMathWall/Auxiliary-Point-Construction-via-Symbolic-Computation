# p51：可读题干与证明

## 题干

在复平面中取 $A$ 为原点、$B$ 在实轴上，$C$ 为一般位置的点。依次构造：

- $D$ 是 $C$ 关于直线 $AB$ 的对称点；
- $\overrightarrow{DE}$ 由 $\overrightarrow{DB}$ 逆时针旋转 $90^\circ$ 得到；
- $CDFB$ 是平行四边形，即 $F=D+B-C$；
- $G$ 是 $BD$ 的中点；
- $\overrightarrow{DH}$ 由 $\overrightarrow{DG}$ 顺时针旋转 $90^\circ$ 得到；
- $\overrightarrow{BI}$ 由 $\overrightarrow{BA}$ 顺时针旋转 $90^\circ$ 得到。

求证：$AI\perp EF$。本证书不使用 $G,H$。

## 自动发现的辅助点

新增点 $J$ 不在原题点、题面或结论中，其构造为

$$J=B-i(C-B),$$

即 $\overrightarrow{BJ}$ 由 $\overrightarrow{BC}$ 顺时针旋转 $90^\circ$ 得到。它对应平面模板

$$J=X_1+(u+vi)(X_2-X_1),\qquad (X_1,X_2)=(B,C),\qquad (u,v)=(0,-1).$$

## 证明路径

记 $XY/UV$ 为有向角 $\arg((X-Y)/(U-V))$（模 $\pi$）。搜索得到的证书为

$$\frac{AI}{EF}\longrightarrow\frac{DJ}{EF}\longrightarrow 90^\circ.$$

逐步含义与局部支撑如下：

1. 从 $AI/EF$ 到 $DJ/EF$：证明 $AI\parallel DJ$。局部支撑为 $D,I,J$ 的定义，即证书中的 `DIJ`。
2. 从 $DJ/EF$ 到常直角：证明 $DJ\perp EF$。局部支撑为 $E,F,J$ 的定义，即证书中的 `EFJ`。

## 可读代数证明

原题定义给出

$$D=\bar C,\qquad E=D+i(B-D),\qquad F=D+B-C,\qquad I=B+iB=(1+i)B.$$

由辅助点定义，

$$J-D=B-i(C-B)-D=(B-D)+i(B-C)=i(F-E).$$

所以 $DJ\perp EF$，这就是证明路径的第二步。

再写 $C=x+iy$。因为 $B$ 为实数且 $D=\bar C$，

$$J-D=(1+i)B-iC-\bar C=(1+i)(B+y-x).$$

另一方面 $I-A=(1+i)B$。两向量都是 $1+i$ 的实数倍，故 $AI\parallel DJ$。结合 $DJ\perp EF$，得到

$$AI\perp EF.$$

## 独立核验与范围

- 本题锚点枚举搜索实际运行 72 个有序锚点平面模板，8 个模板产生证明，共抽取 10 份有理参数证书。
- 10 份证书均已由独立重放器核验，共检查 26 条证明边；上文展示其中一份两步证书。
- 这 10 份有向程序组成 5 个锚点反转等价类；相对旧参考新增 3 个等价类，旧参考没有缺失。
- 结果只覆盖“一个辅助点、两个旧点作有序锚点、复系数 $u+vi$、最多展开三个点定义”的搜索范围；不能外推为任意辅助点构造的全集结论。
- 数值或已知经典证明未输入搜索；参数、路径和局部支撑均由符号求解产生，再独立重放。
