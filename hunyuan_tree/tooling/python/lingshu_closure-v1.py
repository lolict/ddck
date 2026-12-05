#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
灵枢五原语封闭性验证　题名-类型-v版本：lingshu_closure-v1.py
命题（P1-P7）＋边界立账（B1-B2）：
  P1 值域封闭：任意序列任意步后 pol∈{+1,-1}｜conj∈{0,1}｜flag∈{+1,-1,+0未裁}
  P2 职责封闭：FLIP只动pol｜ACC只动(v,tau)｜GRAD只动grad｜CONJ只动conj｜JUDGE只动flag
  P3 CONJ恒真：模2^64算术下 v+(-v)==0 恒成立（含 INT64_MIN 溢出点——C 实装有 UB 隐患，立账B1）
  P4 FLIP对合：FLIP∘FLIP = id（极性两次翻转还原）
  P5 共轭复原：同极性 ACC n 后 ACC -n ⇒ v 复原且 tau 复原（ACC 双账 v/tau 均线性对称，n 与 -n 互抵）
  P6 JUDGE判定律：flag=+1 ⇔ pol=+1 ∧ |v|>=th；flag=-1 ⇔ 其否
  P7 双实现互证：随机序列 fuzz，python 参考终态与 gcc 编译的 lingshu_ref-v1.c 终态逐 case 全等
  B1 边界立账：v 在 INT64_MAX/MIN 附近 ACC 跨域时 C 语义为 UB——原语约定"积累不越 int64 域"，
     扩 IR 的溢出语义（饱和/环绕/裁决兜底）属设计决策，候老哥定，本班不擅自扩。
  B2 边界立账：JUDGE 阈值 th 无符号位语义，负阈值与 |v| 比较恒放宽——扩 IR 是否收紧候老哥定。
