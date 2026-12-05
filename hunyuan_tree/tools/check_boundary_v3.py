#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
范畴边界检查器　题名-类型-v版本：check_boundary-v3.py
用法：python3 work/hunyuan/tools/check_boundary_v3.py
v3 变更（2026-12-05）：规则五A 账实三态分级——
  work/toolchain_dl/ 前缀缺失件 = rebuildable（下载件随沙箱回收，账记 md5 可重下，不判 warn）
  其余缺失件仍判 warn；v2 之登记集合对照、规则四 walk 子目录全保留
公约落地：
  一、范畴靠标签不靠目录名——同名不冲突，冲突看 manifest 的 category 与 polarity
  二、跨范畴只能呼叫——直接引用一律拦死；own/ 内部跨入口呼叫须在 manifest call 登记
  三、元输入法归工具型验证代码——meta_input 出现在 own/ 下即违规
另附：
  四、语言归属对账——tooling/<语言>/ 下源码后缀须与该语言匹配（映射表外语言跳过）
  五、manifest 对账——登记件不在盘 = warn；目录内未登记源码件 = warn
退出码：err>=1 非零；仅 warn 退出零。
"""
import os, re, sys, json

ROOT = "/home/z/my-project/work/hunyuan"
MANIFEST = os.path.join(ROOT, "manifest.yaml")

TOOLING = os.path.join(ROOT, "tooling")
OWN = os.path.join(ROOT, "own")

# 语言 -> 期望后缀（未列出的语言跳过归属检查）
LANG_EXT = {
    "rust": [".rs"], "nim": [".nim"], "zig": [".zig"], "go": [".go"],
    "python": [".py", ".lsh"], "javascript": [".js", ".mjs", ".cjs", ".ts", ".tsx"],
    "ruby": [".rb"], "kotlin": [".kt", ".kts", ".java", ".xml"], "shell": [".sh", ".bash"],
    "lua": [".lua"], "dart": [".dart"], "ocaml": [".ml", ".mli"],
    "haskell": [".hs", ".lhs"], "lisp": [".lisp", ".lsp", ".cl", ".scm"],
    "scala": [".scala"], "erlang": [".erl", ".hrl"], "prolog": [".pl", ".pro"],
    "elixir": [".ex", ".exs"], "clojure": [".clj", ".cljs", ".cljc"],
    "ada": [".adb", ".ads"], "haxe": [".hx"], "hare": [".ha"],
    "cangjie": [".cj"], "sql": [".sql"], "slang": [".slang"],
    "glslang": [".glsl", ".vert", ".frag", ".comp"],
}
SRC_EXTS = set()
for exts in LANG_EXT.values():
    SRC_EXTS.update(exts)
SRC_EXTS.update({".c", ".h", ".cpp", ".cc", ".hpp"})

# 直接引用语句模式（import/include 系）
IMPORT_RE = re.compile(
    r"^\s*(?:import\s+[\w\.\"'<>\/-]+|from\s+[\w\.\"'<>\/-]+\s+import|"
    r"#include\s+[<\"].+[>\"]|include\s+['\"].+['\"]|"
    r"use\s+[\w:]+|using\s+[\w\.]+|require\s+['\"].+['\"]|"
    r"@import\s+[\w\.]+|extern\s+crate\s+\w+)",
    re.M)

def is_src(path):
    return os.path.splitext(path)[1] in SRC_EXTS

def scan_imports(path):
    try:
        txt = open(path, encoding="utf-8", errors="replace").read()
    except OSError:
        return []
    return [l.strip() for l in IMPORT_RE.findall(txt)]

def main():
    errs, warns, rebuildable = [], [], []

    # ── 规则三：元输入法位址 ──
    if os.path.isdir(OWN):
        for dirpath, dirnames, _ in os.walk(OWN):
            for d in dirnames:
                if "meta_input" in d.lower():
                    errs.append("规则三违规：元输入法不得进 own/：%s" % os.path.join(dirpath, d))

    # ── 规则二：跨范畴直接引用拦截 ──
    for top, other_name in ((OWN, "tooling"), (TOOLING, "own")):
        if not os.path.isdir(top):
            continue
        for dirpath, _, files in os.walk(top):
            for f in files:
                p = os.path.join(dirpath, f)
                if not is_src(p):
                    continue
                for line in scan_imports(p):
                    if ("/%s/" % other_name) in line or re.search(r"(?:\.\./)*%s/" % other_name, line):
                        errs.append("规则二违规（跨范畴直接引用）：%s →「%s」；改走 manifest call 呼叫登记" % (p.replace(ROOT, "hunyuan"), line))
                        continue
                    if top == OWN:
                        m = re.search(r"(format|os|lang|compiler|digitallife)", line)
                        if m:
                            self_entry = os.path.relpath(dirpath, OWN).split(os.sep)[0]
                            if m.group(1) != self_entry:
                                errs.append("规则二违规（own内跨入口呼叫未登记）：%s →「%s」指向入口%s；先在 manifest call 登记" % (p.replace(ROOT, "hunyuan"), line, m.group(1)))

    # ── 规则四：语言归属对账 ──
    if os.path.isdir(TOOLING):
        for lang in sorted(os.listdir(TOOLING)):
            d = os.path.join(TOOLING, lang)
            if not os.path.isdir(d) or lang not in LANG_EXT:
                continue
            expect = set(LANG_EXT[lang])
            for dirpath, _, files in os.walk(d):
                for f in files:
                    if f in (".gitkeep",) or f.lower().startswith("readme"):
                        continue
                    ext = os.path.splitext(f)[1]
                    if ext and ext not in expect:
                        warns.append("规则四警示：语言归属存疑：%s 在 tooling/%s/ 但后缀%s 不在期望集%s" % (f, lang, ext or "(无)", sorted(expect)))

    # ── 规则五：manifest 对账 ──
    if os.path.exists(MANIFEST):
        cur = {}
        recs = []
        for line in open(MANIFEST, encoding="utf-8"):
            if re.match(r"\s*- unit:", line):
                if cur.get("real_path"):
                    recs.append(cur)
                cur = {}
            m = re.match(r"\s*(real_path):\s*(.+)", line)
            if m:
                cur[m.group(1)] = m.group(2).strip().strip('"')
        if cur.get("real_path"):
            recs.append(cur)
        for rec in recs:
            full = os.path.join("/home/z/my-project", rec["real_path"])
            if not os.path.exists(full):
                if rec["real_path"].startswith("work/toolchain_dl/"):
                    rebuildable.append(rec["real_path"])
                else:
                    warns.append("规则五警示：manifest 登记件不在盘：%s（aspect=未完式，待补缺）" % rec["real_path"])
        if rebuildable:
            print("REBUILDABLE（下载件随沙箱回收，账存 md5 可重下）×%d" % len(rebuildable))

    # 未登记源码件（登记real_path集合对照；构建产物.so/.so非源码豁免）
    registered_rel = set()
    for rec in recs:
        registered_rel.add(os.path.normpath(rec["real_path"].replace("\\", "/")))
    for dirpath, _, files in os.walk(ROOT):
        for f in files:
            p = os.path.join(dirpath, f)
            if f in (".gitkeep",) or not is_src(p) or f == "manifest.yaml":
                continue
            if f.lower().startswith("readme") or os.path.basename(dirpath) == "tools":
                continue
            rel = os.path.relpath(dirpath, ROOT)
            if rel.startswith("tooling") or rel.startswith("own"):
                pr = os.path.relpath(p, "/home/z/my-project")
                if os.path.normpath(pr) in registered_rel:
                    continue
                warns.append("规则五警示：目录内源码件未登记 manifest：%s" % p.replace(ROOT, "hunyuan"))

    print(json.dumps({"err": len(errs), "warn": len(warns), "rebuildable": len(rebuildable)}, ensure_ascii=False))
    for e in errs:
        print("ERR  " + e)
    for w in warns:
        print("WARN " + w)
    sys.exit(1 if errs else 0)

if __name__ == "__main__":
    main()
