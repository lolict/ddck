#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
灵枢转译器　题名-类型-v版本：lingshu_transpiler-v1.py
功能：读 .lsh（灵枢脚本·置换原语序列）→ 产出 C 源码。
五置换原语（作用于状态 S，贴老哥词汇 σk 极性 / ∇fk 梯度 / τk 时间 / 共轭 / 裁决）：
  O = n        元存在赋值：S.v = n（乘除不越范畴的初始元）
  FLIP  t      极性翻转：σk = -σk（布尔翻转 +1↔-1）
  ACC   t n    积累：S.v += n*σk；τk += n（积累带极性：相利为正，相害为负）
  GRAD  t n    梯度步进：∇fk += n（梯度计步）
  CONJ  t      共轭校验：S.v + (-S.v) == 0 ⇒ conj=1（共轭不变性）
  JUDGE t 阈值  裁决：σk==+1 且 |v|>=阈值 ⇒ flag=+1 成立；否则 flag=-1
用法：python3 lingshu_transpiler-v1.py <in.lsh> <out.c> <main_label>
"""
import sys, re

C_TEMPLATE = r"""/* 灵枢转译器产出　源: %(src_name)s　main_label: %(label)s
 * 五原语置换：FLIP/ACC/GRAD/CONJ/JUDGE
 * 状态字段：v 值 | pol 极性σk(+1/-1) | tau 时间τk | grad 梯度∇fk | conj 共轭位 | flag 裁决位
 */
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>

typedef struct {
    int64_t v;
    int8_t  pol;
    int64_t tau;
    int64_t grad;
    int8_t  conj;
    int8_t  flag;
} State;

static void st_show(const State *s, const char *tag) {
    printf("%%s: v=%%lld pol=%%+d tau=%%lld grad=%%lld conj=%%d flag=%%+d\n",
           tag, (long long)s->v, (int)s->pol, (long long)s->tau,
           (long long)s->grad, (int)s->conj, (int)s->flag);
}

static void op_flip(State *s) { s->pol = (int8_t)(-s->pol); }

static void op_acc(State *s, int64_t n) {
    s->v += n * (int64_t)s->pol;
    s->tau += n;
}

static void op_grad(State *s, int64_t n) { s->grad += n; }

static void op_conj(State *s) {
    /* 共轭不变性：v 与镜像 -v 之和恒为零 */
    s->conj = (int8_t)((s->v + (-s->v)) == 0 ? 1 : 0);
}

static void op_judge(State *s, int64_t th) {
    int64_t mag = s->v >= 0 ? s->v : -s->v;
    s->flag = (int8_t)((s->pol == 1 && mag >= th) ? 1 : -1);
}

int main(void) {
%(main_body)s
    return 0;
}
"""

ASSIGN_RE = re.compile(r"^(\w+)\s*=\s*(-?\d+)\s*$")
OP_RE = re.compile(r"^(FLIP|ACC|GRAD|CONJ|JUDGE)\s+(\w+)(?:\s+(-?\d+))?\s*$")

def parse(lines):
    init_v = None
    ops = []
    for ln, raw in enumerate(lines, 1):
        s = raw.split("#")[0].strip()
        if not s:
            continue
        m = ASSIGN_RE.match(s)
        if m:
            if m.group(1) != "O":
                raise ValueError("行%d：赋值目标只认元存在 O（范畴隔离）" % ln)
            init_v = int(m.group(2))
            continue
        m = OP_RE.match(s)
        if m:
            op, tgt, arg = m.group(1), m.group(2), m.group(3)
            if tgt != "O":
                raise ValueError("行%d：原语目标只认元存在 O（范畴隔离）" % ln)
            if op in ("ACC", "GRAD", "JUDGE") and arg is None:
                raise ValueError("行%d：%s 需要数量/阈值参数" % (ln, op))
            ops.append((op, arg))
            continue
        raise ValueError("行%d：不认识「%s」" % (ln, s))
    if init_v is None:
        raise ValueError("缺元存在赋值 O = n")
    return init_v, ops

def gen_main_body(ops):
    out = ["    State s = { .v = %(init_v)d, .pol = 1, .tau = 0, .grad = 0, .conj = 0, .flag = 0 };"]
    out.append('    st_show(&s, "init");')
    for i, (op, arg) in enumerate(ops, 1):
        if op == "FLIP":
            out.append("    op_flip(&s);")
        elif op == "ACC":
            out.append("    op_acc(&s, %sLL);" % arg)
        elif op == "GRAD":
            out.append("    op_grad(&s, %sLL);" % arg)
        elif op == "CONJ":
            out.append("    op_conj(&s);")
        elif op == "JUDGE":
            out.append("    op_judge(&s, %sLL);" % arg)
        out.append('    st_show(&s, "step-%d-%s");' % (i, op.lower()))
    return "\n".join(out)

def main():
    if len(sys.argv) < 3:
        print("用法: lingshu_transpiler-v1.py <in.lsh> <out.c> [main_label]", file=sys.stderr)
        sys.exit(2)
    inp, outp = sys.argv[1], sys.argv[2]
    label = sys.argv[3] if len(sys.argv) > 3 else "lingshu"
    init_v, ops = parse(open(inp, encoding="utf-8").read().splitlines())
    body = gen_main_body(ops).replace("%(init_v)d", str(init_v))
    c = C_TEMPLATE % {"src_name": inp.rsplit("/", 1)[-1], "label": label,
                      "main_body": body}
    open(outp, "w", encoding="utf-8").write(c)
    print("转译完成: %s → %s（原语%d步, 元存在v=%d）" % (inp, outp, len(ops), init_v))

if __name__ == "__main__":
    main()