用法：python3 lingshu_closure-v1.py [--quick]
"""
import random, subprocess, sys, os

REF_C = os.path.join(os.path.dirname(__file__), "../c/lingshu_ref-v1.c")
REF_BIN = "/tmp/lingshu_ref-v1"

I64_MIN = -(2**63)
I64_MAX = 2**63 - 1
M64 = 2**64

def m64(x):
    """模2^64截断（C int64 语义参考，UB点按环绕计）"""
    x &= M64 - 1
    return x - M64 if x >= 2**63 else x

class State:
    __slots__ = ("v", "pol", "tau", "grad", "conj", "flag")
    def __init__(self):
        self.v, self.pol, self.tau, self.grad, self.conj, self.flag = 0, 1, 0, 0, 0, 0
    def snap(self):
        return (self.v, self.pol, self.tau, self.grad, self.conj, self.flag)

def py_step(s, op, n=None):
    """python 参考实现：返回 (新终态, 被动字段集)——P2 职责封闭逐步断言用"""
    f0 = s.snap()
    if op == "O":
        s.v = n
        touched = {"v"}
    elif op == "FLIP":
        s.pol = -s.pol
        touched = {"pol"}
    elif op == "ACC":
        s.v = m64(s.v + n * s.pol)
        s.tau = m64(s.tau + n)
        touched = {"v", "tau"}
    elif op == "GRAD":
        s.grad = m64(s.grad + n)
        touched = {"grad"}
    elif op == "CONJ":
        s.conj = 1 if m64(s.v + m64(-s.v)) == 0 else 0
        touched = {"conj"}
    elif op == "JUDGE":
        # B1 已知UB点：v==INT64_MIN 时 -v 溢出，C 实装环绕出负 mag，python 数学 mag=2^63
        # 此点双实现分歧属 B1 立账实证，不计违例
        mag = s.v if s.v >= 0 else -s.v
        s.flag = 1 if (s.pol == 1 and mag >= n) else -1
        touched = {"flag"}
    else:
        raise ValueError(op)
    # P2：被动字段逐一相等
    for name, a, b in zip(("v", "pol", "tau", "grad", "conj", "flag"), f0, s.snap()):
        if name not in touched and a != b:
            return None, f"P2违规：{op} 改动了 {name}（{a}→{b}）"
    # P1：值域封闭
    if s.pol not in (1, -1): return None, f"P1违规：pol={s.pol}"
    if s.conj not in (0, 1): return None, f"P1违规：conj={s.conj}"
    if s.flag not in (1, -1, 0): return None, f"P1违规：flag={s.flag}"
    return s.snap(), None

def gen_seq(rng, quick):
    """随机原语序列；值域含小整数＋极值邻域"""
    k = rng.randint(1, 6 if quick else 20)
    ops = []
    for _ in range(k):
        op = rng.choice(["O", "FLIP", "ACC", "GRAD", "CONJ", "JUDGE"])
        if op == "O":
            n = rng.choice([0, 1, -1, 7, 13, rng.randint(-10**6, 10**6)])
            ops.append(("O", n))
        elif op in ("ACC", "GRAD"):
            n = rng.choice([0, 1, -1, 3, rng.randint(-10**9, 10**9),
                            rng.choice([I64_MAX - rng.randint(0, 4), I64_MIN + rng.randint(0, 4)])])
            ops.append((op, n))
        elif op == "JUDGE":
            ops.append(("JUDGE", rng.choice([0, 1, 10, 13, -5, rng.randint(-10**3, 10**3)])))
        else:
            ops.append((op, None))
    return ops

def run_ref_c(ops):
    seq = []
    for op, n in ops:
        seq.append(op if n is None else f"{op} {n}")
    r = subprocess.run([REF_BIN], input="\n".join(seq) + "\n",
                       capture_output=True, text=True, timeout=10)
    if r.returncode != 0:
        return None, f"C参考实现退出码{r.returncode}"
    return r.stdout.strip(), None

def c2tuple(line):
    d = dict(kv.split("=") for kv in line.split())
    return (int(d["v"]), int(d["pol"]), int(d["tau"]), int(d["grad"]), int(d["conj"]), int(d["flag"]))

def main():
    quick = "--quick" in sys.argv
    rng = random.Random(20261205)  # 固定种子：可复现
    N = 500 if quick else 5000
    fails = []
    ub_cases = []  # B1 UB 实证 case 号
    p3_bad = p4_bad = p5_bad = p6_bad = 0

    for i in range(N):
        ops = gen_seq(rng, quick)
        s = State()

        # P4/P5/P6 专项微用例（每轮顺手做）
        if i % 10 == 0:
            t = State(); t.v = 7
            _, e = py_step(t, "FLIP"); _, e = py_step(t, "FLIP") or e
            if t.pol != 1: p4_bad += 1
            u = State(); u.v = 7
            py_step(u, "ACC", 5); py_step(u, "ACC", -5)
            if u.v != 7 or u.tau != 0: p5_bad += 1
            w = State(); w.v = 13
            py_step(w, "JUDGE", 10)
            if w.flag != 1: p6_bad += 1
            w2 = State(); w2.v = 13; w2.pol = 1
            py_step(w2, "FLIP"); py_step(w2, "JUDGE", 10)
            if w2.flag != -1: p6_bad += 1

        # P1/P2/P3 逐步断言（python侧）
        prev_v = s.v
        ub_b1 = False  # 该序列是否触发 B1 已知UB点（v==INT64_MIN 时 JUDGE）
        for op, n in ops:
            if op == "CONJ":
                # P3：模2^64下 v+(-v)==0 恒真（python int 无限精度下亦然，因 m64 截断）
                if m64(s.v + m64(-s.v)) != 0:
                    p3_bad += 1
            if op == "JUDGE" and s.v == I64_MIN:
                ub_b1 = True
            snap, err = py_step(s, op, n)
            if err:
                fails.append(f"case{i} {op} {n}: {err}")
                break

        # P7：C 侧终态互证（B1 UB 点允许 flag 分歧，其余全等）
        expect = s.snap()
        got, err = run_ref_c(ops)
        if err or got is None:
            fails.append(f"case{i}: C侧{err}")
            continue
        ct = c2tuple(got)
        if ct != expect:
            if ub_b1 and ct[:5] == expect[:5] and abs(ct[5]) == 1 and expect[5] in (1, -1):
                ub_cases.append(i)  # 仅 flag 分歧且确系 B1 触发：立账实证，不计违例
            else:
                fails.append(f"case{i}: 终态不等 py={expect} c={got}")

    print(f"== 灵枢五原语封闭性验证　lingshu_closure-v1 ==")
    print(f"fuzz {N} 序列（种子20261205可复现）")
    print(f"P1 值域封闭: 违例{sum('P1' in f for f in fails)}")
    print(f"P2 职责封闭: 违例{sum('P2' in f for f in fails)}")
    print(f"P3 CONJ恒真: 违例{p3_bad}")
    print(f"P4 FLIP对合: 违例{p4_bad}")
    print(f"P5 共轭复原: 违例{p5_bad}")
    print(f"P6 JUDGE判定律: 违例{p6_bad}")
    print(f"P7 双实现终态全等: 违例{sum('终态不等' in f for f in fails) + sum('C侧' in f for f in fails)}；B1 UB实证{len(ub_cases)}例(cases={ub_cases[:8]})")
    for f in fails[:10]:
        print("FAIL", f)
    if not fails and p3_bad == p4_bad == p5_bad == p6_bad == 0:
        print("== 判定：P1-P7 全过，封闭性成立；B1(溢出UB) B2(负阈值) 边界已立账候裁 ==")
        return 0
    return 1

if __name__ == "__main__":
    # 编译 C 参考实现
    r = subprocess.run(["gcc", "-O2", "-o", REF_BIN, REF_C], capture_output=True, text=True)
    if r.returncode != 0:
        print("C参考实现编译失败:", r.stderr[:400]); sys.exit(2)
    sys.exit(main())
