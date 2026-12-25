# Backup and recovery

**Before changing firmware**, identify the exact hardware and flash layout. The steps below describe only the supported LY1501 V831 / RTL8821CS / 16 MiB SPI target. They are not a universal Allwinner flashing guide.

1. Use the hardware FEL button when powering on, then connect the adapter directly over USB data.
2. With a compatible build of [sunxi-tools](https://github.com/linux-sunxi/sunxi-tools), list devices and verify exactly one intended V831 and the correct SPI flash capacity.
3. Read the entire flash twice rather than relying on a single copy:

```bash
sudo sunxi-fel -l
sudo sunxi-fel version
sudo sunxi-fel spiflash-info
sudo sunxi-fel -p spiflash-read 0 0x1000000 backup-first.bin
sudo sunxi-fel -p spiflash-read 0 0x1000000 backup-second.bin
python3 tools/check_backup.py backup-first.bin backup-second.bin --extract-customer original-customer.bin
```

The read-only checker compares both dumps, confirms the expected pristine customer payload at the known offset, and optionally exports exactly 6 MiB of original customer data. **Keep all backups and device-specific hashes private.** It does not establish that every board with matching data has the same hardware. Verify physical identification, flash chip size and layout.

## When an OTA fails

Do not repeatedly upload or interrupt power while the updater reports an active write. If the adapter remains unreachable after it has had time to finish, use FEL. Audit the actual boot state and partition mapping; an interrupted native update may also have altered the boot environment.

With the *same* verified adapter in FEL, and an intact recovery copy from its own original flash, a customer-only restore for the known layout is:

```bash
# Only after confirming exact target, offset and recovery-file SHA-256.
sudo sunxi-fel -p spiflash-write 0x6e0000 original-customer.bin
sudo sunxi-fel -p spiflash-read 0x6e0000 0x600000 customer-readback.bin
cmp original-customer.bin customer-readback.bin
```

Wait for a successful comparison before power cycling. A customer-only restore will not fix an interrupted update that changed boot environment or damaged other partitions. Full recovery requires careful device-specific investigation; never flash a backup from another unit, or a full customer image at offset zero. The private/identity partition and all OEM credentials must remain intact.

Use the corresponding `dist/SHA256SUMS` to verify locally-built output. Generated firmware and raw backups should stay outside public Git history.
