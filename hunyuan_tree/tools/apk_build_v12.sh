#!/bin/bash
# 灵枢最小链 APK v1.2 打包管线（手工链：aapt2→javac→d8→zip→zipalign→apksigner）
# v1.2变更：.so路径 jniLibs/arm64-v8a/ → lib/arm64-v8a/（Android装载标准路径）
#          .so换NDK r28b交叉编译件；versionCode 3 / versionName 1.2
set -e
ROOT=/home/z/my-project/work/hunyuan
DL=/home/z/my-project/work/toolchain_dl
BT=$DL/android-14
PLAT=$DL/android-34/android.jar
NDK=$DL/android-ndk-r28b/toolchains/llvm/prebuilt/linux-x86_64/bin
BUILD=$ROOT/build/apk_v12
APKOUT=$ROOT/build/apk/lingshu_minlink-v1.2.apk

rm -rf $BUILD && mkdir -p $BUILD/gen $BUILD/obj $BUILD/out/lib/arm64-v8a
cd $ROOT

# 0) keystore（账面pass lingshu2026，alias lingshu；盘上旧件已被沙箱回收，同参数重建）
if [ ! -f $BUILD/lingshu_debug.keystore ]; then
  $DL/jdk-21.0.13.1+2/bin/keytool -genkeypair -keystore $BUILD/lingshu_debug.keystore \
    -alias lingshu -keyalg RSA -keysize 2048 -validity 10000 \
    -storepass lingshu2026 -keypass lingshu2026 \
    -dname "CN=Lingshu Minlink, OU=Lingshu, O=Lingshu, L=Net, ST=Net, C=CN" 2>/dev/null
fi

# 1) aapt2 compile+link → base.apk 与 R.java
$BT/aapt2 compile --dir apk_min/res -o $BUILD/res.zip 2>/dev/null || true
$BT/aapt2 link -o $BUILD/base.apk -I $PLAT --manifest apk_min/AndroidManifest.xml \
  --java $BUILD/gen --auto-add-overlay $BUILD/res.zip 2>/dev/null || \
$BT/aapt2 link -o $BUILD/base.apk -I $PLAT --manifest apk_min/AndroidManifest.xml \
  --java $BUILD/gen

# 2) javac --release 8 → .class
$DL/jdk-21.0.13.1+2/bin/javac --release 8 -classpath $PLAT \
  -d $BUILD/obj apk_min/MainActivity.java $BUILD/gen/app/lingshu/minlink/R.java

# 3) d8 → classes.dex
java -cp $BT/lib/d8.jar com.android.tools.r8.D8 --release --min-api 24 \
  --output $BUILD/out $(ls $BUILD/obj/app/lingshu/minlink/*.class)
[ -f $BUILD/out/classes.dex ]

# 4) strip .so 后入位 lib/arm64-v8a/（v1.2 修正：Android 装载只认 lib/<abi>/）
$NDK/llvm-strip -o $BUILD/out/lib/arm64-v8a/liblingshu.so $ROOT/build/liblingshu.so

# 5) zip 组装（base.apk 底包解出 manifest+arsc，叠 dex 与 so；零压缩存）
cd $BUILD/out
unzip -o -q $BUILD/base.apk
rm -f $BUILD/unsigned.apk
zip -q -X -r $BUILD/unsigned.apk AndroidManifest.xml resources.arsc classes.dex lib

# 6) zipalign 4
$BT/zipalign -f 4 $BUILD/unsigned.apk $BUILD/aligned.apk

# 7) apksigner 签名（v1+v2）
java -jar $BT/lib/apksigner.jar sign --ks $BUILD/lingshu_debug.keystore \
  --ks-pass pass:lingshu2026 --ks-key-alias lingshu \
  --out $APKOUT $BUILD/aligned.apk

# 8) 校验
java -jar $BT/lib/apksigner.jar verify --print-certs $APKOUT | head -3
echo "=== APK v1.2 done ==="
ls -la $APKOUT
unzip -l $APKOUT
