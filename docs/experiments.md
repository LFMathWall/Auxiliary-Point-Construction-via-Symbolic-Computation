# 用符号传播反求几何辅助点

目标是计算满足受限推理规则的辅助点参数集。

## 最小示例

以下示例从仓库根目录开始，先进入 `symbolic/`。Python 3.9 以上，单点版只用标准库。双点版和多元测试另需 SymPy，可在自己的虚拟环境中运行 `python3 -m pip install -r requirements.txt`。辅助点的一般参数化原生后端另需 Singular，并用 `SINGULAR` 环境变量指定可执行文件；同一接口也提供 Maple 2025 后端（`maple_backend.py`），使用 `--engine maple` 调用 `cmaple`，可执行文件不在 PATH 时用 `MAPLE` 环境变量指定。核验器使用 assert，请勿用 Python 的优化模式运行。

~~~sh
cd symbolic
python3 run.py --id p4 --line 1 6 0
python3 run.py --id a10 --line 0 7 1
~~~

## 更多求解器示例

以下命令均在 `symbolic/` 目录中运行。

### 旧双点与共享约束

~~~sh
python3 two.py --id p15 --first 0 1 0 --second 3 5 1
python3 coupled.py --id p15 --first 0 1 0 --second 3 5 1
~~~

### 旧 plane 平面模板

~~~sh
SINGULAR=/path/to/Singular python3 plane.py --id p4 --engine singular --jobs 2 > ../results/plane_p4_all.json
~~~

### 统一 multi 多点与多目标

~~~sh
python3 multi.py --id p15 --point 0 1 line --point 3 5 rot
python3 multi.py --id a4 --point 0 1 rot
python3 multi.py --id c4 --point 1 3 rot
python3 multi.py --id p15 --point 0 1 plane --point 3 5 plane
python3 multi.py --id a4 --point 0 1 plane
python3 multi.py --id c4 --point 1 3 plane
python3 multi.py --id a4 --point auto auto plane --jobs 4
~~~

### 外部任务示例

~~~sh
python3 multi.py --tasks ../data/external/blind/fresh.json --id ba37 --point 2 7 rot --point 5 9 line > ../results/multi_ba37.json
python3 multi.py --tasks ../data/external/fresh.json --id hc19 --point 1 7 rot --point 3 9 line > ../results/multi_hc19.json
~~~

### Maple 后端

~~~sh
MAPLE=/path/to/cmaple python3 multi.py --id p15 --point 0 1 line --point 3 5 rot --engine maple
MAPLE=/path/to/cmaple python3 plane.py --id p4 --anchors 1 6 --engine maple
~~~

Maple 后端通过 `cmaple -q` 持久进程在 QQ 上计算字典序 Gröbner 基、理想交、消元、Hilbert 维数与正规形，接口与 Singular 后端一致，同样可用于 `multi.py`、`plane.py`、`affine.py` 及其批次脚本的 `--engine maple`。注意 `HilbertDimension` 必须显式传入变量序，否则会忽略未出现在生成元中的参数。

点从 A=0、B=1、C=2 依次编号。三元组 $(i,j,r)$ 表示沿直线或旋转后的直线作点 $T=X_i+t\,\mathrm i^r(X_j-X_i)$，其中 $r=0,1$，$\mathrm i$ 是虚数单位。单点版不指定 `--line` 时遍历所有 $i<j$ 和两种方向，终端只展示有解模板。指定 `--output 文件名` 保存所有模板的 JSONL。`run.py` 和 `two.py` 均支持用 `--tasks 文件名` 指定和 [原题](../data/tasks.json) 同格式的数据。

[旧平面模板](../symbolic/plane.py) 使用 $P=X_i+(u+v\mathrm i)(X_j-X_i)$，不指定 `--anchors i j` 时自动遍历全部有序锚点对，`--jobs` 控制并行数。

[统一多点版](../symbolic/multi.py) 的每个 `--point i j kind` 依次添加一点，`kind` 为 `line`、`rot` 或 `plane`，后续点可引用前面的辅助点。把 `i` 或 `j` 写成 `auto` 可枚举该位置的全部合法锚点，多个点取模板笛卡尔积，`--jobs` 控制并行数；搜索结果的 `templates` 是实际求解的模板数，`records` 保留每个模板的完整符号结果。`--through-new` 只要求所抽取证明路径的某个顶点引用新构造点，不证明该点不可或缺，也不构成辅助点必要性审计。

