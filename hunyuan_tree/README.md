# 灵枢·范畴树　题名-类型-v版本：hunyuan-v1.2

顶层只做范式入口，两个顶层，不复杂。

## v1.2班实况（2026-12-05）

- 最小链APK v1.2出炉：.so入位 lib/arm64-v8a/（v1.1误塞 jniLibs/ 装载必败，已修正），NDK r28b交叉编译，JNI导出 nativeLink，gcc冒烟 flip=-1/gain=+1 与 py/C/java 三实现同语义。
- 沙箱同日两次换实例回收全盘，存照纪律零丢失：树内件随班重建（run_link-v1.py 一键全串复跑），下载件账存 md5 可重下。
- 对账器升 v3：规则五A 账实三态＝在盘｜rebuildable（toolchain_dl 缺失不判 warn）｜warn（其余缺失）。

## 入口

- `tooling/`　**工具型**：31语言独立入口。别人的语言写的验证代码，是什么语言就进哪个语言名文件夹。
- `own/`　**自有型**：自己的格式 `format/`、操作系统 `os/`、编程语言 `lang/`、编译器 `compiler/`、数字生命 `digitallife/`。

tooling 下31入口（老哥原话顺序）：
rust cangjie wasi slangc glslang slang nim zig ｜ go mojo julia python javascript ruby kotlin shell sql lua dart ocaml haskell lisp scala erlang smalltalk prolog elixir clojure ada haxe hare

## 三条公约

1. **范畴靠标签，不靠目录名**。同名不冲突，冲突时看 manifest 的 `category` 与 `polarity`。
2. **跨范畴只能呼叫，不能直接引用**。直接引用一律由 `tools/check_boundary.py` 拦死；合法呼叫在 manifest 的 `call` 字段登记。
3. **元输入法归工具型验证代码**，进 `tooling/`，不进 `own/`（数字生命设计范畴）。

## "式"写 manifest，不做目录

四组式做成四个字段，不为式开文件夹（十几式×31语言，目录树会爆）：

| 字段 | 组 | 取值（老哥原词） |
| --- | --- | --- |
| `tense` | 时间 | 过去式 现在式 未来式 后来式 |
| `aspect` | 体 | 完结式 进行式 未完式 |
| `modality` | 约定与例外 | 约定式 例外式 |
| `belonging` | 归属 | 身外式 芥外式 外所属式 初心式 近属式 外来式 |

每个代码单元一条 manifest 记录，即可标"未来式·进行体·约定·近属"，不用为组合开目录。

## 对账命令

```
python3 work/hunyuan/tools/check_boundary_v3.py
```

违规（err）退出码非零；警示（warn）只列不改状态；rebuildable 只报数不判警示。

## 全串复跑（树重建后自证）

```
python3 work/hunyuan/tooling/python/run_link-v1.py
```

链路：.lsh 原语序列 → 转译器出C → gcc 双产物 → 可执行件跑出数字 ＋ ctypes 复跑 .so 校验全等。

## 封闭性验证（v1.6班）

```
python3 work/hunyuan/tooling/python/lingshu_closure-v1.py
```

七命题全过＝五原语封闭性成立：P1值域｜P2职责｜P3 CONJ恒真｜P4 FLIP对合｜P5共轭复原（v/tau双复原）｜P6 JUDGE判定律｜P7 fuzz5000（种子20261205可复现）双实现（python参考 vs gcc编译lingshu_ref-v1.c）终态全等。

边界立账候裁：**B1** v=INT64_MIN时JUDGE之-v溢出UB（fuzz实证16例，C环绕出负mag与python数学mag分歧）；**B2** JUDGE负阈值放宽。扩IR沿此框架回归。
