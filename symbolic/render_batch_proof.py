import argparse
from fractions import Fraction
import json
from pathlib import Path

from affine import ROOT
from audit_plane import audit


def point_name(index):
    return chr(ord('A') + index) if index < 26 else f'X{index}'


def rational(value, denominator=1):
    value = Fraction(value, denominator)
    if value == 1:
        return ''
    if value == -1:
        return '-'
    if value.denominator == 1:
        return str(value.numerator)
    sign = '-' if value.numerator < 0 else ''
    return f'{sign}\\frac{{{abs(value.numerator)}}}{{{value.denominator}}}'


def coefficient(u, v, denominator=1):
    real = rational(u, denominator)
    imaginary = rational(v, denominator)
    if not v:
        return real or '1'
    if not u:
        return f'{imaginary}i'
    sign = '+' if v > 0 else '-'
    real_part = '-1' if real == '-' else real or '1'
    return f'({real_part}{sign}{rational(abs(v), denominator)}i)'


def affine_text(index, i, j, c):
    operation = '-' if c.startswith('-') else '+'
    if operation == '-':
        c = c[1:]
    return (f'${point_name(index)}={point_name(i)}{operation}{c}'
            f'({point_name(j)}-{point_name(i)})$')


def definition_text(index, instruction):
    i, j, a, b = instruction
    name = point_name(index)
    if j == -1:
        return f'${name}=\\overline{{{point_name(i)}}}$'
    if j == -2:
        return f'${name}={point_name(i)}+{point_name(a)}-{point_name(b)}$'
    return affine_text(index, i, j, coefficient(a, b, 2))


def construction_text(index, program):
    i, j, u, v, denominator = program
    return affine_text(index, i, j, coefficient(u, v, denominator))


def line_text(line):
    return ''.join(point_name(index) for index in line)


def angle_text(angle):
    if angle is None:
        return '90^\\circ'
    return f'\\dfrac{{{line_text(angle[0])}}}{{{line_text(angle[1])}}}'


def goal_text(row):
    source, target = row['goal']
    if row['mode'] == 'perp':
        return f'求证：${line_text(source[0])}\\perp {line_text(source[1])}$。'
    relation = f'${angle_text(source)}={angle_text(target)}$'
    if row['mode'] == 'circle':
        return f'求证有向角关系 {relation}（模 $\\pi$，对应题目的共圆结论）。'
    return f'求证有向角关系 {relation}（模 $\\pi$）。'


def step_text(mode, source, target):
    if mode == 'perp' and target is None:
        return f'${line_text(source[0])}\\perp {line_text(source[1])}$'
    if source is not None and target is not None:
        if source[1] == target[1]:
            return (f'${line_text(source[0])}\\parallel {line_text(target[0])}$，'
                    f'即 ${angle_text(source)}={angle_text(target)}$')
        if source[0] == target[0]:
            return (f'${line_text(source[1])}\\parallel {line_text(target[1])}$，'
                    f'即 ${angle_text(source)}={angle_text(target)}$')
    return f'${angle_text(source)}={angle_text(target)}$'


def candidates(result):
    for record in result['records']:
        for proof in record['proofs']:
            programs = ([proof['d']] if result['kind'] == 'plane'
                        else proof['programs'])
            yield record, proof, programs


def normalize_result(result):
    if isinstance(result.get('proofs'), list):
        return dict(result, records=[result], proofs=len(result['proofs']))
    return result


def replay_report(result, row, reference):
    if result['kind'] == 'plane' or (
            result['kind'] == 'multi' and reference is not None and
            all(len(record['templates']) == 1 for record in result['records'])):
        report = audit(result, row, reference)
        report['reference_checked'] = True
        return report
    from multi import replay_programs
    verified = 0
    replayed_edges = 0
    for record in result['records']:
        for proof in record['proofs']:
            assert replay_programs(row, proof['programs'], proof['path'], row['k']) == proof['defs']
            verified += 1
            replayed_edges += len(proof['defs'])
    return dict(verified_proofs=verified, replayed_edges=replayed_edges,
                reference_checked=False)


