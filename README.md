# Ottocast U2-AIR Bench Firmware

**Unofficial community diagnostics, startup tuning, and local firmware updates for the Ottocast U2-AIR wireless CarPlay adapter (LY1501).**

An experimental extension to the original firmware, not a replacement for the CarPlay protocol stack. It leaves the OEM CarPlay and Wi-Fi executables intact and adds diagnostics and management pages. The project began with a confirmed Ottocast U2-AIR using the Allwinner V831, recovered and backed up through Allwinner FEL. This independent project is not affiliated with or endorsed by Ottocast.

> **Bench-only build.** The root console in this release deliberately has **no authentication**. Anyone who can reach the adapter can run root commands. Build only for an isolated device you own, and never expose the service on an untrusted network. Firmware updates can brick devices or reset pairings. Read the recovery steps before flashing.

## What it does

| Feature | Description |
|---|---|
| Diagnostics | Boot milestones, CPU, available memory, Wi-Fi interface counters, USB/UART status |
| Startup tuning | Optional early Wi-Fi startup and shorter RCP readiness waits, applied next boot |
| Audio & wireless | Existing OEM audio stream, Wi-Fi channel, microphone, video and delayed-start settings |
| Call diagnostics | Observed call audio format, mode transitions and buffer-warning counters |
| Bench console | One-shot shell commands from a phone or laptop; no persistent TTY |
| OTA manager | Upload a locally-built customer-only update using the original updater |

None of the audio settings guarantee lower call latency or lossless music. Faster-start modes are experimental. The original startup sequence and audio defaults remain unchanged until explicitly selected.

## Supported hardware

| Field | Tested target |
|---|---|
| Retail model | Ottocast U2-AIR |
| Internal firmware project | LY1501 |
| SoC | Allwinner V831 |
| Wi-Fi module | RTL8821CS |
| Flash | 16 MiB SPI |
| Original OEM app version | `25060512.1501.2` |
| Customer image | SquashFS 4, XZ, 256 KiB blocks |
| Customer partition | `0x6e0000` / `0x600000` (6 MiB) |
| Adapter management address | `192.168.1.101` |

**Do not assume every Ottocast U2-AIR hardware revision, another V831 adapter, or another LY1501 device uses the same layout.** The build tool requires the exact original OEM archive and customer payload. v0.4.1 has been tested via OTA and the management pages on one physical adapter; no broader compatibility claim is made.

## Quick start

### 1. Obtain the original update and make a backup

The repository intentionally contains **no vendor binaries, full firmware dump, serial numbers, device credentials or private logs**. Get the original firmware from your adapter's legitimate update source. For the tested release, the OEM's version manifest identified:

```text
https://cpbox-abroad.oss-us-west-1.aliyuncs.com/1501/update.img
```

The file at this URL may change. Do not substitute a different firmware if the hash fails.

Expected SHA-256 of the **original** archive:

```text
3b7df319d2d781b3f4d58b8d9d511467242cd4e21b3bfd59cac8452e9d20c1d6
```

Make and verify two full SPI flash backups using FEL before flashing. See [Backup and recovery](docs/recovery.md). Keep them private.

### 2. Install build dependencies

**macOS** (Homebrew):

```bash
brew install squashfs python node
```

**Debian / Ubuntu:**

```bash
sudo apt install squashfs-tools python3 nodejs patch
```

The build needs Python 3.9+, SquashFS tools and `patch`. Node is only needed for tests. No cross-compiler or network access is needed during the build.

### 3. Build the local firmware

Place the verified OEM update anywhere on your computer. From the repository root:

```bash
python3 tools/build.py --stock-ota ~/Downloads/update.img --acknowledge-bench
```

The script validates the original MD5-wrapped CRC CPIO archive, checks the precise supported SHA-256 values, extracts the customer filesystem, applies a narrow patch to three OEM startup scripts, and adds the open project overlay. It then repacks, re-extracts and checks every regular file, rebuilds the original console character device, verifies the OTA package, and outputs:

```text
dist/
  LY1501_OTA_v0.4.1.img
  customer-v041.bin
  SHA256SUMS
```

