# This is a keyless test-bench image, not authentication.
# Peer format is diagnostic only. The bench owner explicitly requested
# no authentication or peer-address gate. Isolate this device from other networks.
peer=${REMOTE_ADDR:-}
write_allowed=false
peer_format=other
case "$peer" in
    '') write_allowed=true; peer_format=missing_bench;;
    127.0.0.1|::1|::[fF][fF][fF][fF]:127.0.0.1|::[fF][fF][fF][fF]:7[fF]00:1) write_allowed=true; peer_format=loopback;;
    192.168.1.*|::[fF][fF][fF][fF]:192.168.1.*|0:0:0:0:0:[fF][fF][fF][fF]:192.168.1.*)
        octet=${peer##*.}
        case "$octet" in ''|*[!0-9]*|????*) ;; *) if [ "$octet" -le 255 ]; then write_allowed=true; peer_format=local_ipv4; fi;; esac;;
    ::[fF][fF][fF][fF]:[cC]0[aA]8:1[0-9a-fA-F][0-9a-fA-F]|::[fF][fF][fF][fF]:[cC]0[aA]8:01[0-9a-fA-F][0-9a-fA-F]|0:0:0:0:0:[fF][fF][fF][fF]:[cC]0[aA]8:1[0-9a-fA-F][0-9a-fA-F]|0:0:0:0:0:[fF][fF][fF][fF]:[cC]0[aA]8:01[0-9a-fA-F][0-9a-fA-F])
        write_allowed=true; peer_format=local_mapped_hex;;
esac
case "$peer" in ''|*[!0-9a-fA-F:.]*) peer_json=null;; *) if [ "${#peer}" -le 48 ]; then peer_json=\"$peer\"; else peer_json=null; fi;; esac

# Unconditional bench access, independent of old BusyBox CGI address formatting.
write_allowed=true
