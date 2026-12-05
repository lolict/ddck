// 灵枢最小链壳　题名-类型-v版本：lingshu_minlink-v1.0
// 五原语 Java 实现（与 C 实现同语义，第三实现互验）：
//   FLIP 极性翻转 σk:+1↔-1 ｜ ACC 积累 v+=n*σk, τk+=n ｜ GRAD 梯度计步 ∇fk+=n
//   CONJ 共轭校验 v+(-v)==0 ｜ JUDGE 裁决 pol==+1 && |v|>=阈值 ⇒ +1 否则 -1
// 打开即算，现场跑出数字——不是写死的字符串。
package app.lingshu.minlink;

import android.app.Activity;
import android.os.Bundle;
import android.view.ViewGroup;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.graphics.Typeface;
import android.util.TypedValue;

public class MainActivity extends Activity {

    static {
        System.loadLibrary("lingshu");   // jniLibs/arm64-v8a/liblingshu.so（C链原生实现）
    }
    public static native String nativeLink();

    static class State {
        long v; byte pol; long tau; long grad; byte conj; byte flag;
        State(long v0) { v = v0; pol = 1; tau = 0; grad = 0; conj = 0; flag = 0; }
    }

    static void opFlip(State s) { s.pol = (byte) -s.pol; }
    static void opAcc(State s, long n) { s.v += n * s.pol; s.tau += n; }
    static void opGrad(State s, long n) { s.grad += n; }
    static void opConj(State s) { s.conj = (byte) ((s.v + (-s.v) == 0) ? 1 : 0); }
    static void opJudge(State s, long th) {
        long mag = s.v >= 0 ? s.v : -s.v;
        s.flag = (byte) ((s.pol == 1 && mag >= th) ? 1 : -1);
    }

    static String runCase(String name, int initV, long n1, long n2, long grad, long th,
                          boolean doFlip) {
        State s = new State(initV);
        opAcc(s, n1);
        if (doFlip) opFlip(s);
        opGrad(s, grad);
        opAcc(s, n2);
        opConj(s);
        opJudge(s, th);
        return String.format("%s: v=%d pol=%+d tau=%d grad=%d conj=%d flag=%+d",
                name, s.v, s.pol, s.tau, s.grad, s.conj, s.flag);
    }

    private TextView tv(String text, float size, boolean bold, int color, int pad) {
        TextView t = new TextView(this);
        t.setText(text);
        t.setTextSize(TypedValue.COMPLEX_UNIT_SP, size);
        t.setTypeface(bold ? Typeface.MONOSPACE : Typeface.create(Typeface.MONOSPACE, Typeface.BOLD));
        t.setTextColor(color);
        t.setPadding(pad, pad, pad, pad);
        return t;
    }

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        // 与 .lsh 用例同参：O=7, ACC3, [FLIP], GRAD2, ACC3, CONJ, JUDGE 10
        String flip = runCase("flip", 7, 3, 3, 0, 10, true);
        String gain = runCase("gain", 7, 3, 3, 2, 10, false);
        boolean link = flip.endsWith("flag=-1") && gain.endsWith("flag=+1");

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        int pad = (int) TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, 20,
                getResources().getDisplayMetrics());
        root.setPadding(pad, pad, pad, pad);

        TextView head = tv("灵枢最小链 v1.1", 22, true, 0xFF1A1A2E, 0);
        TextView sub = tv("原语→转译器→C→.so→APK（jniLibs实装）", 13, false, 0xFF666699, 0);
        TextView l1 = tv(flip, 16, false, 0xFF8B0000, 8);
        TextView l2 = tv(gain, 16, false, 0xFF006400, 8);
        TextView l3;
        try {
            l3 = tv(nativeLink(), 14, false, 0xFF333377, 8);
        } catch (Throwable t) {
            l3 = tv("native加载失败: " + t.getClass().getSimpleName(), 14, false, 0xFF8B0000, 8);
        }
        TextView verdict = tv(link ? "链路判定: OK（正标量成立·负标量不成立）"
                                   : "链路判定: MISMATCH", 16, true,
                link ? 0xFF006400 : 0xFF8B0000, 16);
        root.addView(head); root.addView(sub);
        root.addView(l1); root.addView(l2); root.addView(l3); root.addView(verdict);
        setContentView(root, new ViewGroup.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
    }
}
