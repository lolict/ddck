/* 灵枢最小链·JNI层　题名-类型-v版本：lingshu_jni-v1.c
 * 五原语C实现（与转译器产出同语义）＋JNI导出，zig cc 编 aarch64-android .so。
 * 导出：Java_app_lingshu_minlink_MainActivity_nativeLink
 * 返回串：两条用例的现场计算结果（.so 内真算，非字符串常量）。
 */
#include <jni.h>
#include <stdint.h>

typedef struct {
    int64_t v; int8_t pol; int64_t tau; int64_t grad; int8_t conj; int8_t flag;
} State;

static void op_flip(State *s) { s->pol = (int8_t)(-s->pol); }
static void op_acc(State *s, int64_t n) { s->v += n * (int64_t)s->pol; s->tau += n; }
static void op_grad(State *s, int64_t n) { s->grad += n; }
static void op_conj(State *s) { s->conj = (int8_t)((s->v + (-s->v)) == 0 ? 1 : 0); }
static void op_judge(State *s, int64_t th) {
    int64_t mag = s->v >= 0 ? s->v : -s->v;
    s->flag = (int8_t)((s->pol == 1 && mag >= th) ? 1 : -1);
}

/* 极简整数转串（零 libc 依赖），返回写到的末位 */
static char *put_i64(char *p, int64_t x) {
    if (x < 0) { *p++ = '-'; x = -x; }
    char tmp[24]; int n = 0;
    do { tmp[n++] = (char)('0' + (int)(x % 10)); x /= 10; } while (x > 0);
    while (n > 0) *p++ = tmp[--n];
    return p;
}
static char *put_str(char *p, const char *s) {
    while (*s) *p++ = *s++;
    return p;
}

static int64_t run_case_flip(void) { State s = {7, 1, 0, 0, 0, 0};
    op_acc(&s, 3); op_flip(&s); op_acc(&s, 3); op_conj(&s); op_judge(&s, 10);
    return s.flag; }
static int64_t run_case_gain(void) { State s = {7, 1, 0, 0, 0, 0};
    op_acc(&s, 3); op_grad(&s, 2); op_acc(&s, 3); op_conj(&s); op_judge(&s, 10);
    return s.flag; }

JNIEXPORT jstring JNICALL
Java_app_lingshu_minlink_MainActivity_nativeLink(JNIEnv *env, jclass cls) {
    (void)cls;
    int64_t f = run_case_flip();
    int64_t g = run_case_gain();
    char buf[192];
    char *p = buf;
    p = put_str(p, "native(.so) arm64: flip flag=");
    p = put_i64(p, f);
    p = put_str(p, " | gain flag=");
    p = put_i64(p, g);
    p = put_str(p, (f == -1 && g == 1) ? " | 判定OK(C链互验)" : " | 判定MISMATCH");
    *p = 0;
    return (*env)->NewStringUTF(env, buf);
}
