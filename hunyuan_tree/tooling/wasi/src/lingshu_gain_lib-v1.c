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

__attribute__((visibility("default"))) void st_show(const State *s, const char *tag) {
    printf("%s: v=%lld pol=%+d tau=%lld grad=%lld conj=%d flag=%+d\n",
           tag, (long long)s->v, (int)s->pol, (long long)s->tau,
           (long long)s->grad, (int)s->conj, (int)s->flag);
}

__attribute__((visibility("default"))) void op_flip(State *s) { s->pol = (int8_t)(-s->pol); }

__attribute__((visibility("default"))) void op_acc(State *s, int64_t n) {
    s->v += n * (int64_t)s->pol;
    s->tau += n;
}

__attribute__((visibility("default"))) void op_grad(State *s, int64_t n) { s->grad += n; }

__attribute__((visibility("default"))) void op_conj(State *s) {
    /* 共轭不变性：v 与镜像 -v 之和恒为零 */
    s->conj = (int8_t)((s->v + (-s->v)) == 0 ? 1 : 0);
}

__attribute__((visibility("default"))) void op_judge(State *s, int64_t th) {
    int64_t mag = s->v >= 0 ? s->v : -s->v;
    s->flag = (int8_t)((s->pol == 1 && mag >= th) ? 1 : -1);
}

__attribute__((visibility("default"))) State* st_new(long long v) {
    State *s = (State*)malloc(sizeof(State));
    s->v = (int64_t)v; s->pol = 1; s->tau = 0; s->grad = 0; s->conj = 0; s->flag = 0;
    return s;
}

__attribute__((visibility("default"))) void st_free(State *s) { free(s); }
