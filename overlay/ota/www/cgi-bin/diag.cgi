#!/bin/sh
# Diagnostics and local bench CGI routes.
PATH=/usr/sbin:/usr/bin:/sbin:/bin
export PATH
# Route tuning through the already-working diagnostics CGI as well.
case "$QUERY_STRING" in
    startup=1) exec /mnt/customer/app/lydiag-tuning;;
    terminal=1) exec /mnt/customer/app/lydiag-terminal;;
esac
if [ "$REQUEST_METHOD" != GET ]; then
    printf 'Content-Type: application/json\r\nCache-Control: no-store\r\n\r\n{"ok":false,"error":"Method not allowed"}\n'; exit 0
fi
printf 'Content-Type: application/json\r\nCache-Control: no-store\r\nX-Content-Type-Options: nosniff\r\n\r\n'
printf '{"firmware":"LY1501 Diagnostics 0.4.1",'
awk 'NR==1 {printf "\"uptime\":%.2f,",$1}' /proc/uptime
awk '/^MemTotal:/ {t=$2} /^MemAvailable:/ {a=$2; seen=1} /^MemFree:/ {f=$2} END {printf "\"memory_kib\":%d,\"memory_available_kib\":%d,\"memory_available_estimate\":%s,",t,(seen?a:f),(seen?"false":"true")}' /proc/meminfo
awk '$1=="cpu" {total=0; for(i=2;i<=9;i++)total+=$i; printf "\"cpu_ticks\":%.0f,\"cpu_idle_ticks\":%.0f,",total,$5+$6; exit}' /proc/stat
awk 'NR==1{printf "\"load1\":%.2f,",$1}' /proc/loadavg
awk '$1=="wlan0:" {printf "\"wifi\":{\"rx_bytes\":%.0f,\"rx_errors\":%.0f,\"rx_dropped\":%.0f,\"tx_bytes\":%.0f,\"tx_errors\":%.0f,\"tx_dropped\":%.0f},",$2,$4,$5,$10,$12,$13; found=1} END{if(!found)printf "\"wifi\":null,"}' /proc/net/dev
uart=unavailable
[ ! -r /tmp/lydiag/uart ] || read uart < /tmp/lydiag/uart
case "$uart" in 1|Y|y) uart=enabled;; 0|N|n) uart=disabled;; *) uart=unavailable;; esac
printf '"uart":"%s","milestones":[' "$uart"
if [ -r /tmp/lydiag/boot.tsv ]; then
    awk 'NF==2 && $1 ~ /^[0-9]+([.][0-9]+)?$/ && $2 ~ /^[a-z_]+$/ {if(n++)printf ","; printf "{\"seconds\":%.2f,\"event\":\"%s\"}",$1,$2}' /tmp/lydiag/boot.tsv
fi
printf ']}\n'
