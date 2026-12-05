#!/bin/bash
# archive_1128.sh — 老哥11-28对话批量抓取存档（11 DS + 4 豆包）
# 用法：bash archive_1128.sh <起始序号> <结束序号>（budget分段断点续抓）
set -u
OUT=/home/z/my-project/work/archive_1128
mkdir -p $OUT

DS_IDS=(1y5a4l4o24k64k8npg lu921nlitzuch3a90y dk85euqc7h0h0y1thi bxli578a3mo3lvwftd xz9wtwpwrp1hq3ger9 7mnfboikp5gpxsd1tu mrwq6127pmg93rgva0 p47204z44yxgt1b702 mscxaslrx6ymgbfac6 2qdun3tpnfl59b1ekd 4afczga0slh13m2hyb)
DB_IDS=(xugjsiJwDDDF9IpTu xWYmqSVvs21k7E2fJ xosSejXMPkAgV6Np6 xs6Uzezjt7vr8DZYD)

ALL=()
for id in "${DS_IDS[@]}"; do ALL+=("https://chat.deepseek.com/share/$id|ds_$id"); done
for id in "${DB_IDS[@]}"; do ALL+=("https://www.doubao.com/thread/$id|db_$id"); done

START=${1:-1}
END=${2:-15}

for i in $(seq $START $END); do
  idx=$((i-1))
  [ $idx -ge ${#ALL[@]} ] && break
  url="${ALL[$idx]%%|*}"
  name="${ALL[$idx]##*|}"
  f=$OUT/$name.txt
  if [ -s "$f" ]; then echo "skip $name (已抓)"; continue; fi
  echo "--- [$i/15] $url"
  agent-browser open "$url" >/dev/null 2>&1
  sleep 5
  agent-browser wait --load networkidle >/dev/null 2>&1 || sleep 3
  agent-browser get text body > "$f.tmp" 2>/dev/null
  # 元数据头
  { echo "# 存档URL: $url"; echo "# 抓取: $(date '+%F %T %Z')"; echo "# 字节: $(wc -c < $f.tmp)"; echo "---"; cat "$f.tmp"; } > "$f"
  rm -f "$f.tmp"
  sz=$(wc -c < "$f")
  echo "    saved $name ${sz}B"
done
echo "=== batch done: ls $OUT ==="
ls -la $OUT | tail -20
