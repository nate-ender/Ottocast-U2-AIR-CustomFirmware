# Sourced by the existing customer startup scripts. No background task.
lydiag_mark() {
    [ -d /tmp/lydiag ] || return 0
    read lydiag_up lydiag_idle < /proc/uptime || return 0
    printf '%s\t%s\n' "$lydiag_up" "$1" >> /tmp/lydiag/boot.tsv
}
lydiag_init() {
    mkdir -p /tmp/lydiag || return 0
    chmod 700 /tmp/lydiag
    # Retire only the custom web-console credentials from prior versions.
    rm -f /tmp/lydiag/terminal-root.key
    if grep -q ' /mnt/UDISK ' /proc/mounts && [ -f /mnt/UDISK/lydiag-terminal.sha256 ]; then
        rm -f /mnt/UDISK/lydiag-terminal.sha256
        sync
    fi
    : > /tmp/lydiag/boot.tsv
    ly_diag_uart=/sys/module/sunxi_uart/parameters/debug_mode
    if [ -w "$ly_diag_uart" ] && (echo 1 > "$ly_diag_uart") 2>/dev/null; then
        read ly_diag_uart_value < "$ly_diag_uart" || ly_diag_uart_value=unknown
        printf '%s\n' "$ly_diag_uart_value" > /tmp/lydiag/uart
    else
        printf '%s\n' unavailable > /tmp/lydiag/uart
    fi
    echo "[lydiag 0.4.1] UART debug: $(cat /tmp/lydiag/uart 2>/dev/null); type 'lydiag help'"
    ly_diag_uart_value=; ly_diag_uart=
    lydiag_mark customer_init
}