Outputs contain the original vendor executables and are excluded from Git. Do not publish them as release assets. Fixed filesystem timestamps and explicit build options support reproducibility with the same SquashFS tools version; hashes can differ across build-tool versions. The build does not communicate with or flash the adapter.

### 4. Install

Only on the verified hardware with the exact supported stock firmware and tested recovery path. Use stable power while parked and connected to the adapter WLAN.

If the existing OEM upload endpoint is available, first inspect it:

```bash
curl --noproxy '*' -f 'http://192.168.1.101/cgi-bin/index.cgi?id=host'
```

Check that `sys.appver` is the supported OEM version and that `update` is idle (0). This is not a substitute for hardware/backup verification. When ready:

```bash
curl --noproxy '*' -f \
  -F 'file=@dist/LY1501_OTA_v0.4.1.img;type=application/octet-stream' \
  'http://192.168.1.101/cgi-bin/index.cgi?id=upload'
```

The manufacturer's updater checks the project and MD5, then installs only the customer image using its original SWUpdate stage logic. **It can reset UDISK settings and pairings.** It may temporarily disconnect Wi-Fi. Poll the host endpoint as above; state 1/2 means validating/installing, 3 means the OEM updater reports completion, 4 means failure. If state 3 persists and it doesn't reboot automatically, power-cycle after completion. Do not interrupt an active installation or repeatedly retry on failure.

This OTA flow has been exercised on the tested adapter. No automatic partition rollback is implemented. Use FEL recovery if necessary.

### 5. Open the management interface

After restart and reconnecting to the adapter WLAN:

| Page | Address |
|---|---|
| Diagnostics + tuning | [http://192.168.1.101/diag.html](http://192.168.1.101/diag.html) |
| Firmware updater | [http://192.168.1.101/ota.html](http://192.168.1.101/ota.html) |
| Bench root console | [http://192.168.1.101/terminal.html](http://192.168.1.101/terminal.html) |
| Raw startup API | [http://192.168.1.101/cgi-bin/tuning.cgi](http://192.168.1.101/cgi-bin/tuning.cgi) |

The dashboard should report the bench version **0.4.1**. The OEM version in the original settings API intentionally remains unchanged.

For subsequent updates, choose a compatible local `.img` on the OTA page. The browser validates the package layout and integrity before handing it to the existing updater. The native MD5 and CRC checks detect accidental corruption, not malicious updates.

## Recommended tuning sequence

1. Establish a baseline with the original startup sequence and RCP wait, OEM audio mode 0 and delay 0.
2. While parked, enable **Parallel** Wi-Fi initialisation and reboot. Leave the RCP readiness wait unchanged.
3. Compare connection time over several cold boots. Only then experiment with the 5-second RCP wait; restore it if handshakes become unreliable.
4. Leave audio and video quality modes at known-good values while isolating startup or call issues.

The tuning page supports readback and a **Restore original startup** control for the two custom startup flags. From the console, `lydiag startup-reset` is the equivalent. Changes to startup flags take effect next boot.

## Troubleshooting & development

- [Backup and recovery](docs/recovery.md)
- [Diagnostics and fault reports](docs/diagnostics.md)
- [Security notes](SECURITY.md)
- [Changelog](CHANGELOG.md)

Run source-only tests (no firmware or connected hardware required):

```bash
./tests/run.sh
```

Repository layout:

```text
overlay/           Original diagnostics, CGI endpoints and web UI
patches/           Minimal contextual changes to three OEM scripts
tools/             Verified local build, archive packaging, backup checks
tests/             Shell, API, browser and packaging fixtures
docs/              Recovery and troubleshooting guides
.github/           CI and issue templates
```

The full build is also tested against the original package locally, but CI uses synthetic fixtures only. Contributions should not include proprietary binaries or device-specific data.

## Project status and licensing

Independent community experiment; not affiliated with Apple, Toyota, Allwinner or the adapter manufacturer. CarPlay and other product names are used only to identify compatible technology. No vendor firmware or Apple credentials are redistributed. Use is at your own risk.

A project-wide open-source license has not yet been selected. Public visibility does not itself grant redistribution rights. The original vendor firmware remains subject to its respective terms.
