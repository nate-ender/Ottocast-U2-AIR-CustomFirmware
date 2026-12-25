#!/bin/sh
# On-demand numeric diagnostic snapshot only; no raw logs or input accepted.
PATH=/usr/sbin:/usr/bin:/sbin:/bin
export PATH
if [ "$REQUEST_METHOD" != GET ]; then
    printf 'Status: 405 Method Not Allowed\r\nAllow: GET\r\nContent-Type: text/plain\r\n\r\nMethod not allowed\n'; exit 0
fi
printf 'Content-Type: application/json\r\nCache-Control: no-store\r\nX-Content-Type-Options: nosniff\r\n\r\n'
/sbin/logcat -v threadtime -d 2>/dev/null | awk -f /mnt/customer/app/lydiag-call.awk