- p4 的结果为 $t=-2$，得到 $I=B-2(G-B)$。证明从 $DF/EG$ 到 $DF/DI$ 再到直角，依次使用 DEI、FGI 的定义。这里斜杠表示有向角模 $\pi$。
- a10 返回 `all`，排除 $t=0$。这个模板给出一整族可行构造。
- p15 的输入是 $I=A+u(B-A)$、$J=D+v\mathrm i(F-D)$。算法在允许的中间角内自行建立图，计算出 $\langle u-1/2,v+1\rangle$。得到 $I=(A+B)/2$、$J=D-\mathrm i(F-D)$，路径 $EG/FG\to DI/FG\to AJ/FG\to90^\circ$，局部支撑为 EGI、FIJ、DGJ。
- [耦合模板族](../symbolic/coupled.py) 在同一 p15 双点模板外枚举 $v=cu$，$c\in\{-3,-2,-1,0,1,2,3\}$，不把关系留到求解后筛选，而是把它加入传播中的每个顶点与边标签。只有 $c=-2$ 命中，自动恢复同一参数、路径和局部支撑。这是固定锚点下“跨模板共享约束”的正例，不是新题盲解或模板族覆盖率的统计。

路径中的 null 表示目标的常角。单点结果 `collisions` 是与旧点恒等重合的排除值，`proofs` 为空表示在这个模板内无解。参数 `t` 以有理数字符串、`all` 或不可约实二次因子 [a,b,c] 表示，后一种对应 $at^2+bt+c$ 的两个实根。若题目原先已可证，`already` 为真。题目约定以一般位置的自由点作恒等推理，实际使用还要保证线段非零及共圆非共线等条件。输入应为目标本来就成立的顺序构造题。

双点结果以 `solution` 为准，各分支取并，每个分支要求全部 `zero` 为零且 `nonzero` 非零。`proofs` 只提取零维分支中求得的有理点。非空符号分支一般还需判定是否存在实点或有理点。

## 传播原理

[通用传播器](../symbolic/propagate.py) 仅要求标签支持交和并。对无向图令 $X_{ij}$ 为能连接两个顶点的参数集合，初始化为直接边条件，对角为全集。每轮允许一个新中间点 $k$。

$$X_{ij}\gets X_{ij}\cup(X_{ik}\cap X_{kj}).$$

沿路径取交强迫每一步使用同一组辅助点。对任意固定参数做成员测试，递推恰好退化为普通布尔可达性，因此算法精确。实现只更新无向邻居对，不能直接用于有向图。有向多前提规则可用同文件的 `horn(facts, rules, empty)`，规则三元组是前提列表、结论和适用集合。同步更新最多走命题数轮，正环不能无中生有。

### 一个参数

[几何编译器](../symbolic/geometry.py) 以 $A=0, B=b, C=x+\mathrm i y$ 建立带独立残差的线性形式。每个已命名角首先必须与目标在全部定义下同类。两个固定整数代入只作必要条件过滤，通过后提取自由坐标的所有系数，利用次数至多二在 $0,1,-1$ 上精确插值。这三个数是恢复多项式的节点，无须是合法辅助点。

对同类角使用有向角相等条件导出的 10 种共轭匹配，常角使用 2 种。用自由列与其他列的二阶子式检验比例，检查所有自由列以免某一列在特殊参数上消失。每个残差块对应一条点定义。匹配内各因子的同一块要同时成立，若该块失败，引用对应定义即可消去这一块。用 [动态规划](../symbolic/labels.py) 直接计算允许最多 $k$ 块失败的参数集合，合并不同匹配。点重合统一从参数域排除。

一元等式的实零点集合由有理一次因子和具有两个实根的不可约二次因子表示。交、并对应公共因子与全部因子，等价于平方自由生成元的最大公因式和最小公倍式。传播期间不会逐个参数运行推理器。

### 多个参数

[多元后端](../symbolic/ideals.py) 使用有理多项式环。闭集取交时将生成元合并求 Gröbner 基，取并时对 $zI+(1-z)J$ 消去 $z$ 计算理想交。带非零条件的集合表示为有限个 $V(I)\cap D(h)$ 的并。用 $1-zh$ 饱和后仍保留 $h\ne0$，避免把边界重新加进来。各个开集可以不同。这个表示处理等式与非零条件，没有实现一般实量词消去或次序不等式。

[双点几何编译器](../symbolic/two.py) 限定目标垂直，考察每个命名线段 $s$ 与目标第二条线 $d$ 构成的角 $s/d$ 以及直角。于是两角相等可用分子的行列式验证，直角用点积验证。对每个二次型提取自由坐标及残差单项式的系数，逐一计算允许的局部支撑并取并。预算恰好为 $k$ 的支撑涵盖更小的支撑，因为多调用定义保留恒等式。最后排除任何两个点恒等重合的参数。两种传播方法互相核对，再用独立稀疏整数展开器重放有理构造。

