#!/usr/bin/env sh
# 仅对已有事实数据汇总，不采集/推断事实。不依赖 Python。
set -eu
if [ "$#" -ne 1 ] || [ ! -f "$1" ]; then
  echo "用法: sh scripts/metrics-summary.sh .maef/metrics/tasks.csv" >&2
  exit 2
fi
awk -F, '
BEGIN { OFS=""; expected="task_id,started_at,accepted_at,total_change_items,deviation_items,entered_verification,reworked,delivered,regression_affected,regression_defects,cycle_hours"; bad=0 }
NR==1 { gsub(/\r$/, "", $0); if ($0!=expected) { print "CSV表头与契约不一致" > "/dev/stderr"; exit 2 }; next }
/^[[:space:]]*$/ { next }
{
  if (NF!=11 || $1=="") { print "第" NR "行字段错误" > "/dev/stderr"; bad=1; next }
  if ($4!~/^[0-9]+$/ || $5!~/^[0-9]+$/ || $6!~/^[01]$/ || $7!~/^[01]$/ || $8!~/^[01]$/ || $9!~/^[01]$/ || $10!~/^[0-9]+$/ || ($11!="" && $11!~/^[0-9]+([.][0-9]+)?$/)) { print "第" NR "行数值无效" > "/dev/stderr"; bad=1; next }
  if ($5>$4 || ($7==1 && $6!=1) || ($9==1 && $8!=1) || ($8==1 && ($2=="" || $3=="" || $11=="" || $6!=1)) || ($8==0 && $3!="")) { print "第" NR "行逻辑不一致" > "/dev/stderr"; bad=1; next }
  if (seen[$1]++) { print "重复 task_id: " $1 > "/dev/stderr"; bad=1; next }
  n++; verified+=$6; rework+=$7; delivered+=$8; regressed+=$9; reg_defects+=$10;
  if ($8==1) { changes+=$4; deviations+=$5 }
  if ($8==1) { cycles[++c]=$11+0; sum_cycle+=$11 }
}
END {
  if (NR==0) { print "CSV文件为空" > "/dev/stderr"; exit 2 }
  if (bad) exit 2
  print "任务记录数：", n+0, "；进入验证：", verified+0, "；已交付：", delivered+0
  if (changes) printf "需求偏离率：%.2f%% (%d/%d)\n", 100*deviations/changes, deviations, changes; else print "需求偏离率：N/A (无变更项分母)"
  if (verified) printf "返工率：%.2f%% (%d/%d)\n", 100*rework/verified, rework, verified; else print "返工率：N/A (无验证任务分母)"
  if (delivered) printf "回归问题率：%.2f%% (%d/%d)；确认回归缺陷 %d 个\n", 100*regressed/delivered, regressed, delivered, reg_defects; else print "回归问题率：N/A (无已交付任务分母)"
  if (!c) { print "完整交付时间：N/A"; exit }
  for (i=1;i<=c;i++) for (j=i+1;j<=c;j++) if (cycles[i]>cycles[j]) { t=cycles[i]; cycles[i]=cycles[j]; cycles[j]=t }
  med=(c%2)?cycles[(c+1)/2]:(cycles[c/2]+cycles[c/2+1])/2
  printf "完整交付时间：中位数 %.2f 小时；均值 %.2f 小时（n=%d）\n", med, sum_cycle/c, c
}
' "$1"
