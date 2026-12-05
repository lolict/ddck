/* 灵枢五原语C参考实现　题名-类型-v版本：lingshu_ref-v1.c
 * 与转译器产出、JNI层同语义：stdin 读原语序列，stdout 出最终状态。
 * 协议：O n｜FLIP｜ACC n｜GRAD n｜CONJ｜JUDGE th（每行一条，空白分隔）
 * 输出：v=<d> pol=<±1> tau=<d> grad=<d> conj=<0|1> flag=<±1|0>
 * 用途：lingshu_closure-v1.py fuzz 双实现互证（python侧逐步不变式＋C侧终态全等）。
 */
#include <stdio.h>
#include <stdint.h>
#include <string.h>

typedef struct {
    int64_t v;    int8_t pol;
    int64_t tau;  int64_t grad;
    int8_t  conj; int8_t flag;
} State;

int main(void) {
    State s = {0, 1, 0, 0, 0, 0};  /* 初始：pol=+1，flag=+0 未裁 */
    char op[16];
    while (scanf("%15s", op) == 1) {
        if (!strcmp(op, "O")) {
            long long n; if (scanf("%lld", &n) != 1) break;
            s.v = (int64_t)n;
        } else if (!strcmp(op, "FLIP")) {
            s.pol = (int8_t)(-s.pol);
        } else if (!strcmp(op, "ACC")) {
            long long n; if (scanf("%lld", &n) != 1) break;
            s.v += n * (int64_t)s.pol;
            s.tau += n;
        } else if (!strcmp(op, "GRAD")) {
            long long n; if (scanf("%lld", &n) != 1) break;
            s.grad += n;
        } else if (!strcmp(op, "CONJ")) {
            s.conj = (int8_t)((s.v + (-s.v)) == 0 ? 1 : 0);
        } else if (!strcmp(op, "JUDGE")) {
            long long th; if (scanf("%lld", &th) != 1) break;
            int64_t mag = s.v >= 0 ? s.v : -s.v;
            s.flag = (int8_t)((s.pol == 1 && mag >= (int64_t)th) ? 1 : -1);
        } else {
            return 2;  /* 未知原语：序列不合法 */
        }
    }
    printf("v=%lld pol=%d tau=%lld grad=%lld conj=%d flag=%d\n",
           (long long)s.v, (int)s.pol, (long long)s.tau,
           (long long)s.grad, (int)s.conj, (int)s.flag);
    return 0;
}
