#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
最小链全串运行器　题名-类型-v版本：run_link-v1.py
链路：.lsh 原语序列 → 转译器出C → gcc 双产物（可执行件＋.so共享库）→
      可执行件跑出数字 + ctypes 调 .so 五原语函数复跑校验。
用法：python3 run_link-v1.py
"""
import subprocess, sys, os, ctypes

ROOT = "/home/z/my-project/work/hunyuan"
TRANS = os.path.join(ROOT, "tooling/python/lingshu_transpiler-v1.py")
GEN_C = os.path.join(ROOT, "tooling/wasi/src")
BUILD = os.path.join(ROOT, "build")
os.makedirs(GEN_C, exist_ok=True)
os.makedirs(BUILD, exist_ok=True)

CASES = [
    ("demo_flip-v1.lsh", "flip"),
    ("demo_gain-v1.lsh", "gain"),
]

def sh(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print("FAIL:", " ".join(cmd))
        print(r.stderr)
        sys.exit(1)
    return r.stdout

def build_lib_variant(c_in, c_out):
    """EXE版C → LIB版C：去static、去main、加st_new/st_free导出"""
    txt = open(c_in, encoding="utf-8").read()
    txt = txt.replace("static void ", '__attribute__((visibility("default"))) void ')
    txt = txt.replace("static State *", '__attribute__((visibility("default"))) State *')
    i = txt.find("int main(void)")
    if i < 0:
        raise RuntimeError("未找到 main 块")
    txt = txt[:i] + r'''__attribute__((visibility("default"))) State* st_new(long long v) {
    State *s = (State*)malloc(sizeof(State));
    s->v = (int64_t)v; s->pol = 1; s->tau = 0; s->grad = 0; s->conj = 0; s->flag = 0;
    return s;
}

__attribute__((visibility("default"))) void st_free(State *s) { free(s); }
'''
    open(c_out, "w", encoding="utf-8").write(txt)

def main():
    results = {}
    for lsh, tag in CASES:
        c_exe = os.path.join(GEN_C, "lingshu_%s-v1.c" % tag)
        bin_path = os.path.join(BUILD, "lingshu_%s" % tag)
        # ① 转译
        sh(["python3", TRANS, os.path.join(ROOT, "tooling/python", lsh), c_exe, tag])
        # ② gcc 编可执行件
        sh(["gcc", "-O2", "-Wall", "-o", bin_path, c_exe])
        exe_out = sh([bin_path])
        print("== 可执行件 %s ==" % tag)
        print(exe_out.rstrip())
        # ③ LIB变体 + gcc 编 .so
        c_lib = os.path.join(GEN_C, "lingshu_%s_lib-v1.c" % tag)
        build_lib_variant(c_exe, c_lib)
        so_path = os.path.join(BUILD, "liblingshu_%s.so" % tag)
        sh(["gcc", "-O2", "-Wall", "-fPIC", "-shared", "-o", so_path, c_lib])
        # ④ ctypes 调 .so 复跑校验
        lib = ctypes.CDLL(so_path)
        lib.st_new.restype = ctypes.c_void_p
        lib.st_new.argtypes = [ctypes.c_longlong]
        class State(ctypes.Structure):
            _fields_ = [("v", ctypes.c_int64), ("pol", ctypes.c_int8),
                        ("tau", ctypes.c_int64), ("grad", ctypes.c_int64),
                        ("conj", ctypes.c_int8), ("flag", ctypes.c_int8)]
        lib.op_acc.argtypes = [ctypes.c_void_p, ctypes.c_longlong]
        lib.op_grad.argtypes = [ctypes.c_void_p, ctypes.c_longlong]
        lib.op_flip.argtypes = [ctypes.c_void_p]
        lib.op_conj.argtypes = [ctypes.c_void_p]
        lib.op_judge.argtypes = [ctypes.c_void_p, ctypes.c_longlong]
        lib.op_flip.restype = None
        lib.op_conj.restype = None
        s_ptr = lib.st_new(7)
        # 按用例序列复跑（与.lsh同步）
        if tag == "flip":
            lib.op_acc(s_ptr, 3); lib.op_flip(s_ptr); lib.op_acc(s_ptr, 3)
            lib.op_conj(s_ptr); lib.op_judge(s_ptr, 10)
        else:
            lib.op_acc(s_ptr, 3); lib.op_grad(s_ptr, 2); lib.op_acc(s_ptr, 3)
            lib.op_conj(s_ptr); lib.op_judge(s_ptr, 10)
        st = State.from_address(s_ptr)
        want = -1 if tag == "flip" else 1
        ok = (st.flag == want)
        results[tag] = {"exe": exe_out.splitlines()[-1] if exe_out else "",
                        "so_flag": st.flag, "expect": want, "match": ok}
        print("== .so ctypes复跑 %s == flag=%+d 期望=%+d %s" %
              (tag, st.flag, want, "一致" if ok else "不一致!!"))
        lib.st_free(s_ptr)
    print("== 链路判定 ==")
    print("原语序列→转译器→C→gcc→可执行件跑出数字: OK")
    print("原语序列→转译器→C→gcc→.so→ctypes复跑:", "OK" if all(r["match"] for r in results.values()) else "MISMATCH")

if __name__ == "__main__":
    main()
