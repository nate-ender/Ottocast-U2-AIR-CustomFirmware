# Diagnostics & useful fault reports

Run one-shot commands in the bench console while parked.

| Command | Output |
|---|---|
| `lydiag status` | Version, memory, load and boot timings |
| `lydiag boot` | Boot milestone timestamps |
| `lydiag startup-status` | Actual and next-boot startup profile |
| `lydiag audio` | Audio format/buffer-related logs |
| `lydiag call` | Bounded numeric call telemetry |
| `lydiag call-log` | Call-related log lines |
| `lydiag usb` | USB gadget info |
| `lydiag net` | Network/interface counters |
| `lydiag processes` | Active processes |

If an intermittent problem occurs, capture the failing state before rebooting or changing settings. Compare against a known-good state using the same head unit, phone, audio source, and settings. Report the bench version, OEM version, adapter model and SoC, vehicle/head unit, selected startup mode, and a short description of the symptom.

Do not post raw full logs, MAC addresses, serial numbers, phone names, call metadata, pairing data, authentication material, or backups. Redact identifiers before posting selected lines. The numeric call diagnostics API intentionally does not return caller information or audio contents.

## Intermittent volume control

If steering-wheel volume stops working but track skip works, note whether physical head-unit volume also fails, whether a volume overlay appears, whether FM/radio volume works after changing sources, and whether pausing/resuming CarPlay alone restores control. Capture `lydiag audio`, `lydiag boot` and timestamps before and after the recovery. This will help distinguish a head-unit audio routing/focus or stream-handshake issue from an input-button transport issue. Exact cause is not yet established.