共享约束作为理想 $R=\langle r_1,\ldots,r_m\rangle$ 同时作用于所有模板。实现把 $V(R)$ 与每个初始顶点标签相交，再沿图传播，因此每条边和每条组合路径都保留同一组耦合关系。由于集合交对并和路径交分配，这与最后联立具有相同解集；差别是分支可以在传播期间提前化简。当前原型只演示线性关系 $v-cu$，尚未实现任意模板语法、交点构造或三个以上辅助点。

平面模板把同一个辅助点的两个实自由度写成复系数 $u+v\mathrm i$，而不是建立两个辅助点。求解器只接收锚点对，角度图、直接边和证明路径仍由符号传播生成；单源可达性与 Horn 闭包互相核对。零维有理解 $(u,v)$ 用共同分母编码为 replay 指令 $[i,j,U,V,D]$，再逐条独立重放。它包含原直线与旋转直线模板作为 $v=0$ 或 $u=0$ 的特例，但零维有理解抽取不等于求出模板内的全部实点。

### 有序多点与共圆、等角目标

[统一求解器](../symbolic/multi.py) 为第 $r$ 个辅助点分配独立实参数，所有点共享一个参数环和同一组标签。直线、旋转、平面模板分别使用 $t$、$t\mathrm i$、$u+v\mathrm i$ 作为复系数；锚点必须早于当前点，因此形成有序构造链。求解时联合传播全部参数，而不是逐点独立求解后拼接。重放时把前 $m-1$ 个程序依次加入旧定义，再由原核验器检查最后一个程序和整条路径。

垂直题以常直角顶点 `None` 为终点；等角与共圆题以原目标的第二个有向角为终点，同时允许 `None` 作为中间命题。等角与共圆的候选角满足 $\operatorname{Im}(\ell_a\bar\ell_b\bar\ell_s\ell_t)=0$ 的全定义自由坐标恒等式；共圆还逐点检查目标四点中任意三点不恒共线。直接边仍复用共轭匹配和局部残差预算，证明路径不作为输入。

当闭分支同时含正维解族与孤立点时，仅检查整个理想是否零维会漏掉孤立点。多点版对基中有理多项式做精确因式分裂，再求解所得零维子理想，并检查原分支的非零条件。无法继续分裂的正维分支记入 `unresolved_branches`；这些分支仍可能隐藏其他孤立点，因此当前抽取不是混合维理想的完整准素分解。

## 验证与实验范围

~~~sh
cd symbolic
python3 -m unittest -v
python3 audit.py
python3 audit_two.py
python3 coupled.py
python3 audit_plane.py ../results/plane_p4_all.json
python3 audit_multi.py
# 等角、共圆题的单平面点锚点枚举批次与求解后差分
python3 plane_batch.py --solver multi --modes angle circle --jobs 4 --anchor-jobs 1 --output ../results/angle_circle_plane_results
python3 audit_plane_batch.py ../results/angle_circle_plane_results
# 从原题重新生成单点结果并运行全部核验
JOBS=3 sh reproduce.sh
# 可选：使用 Singular 原生精确 QQ 后端重跑辅助点的一般参数化实验
SINGULAR=/path/to/Singular python3 affine.py --id p4 --engine singular --verbose > ../results/affine_p4_singular.json
python3 audit_affine.py ../results/affine_p4_singular.json
# 重放正结果并把中文证明写入 ../readable_proofs/
python3 render_batch_proof.py ../results/angle_circle_plane_results/a4.json
~~~

上述批次命令同时覆盖等角和共圆题。当前提交中的 `plane_batch_results` 快照包含 66 条垂直题记录；`angle_circle_plane_results` 快照包含 14 道等角题，其中 a6 已完成并恢复 4 份证书，共圆结果尚未纳入。零证明、超时和仍在运行的任务是不同状态；提交后的后续运行不会自动回写该提交，统计以本快照的 `summary.json`、有效结果 JSON 和独立审计为准。

### 实验快照总览

