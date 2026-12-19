# Auxiliary Point Construction via Symbolic Computation

用精确符号计算研究平面几何辅助点构造：先在有向角证明图上传播参数条件，再从满足全部局部步骤的参数集合中抽取构造和证明路径。数值提议、随机参数采样和浮点零判定不作为接受或排除证书的依据。

## 能力边界

- 支持直线、旋转和平面参数模板，以及按顺序引用前面新点的多辅助点模板。
- 支持垂直、一般有向角相等和共圆目标；局部定义预算、非退化条件和证明路径都会写入结果。
- 固定模板实验只给定锚点和模板类型，不预先给定参数、局部支撑或证明路径。
- 锚点枚举实验只枚举模板锚点，不代表搜索了任意辅助点语法。
- 稀疏仿射实验可以不提供锚点、系数和证明路径，但当前结论仍受指定题目、构造空间和零维有理抽取范围限制。
- 未分解正维分支会保留为 `unresolved_branches`；零证明、超时和未运行是不同状态，不能相互替代。

本仓库不是任意平面几何命题的通用自动证明器。固定模板恢复不能称为从原题出发的盲解，所选题目的成功率也不能外推到任意题目。

## 环境与快速开始

需要 Python 3.9 以上。单点求解器只使用标准库；多变量求解和测试需要 SymPy，Singular 是可选的精确有理数后端。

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

数学原理的中文排版文档见 [《基于符号计算的几何辅助点构造：数学原理》PDF](docs/math_principle.pdf)。

三个统一 `multi` 求解器案例的题干、运行记录、可读证明和示意图见 [《统一 multi 求解器的三个辅助点构造案例》PDF](docs/examples.pdf)。

更多算法说明、实验定义、复现命令和限制见 [docs/experiments.md](docs/experiments.md)。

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

当前已落盘快照包括 `results/plane_batch_results/` 和 `results/angle_circle_plane_results/`；其他未纳入目录不计入本快照。仍在运行或已超时的任务不计入成功数；最终统计应以各目录最后的 `summary.json`、有效结果 JSON 和独立审计为准。空的进行中输出没有纳入本快照。

单点与旧双点求解器的回归：

```sh
cd symbolic
JOBS=3 sh reproduce.sh
```

该脚本不运行旧 `plane`、统一 `multi`、辅助点的一般参数化或证明渲染批次；这些实验的命令见 [docs/experiments.md](docs/experiments.md)。

## License

MIT，见 [LICENSE](LICENSE)。
