# Auxiliary Point Construction via Symbolic Computation

用精确符号计算研究平面几何辅助点构造：将辅助点参数化, 在有向角证明图上传播参数条件，再从满足全部局部步骤的参数集合中提取辅助点构造和证明路径。

## 能力边界

- 支持直线、旋转和平面参数模板，以及按顺序引用前面新点的多辅助点模板。
- 支持垂直、一般有向角相等和共圆目标；局部定义预算、非退化条件和证明路径都会写入结果。
- 固定模板实验只给定锚点和模板类型，不预先给定参数、局部支撑或证明路径。
- 锚点枚举实验只枚举模板锚点，不代表搜索了任意辅助点语法。
- 稀疏仿射实验可以不提供锚点、系数和证明路径，但当前结论仍受指定题目、构造空间和零维有理抽取范围限制。
- 未分解正维分支会保留为 `unresolved_branches`；零证明、超时和未运行是不同状态，不能相互替代。

本仓库不是任意平面几何命题的通用自动证明器。固定模板恢复不能称为从原题出发的盲解，所选题目的成功率也不能外推到任意题目。

## 当前使用的受限推理规则库 $R$

当前实现使用的是以**模 $\pi$ 的有向角等式**为核心的局部规则系统，更准确地记为 $R_k$，而不是完整的欧氏几何定理库。对非零方向 $X-Y$ 与 $U-V$，记 $\frac{XY}{UV}:=\arg\frac{X-Y}{U-V}\pmod{\pi}$. 这里的横杠表示有向角，不是长度之比。

$R_k$ 允许以下推理：

- **局部等角替换**：若两个有向角相等能够由至多 $k$ 个点的定义展开为多项式恒等式，就在证明图中加入一条边。平行线替换、共线方向替换和旋转 $90^\circ$ 等关系都通过这种代数判据使用，而不是作为任意全局展开的一步。
- **局部支撑限制**：证明图中的每一条边都有证书明确列出的点集 $S$，称为该步的**局部支撑**。核验这一步时，只把 $S$ 中各点的构造定义代入有向角等式，检查它是否成为多项式恒等式。要求 $|S|\leq k$。
- **有限证明链**：允许沿若干条局部等角边依次传递。证明图只包含由原有点和模板新点的连线所形成、并与目标形式角类相容的候选顶点；垂直目标另以直角常角作为终点。
- **目标转化**：一般有向角目标直接连接两个目标顶点；垂直目标连接到 $90^\circ$；共圆目标先转化为相应的有向角等式，并另外要求相关方向非零、目标四点中任意三点不恒共线。

该系统没有单独内置任意长度、面积、三角函数或圆幂推理，也不允许每一步任意调用全部点定义。辅助点模板扩大的是可命名的几何对象，并没有把 $R_k$ 扩成完备规则库。独立重放器逐边检查局部恒等式、支撑和定义预算，因此 $H\vdash_{R_k}G\quad\Longrightarrow\quad H\models G$, 但反向一般不成立：**零证明只表示在当前模板、候选角图和预算 $k$ 内没有找到证书，不表示命题为假，也不表示其他推理系统无法证明。**

## 环境与快速开始

需要 Python 3.9 以上。单点求解器只使用标准库；多变量求解和测试需要 SymPy，Singular 与 Maple 2025（`cmaple`）是可选的符号计算后端。

```sh
python3 -m pip install -r symbolic/requirements.txt
cd symbolic
python3 -m unittest -v
python3 run.py --id p4 --line 1 6 0
python3 multi.py --id p15 --point 0 1 line --point 3 5 rot
python3 multi.py --id a4 --point 0 1 rot
python3 multi.py --id c4 --point 1 3 rot
```

使用 Singular 的锚点枚举示例：

```sh
cd symbolic
SINGULAR=/path/to/Singular python3 plane.py --id p4 --engine singular --jobs 2 > ../results/plane_p4_all.json
python3 audit_plane.py ../results/plane_p4_all.json
```

使用 Maple 2025 后端（`cmaple` 不在 PATH 时用 `MAPLE` 指定可执行文件）：

```sh
cd symbolic
MAPLE=/path/to/cmaple python3 multi.py --id p15 --point 0 1 line --point 3 5 rot --engine maple
MAPLE=/path/to/cmaple python3 plane.py --id p4 --anchors 1 6 --engine maple
```

数学原理的中文排版文档见 [《基于符号计算的几何辅助点构造：数学原理》PDF](docs/math_principle.pdf)。

三个统一 `multi` 求解器案例的题干、运行记录、可读证明和示意图见 [《统一 multi 求解器的三个辅助点构造案例》PDF](docs/examples.pdf)。

更多算法说明、实验定义、复现命令和限制见 [docs/experiments.md](docs/experiments.md)。

180 道主合成题的基础批次、90 分钟延长预算检验、最终统计与结果边界见 [实验报告](docs/experiment_report.md)。

题目来源、旧实验参考数据的角色、合成题生成方法与 JSON 编码见 [data/README.md](data/README.md)。

## 独立核验与可读证明

```sh
cd symbolic
python3 audit.py
python3 audit_two.py
python3 audit_multi.py
python3 audit_affine.py ../results/affine_p4_singular.json
python3 render_batch_proof.py ../results/angle_circle_plane_results/a4.json
```

核验器使用 Python `assert`，不要用 `python -O` 运行。`symbolic/replay.py` 和 `symbolic/verify.py` 使用稀疏整数坐标多项式独立重放证书；求解后的差分只用于比较参考构造，不参与参数搜索。渲染器把已验证结果翻译成中文题干、构造和证明，统一写入 `readable_proofs/`，不替代独立重放或辅助点必要性审计。已有人工润色文档默认保留，只有显式使用 `--force` 才覆盖。

## 目录

```text
.
├── symbolic/          # 求解、符号传播、独立重放、审计、渲染与测试代码
├── data/              # 原题、外部回归输入和求解后差分参考表
├── results/           # JSON/JSONL 结果、日志、状态和机器审计
├── readable_proofs/   # 渲染及人工润色后的中文题干与证明
├── docs/              # 算法、实验说明和案例文章
└── LICENSE
```

当前快照包括 `results/plane_batch_results/`、`results/plane_extended_results/`、`results/angle_circle_plane_results/`、`results/angle_circle_extended_results/` 和 `results/perpendicular_multi_plane_results/`。最终统计以逐题有效结果 JSON、状态文件和独立审计重算为准；基础预算、延长预算和最终覆盖口径见 [实验报告](docs/experiment_report.md)。

单点与旧双点求解器的回归：

```sh
cd symbolic
JOBS=3 sh reproduce.sh
```

该脚本不运行旧 `plane`、统一 `multi`、辅助点的一般参数化或证明渲染批次；这些实验的命令见 [docs/experiments.md](docs/experiments.md)。

## License

MIT，见 [LICENSE](LICENSE)。