| 实验 | 求解器与后端 | 搜索方式 | 规模 | 恢复结果 | 重放与边界 |
|---|---|---|---|---|---|
| 单点 | 旧 `run.py`；标准库 | 单点直线、旋转模板族 | 180 题；11,680 个模板 | 33 题有解；76 个孤立参数；4 个整族 | 80 份证书；243 条边 |
| 旧双点 | 旧 `two.py`；SymPy | 已知固定双点模板 | 23 个程序；20 个去重模板 | 14 个模板有解；14 个参考恢复 | 固定模板恢复，不是盲解率 |
| 共享约束 | `coupled.py`；SymPy | 固定锚点、跨模板共享约束 | 7 个 $v=cu$ 子族 | 仅 $c=-2$ 命中 | 3 条边；固定模板正例 |
| 统一多点回归 | `multi.py`；Singular、SymPy | 已知固定多点模板 | 9 个案例 | 8 个整份证书精确匹配 | 29 条边；hc20 超时另记 |
| a4 锚点枚举 | `multi.py`；Singular | 单平面点锚点枚举 | 72 个有序锚点模板 | 6 份构造；恢复全部 3 个旧反转等价类 | 18 条边；仅限该模板族 |
| p4 锚点枚举 | 旧 `plane.py`；Singular、SymPy | 单平面点锚点枚举 | 56 个有序锚点模板 | 4 份构造；组成 2 个反转等价类 | 8 条边；仅限该模板族 |
| p4 稀疏仿射 | `affine.py`；Singular 精确 QQ 后端 | 不预给锚点的一般参数化 | 8 个仿射系数；517 个可行顶点 | 2 个构造；与 2 份单点直线参考相等 | 4 条边；仅限指定构造语言 |

### 详细结果与边界

