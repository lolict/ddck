/* 灵枢转译器产出　源: demo_gain-v1.lsh　main_label: gain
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
    printf("%s: v=%lld pol=%+d tau=%lld grad=%lld conj=%d flag=%+d\n",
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
    State s = { .v = 7, .pol = 1, .tau = 0, .grad = 0, .conj = 0, .flag = 0 };
    st_show(&s, "init");
    op_acc(&s, 3LL);
    st_show(&s, "step-1-acc");
    op_grad(&s, 2LL);
    st_show(&s, "step-2-grad");
    op_acc(&s, 3LL);
    st_show(&s, "step-3-acc");
    op_conj(&s);
    st_show(&s, "step-4-conj");
    op_judge(&s, 10LL);
    st_show(&s, "step-5-judge");
    return 0;
}