def render(result, row, report):
    record, proof, programs = min(
        candidates(result),
        key=lambda item: (len(item[1]['path']), len(item[1]['defs']), item[2]))
    old_count = 3 + len(row['ds'])
    lines = [f'# {result["id"]}：可读题干与证明', '', '## 题干', '']
    statement = row.get('statement_zh') or row.get('statement')
    if statement:
        lines += [statement, '']
    lines += ['在复平面中取 $A$ 为原点、$B$ 在实轴上。以下公式依次定义原题点：', '']
    lines += [f'- {definition_text(3 + offset, instruction)}'
              for offset, instruction in enumerate(row['ds'])]
    construction_note = ('下列点是求解器新增的构造点，不属于原题点：'
                         if not row.get('statement') else
                         '下列是求解器采用的构造。若该点已在题面或结论中给出，'
                         '则只是给定点的恢复，不计为盲寻新增辅助点：')
    lines += ['', goal_text(row), '', '## 辅助点构造', '', construction_note, '']
    lines += [f'- {construction_text(old_count + offset, program)}'
              for offset, program in enumerate(programs)]
    lines += ['', '## 证明路径与局部支撑', '',
              '记 $XY/UV=\\arg((X-Y)/(U-V))$，所有角均按模 $\\pi$ 理解。'
              '搜索得到的证明路径为：', '']
    lines.append('$$' + '\\longrightarrow'.join(angle_text(angle)
                                                 for angle in proof['path']) + '$$')
    lines += ['', '逐步写出如下；括号内是该步实际展开的局部定义支撑：', '']
    for step, (source, target, support) in enumerate(zip(
            proof['path'], proof['path'][1:], proof['defs']), 1):
        points = '、'.join(support)
        lines.append(f'{step}. {step_text(row["mode"], source, target)}；'
                     f'局部支撑为 {points}（`{support}`）。')
    lines += ['', '这些等式给出一条从原题目标到目标常角或目标有向角的完整证明链；'
              '每一步均已由独立多项式恒等式重放器检查。', '',
              '## 独立核验与搜索范围', '']
    if result['kind'] == 'complex_affine':
        lines.append(f'- 本结果包含 {len(result["records"])} 次复仿射参数化求解，'
                     f'共 {result["proofs"]} 份证书。')
    else:
        lines.append(f'- 本结果共有 {len(result["records"])} 个模板，'
                     f'{sum(bool(item["proofs"]) for item in result["records"])} 个模板产生证明，'
                     f'共 {result["proofs"]} 份证书。')
    lines.append(f'- 独立重放成功 {report["verified_proofs"]} 份证书，'
                 f'共检查 {report["replayed_edges"]} 条证明边；本文展示其中最短的一份。')
    if report['reference_checked']:
        lines.append(f'- 旧参考缺失 {len(report["missing"])} 个构造，'
                     f'新增锚点反转等价类 {len(report["new_classes"])} 个；'
                     '缺失数不为零时不声称完全覆盖旧参考。')
    elif result['kind'] == 'complex_affine':
        lines.append('- 本结果只报告独立重放，不把固定模板参考表当作未知支撑搜索的完备对照。')
    else:
        lines.append('- 本题没有可比的旧单点参考表，或使用了顺序多点模板；'
                     '此处只报告独立重放，不虚构参考差分。')
    if row.get('proof_note_zh'):
        lines.append(f'- {row["proof_note_zh"]}')
    unresolved = sum(item.get('unresolved_branches', 0) for item in result['records'])
    if unresolved:
        lines.append(f'- 尚有 {unresolved} 个未分解正维分支，不能排除其中隐藏其他孤立构造。')
    if result['kind'] == 'complex_affine':
        support = record.get('construction_support')
        scope = ('固定两点支撑 ' + ''.join(point_name(index) for index in support)
                 if support is not None else '未知两点支撑、复仿射系数')
        lines.append(f'- 搜索使用平面一般复数参数化，{scope}，一个辅助点，'
                     f'每步最多展开 {row["k"]} 个点定义；只抽取零维有理解，'
                     '结果不外推为任意辅助点的全集结论。')
    else:
        solver = '旧 `plane` 求解器' if result['kind'] == 'plane' else '统一 `multi` 求解器'
        kinds = ('plane' if result['kind'] == 'plane' else
                 '、'.join(template[2] for template in record['templates']))
        lines.append(f'- 搜索使用{solver}、{len(programs)} 个顺序构造点，模板为 {kinds}，'
                     f'每步最多展开 {row["k"]} 个点定义；结果不外推为任意辅助点的全集结论。')
    lines.append('- 参数、证明路径和局部支撑由纯符号搜索产生；'
                 + ('固定支撑回归的已知解不参与未知支撑批量搜索。'
                    if result['kind'] == 'complex_affine'
                    else '已知构造只在求解后用于差分审计。'))
    lines.append('')
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('results', nargs='+', type=Path)
    parser.add_argument('--force', action='store_true')
    args = parser.parse_args()
    row_files = [ROOT / 'data/tasks.json',
                 ROOT / 'data/external/blind/fresh.json',
                 ROOT / 'data/external/fresh.json']
    rows = [row for path in row_files if path.exists()
            for row in json.loads(path.read_text())]
    references = {json.loads(line)['id']: json.loads(line) for line in
                  (ROOT / 'results/results.jsonl').read_text().splitlines()}
    for path in args.results:
        path = path.resolve()
        result = normalize_result(json.loads(path.read_text()))
        if not result.get('proofs'):
            continue
        try:
            relative = path.relative_to(ROOT / 'results')
        except ValueError:
            relative = Path(path.name)
        output = (ROOT / 'readable_proofs' / relative.parent /
                  f'{path.stem}_proof.md')
        output.parent.mkdir(parents=True, exist_ok=True)
        if output.exists() and not args.force:
            print(f'kept {output}')
            continue
        row = next(row for row in rows if row['id'] == result['id'])
        report = replay_report(result, row, references.get(result['id']))
        audit_path = path.with_name(f'{path.stem}_audit.json')
        audit_path.write_text(json.dumps(report, indent=1) + '\n')
        output.write_text(render(result, row, report))
        print(f'wrote {output}')


if __name__ == '__main__':
    main()