- [单点原始输出](../results/results.jsonl) 来自 180 道合成题的 11,680 个模板，在生成时只读取原题。当前快照日志末行记录处理完 180 题时累计用时 104.49 秒，详见 [日志](../results/run.log)。运行时间随机器和并发环境变化。
- [单点核验](../symbolic/audit.py) 在求解后才载入旧表。所有模板的有理解、整族标记和排除值均相同。旧离散网格中 61,800 个合法构造逐题核对，89 个命中全部一致。连续参数求解得到 33 道可解题、76 个孤立有理参数和 4 个整族。[80 份证明](../results/certificates.json) 共重放 243 条边，整族用同一支撑在五个不同合法参数处检查次数至多四的恒等式。该批没有不可约二次根，若遇到，当前核验器会显式报错，尚未实现二次域的独立重放。无解项仅与旧表对照。
- [双点核验](../symbolic/audit_two.py) 从旧的两批成功程序取出垂直题的锚点与旋转类型，隐藏参数和路径。23 个程序去重后有 20 个模板组合，其中 14 个有解。原有 14 个固定参考线的程序均恢复并重放，另 9 个程序的原路径切换了参考线，当前子图未恢复。详见 [逐例结果](../results/two_results.json)。这是已知模板下的恢复实验，不能当成盲解成功率。
- [耦合族结果](../results/coupled_results.json) 来自七个 $v=cu$ 子族。唯一命中为 $c=-2$，得到 $u=1/2,v=-1$，三条边全部独立重放。脚本在全部子族求解后才读取双点参考结果，并对命中比例与参数做差分断言。
- [多点与多目标核验](../results/multi_audit.json) 先覆盖三个固定模板回归：等角题 a4 用 $J=A-\mathrm i(B-A)$，7.231 秒；共圆题 c4 用 $J=B-\mathrm i(D-B)$，17.403 秒；垂直题 p15 联合恢复 $I=(A+B)/2$、$J=D-\mathrm i(F-D)$，Singular 用时 21.247 秒。三题的参数、程序、路径和局部支撑均与旧证书完全一致，9 条边再次独立重放。p15 的全角图有 535 个顶点、77,331 条直接边，SymPy 重跑得到完全相同的证明，用时 33.834 秒；两种后端均剩 4 个未分解正维分支，所以这是已知模板正例恢复，不是该题全部有理解的完备枚举。
- 同一核验再把这三题提升为平面模板。a4 的单平面点图有 436 个顶点、20,495 条边，11.333 秒恢复 $(u,v)=(0,-1)$；c4 有 469 个顶点、21,567 条边，27.404 秒恢复 $(0,-1)$；p15 的两个平面点共有四个实参数，图有 727 个顶点、100,805 条边，226.908 秒恢复 $(u_0,v_0,u_1,v_1)=(1/2,0,0,-1)$。三份程序、路径和支撑仍与旧证书相同，平面变体又独立重放 9 条边，因此六个回归合计 18 条边。当前抽取没有得到额外构造；p15 平面变体仍剩 14 个未分解正维分支，不能据此完备排除其他孤立点或解族。
- 另有两道来自外部数据集的顺序双点回归。等角题 ba37 使用 `rot` 后接引用第一个新点的 `line`，图有 815 个顶点、118,666 条边，169.337 秒恢复 $(2,1/2)$，剩余 5 个未分解正维分支。共圆题 hc19 同样让第二点引用第一点，图有 994 个顶点、159,450 条边，562.945 秒恢复 $(1,2)$，剩余 4 个未分解正维分支。两题的参数、程序、路径和支撑均与 PathGP 旧证书完全一致，各重放 4 条边。这里的“PathGP 旧证书”是项目早期 PathGP 实验保存在 `data/external/**/new_examples.json` 和 `rebound.json` 中的回归参考，只在求解后用于比较构造、路径和支撑，不参与当前 `multi` 求解器的参数搜索，也不是本轮 `multi` 运行的输出。这些仍是已知固定模板的恢复，不是相应数据集的盲解率。
- 共圆题 c15 用固定旋转模板恢复 $t=1/2$，16.545 秒，无未分解分支。它找到的三边路径及支撑与旧证书不同，但构造程序相同且新路径已独立重放，所以审计将其列为额外恢复而非精确路径匹配。目前九个案例有八个整份证书精确匹配，总计重放 29 条边。hc20 的顺序双直线模板在 1,800 秒后台时限处停止，JSON 输出为空，[状态记录](../results/multi_hc20.status.json) 将 `proofs` 留为 null；它没有进入上述成功案例或重放统计。
- [a4 单平面点锚点枚举结果](../results/multi_a4_all.json) 来自当前角图上的 72 个有序锚点模板，两进程墙钟时间 733.242 秒，各模板求解时间合计 1,451.098 秒。6 个模板各恢复一份构造，共 6 份有向程序、18 条独立重放边；[求解后差分](../results/multi_a4_all_audit.json) 恢复了全部 3 个旧反转等价类，`missing=[]`、`new_classes=[]`。这里证明的是 a4 在该单平面模板族内的恢复，不是其他题型或任意辅助点的全集结论。
- [平面模板锚点枚举结果](../results/plane_p4_all.json) 来自 p4 的 56 个有序锚点对，两进程墙钟时间 192.292 秒，各模板求解时间合计 378.040 秒。4 个有解模板各恢复一个有理构造，共 4 份程序、8 条独立重放边；交换锚点只改变参数化，所以它们组成 2 个锚点反转等价类，即 $I=B-2(G-B)$ 与 $I=(D+2G)/3$。[求解后差分](../results/plane_p4_all_audit.json) 没有缺失旧参考，也没有新的反转等价类或 $u,v$ 均非零的构造。固定 $(B,G)$ 模板另用 SymPy 重跑，所得参数、路径和支撑与 Singular 完全一致，耗时分别为 9.167 和 8.285 秒。这里证明的是该模板族内的恢复与核验，不是全集求解或新构造发现。
- [辅助点的一般参数化：稀疏仿射结果](../results/affine_p4_singular.json) 已于 2026-12-19 用 Singular 4.4.1 的有理数精确后端完成。求解器没有输入锚点、系数或证明路径，把八变量构造理想 $C=\langle\sum_i\lambda_i-1,\lambda_i\lambda_j\lambda_k\rangle$ 前移到所有标签和传播步骤，并保留两种有向角方向，因为局部残差预算对方向敏感。单源可达性与 Horn 闭包得到相同结果。p4 有 517 个可行顶点、23,955 条直接边；总耗时 1,019.25 秒，其中 Singular 调用 787.51 秒，详见 [日志](../results/affine_singular.log)。最终抽取 2 个构造，[差分核验](../symbolic/audit_affine.py) 与单点直线模板的两份有向有理参考构造集合相等，4 条证明边全部独立重放。范围仍只是一个辅助点、至多两个旧点的实仿射组合、垂直结论和零维有理解抽取；这不能外推为其他题或任意辅助点构造的全集结论。
- Maple 2025.2 后端（`maple_backend.py`）已于 2026-12-19 在本机验证：`python3 -m unittest -v` 新增 14 项继承自多元测试的 Maple 测试（与 SymPy 在差分网格上逐点对照，并检查含未出现变量时的维数），全部通过。端到端复跑 a4、c4、p15（固定模板）与平面 p4 锚点 (1,6)，所得参数、程序、路径、局部支撑与 SymPy/Singular 参考一致；a4、c4 无未分解分支，p15 同样剩 4 个，p4 锚点得到 $(-2,0)$。`affine.py --engine maple` 未在此重跑大规模实验。
- 通用运算避免枚举证明路径，仍有模板和局部规则实例化的成本。多元 Gröbner 基与不同开集分支可能迅速膨胀。没有宣称多项式时间或已解决任意辅助点数的综合问题。
