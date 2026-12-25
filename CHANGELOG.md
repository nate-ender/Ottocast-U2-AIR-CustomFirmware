# Changelog

## 0.4.1
- Public project named for the confirmed retail hardware, Ottocast U2-AIR; internal LY1501 identifiers retained for compatibility.
- Fixed terminal and tuning failures caused by unexpected CGI peer address formats.
- Direct CGI paths for terminal and tuning.
- Keyless bench administration; peer data is diagnostic only.
- OTA package accepted and tested on the target hardware.

## 0.4
- Added local OTA management with package-format / integrity validation and status polling.
- Added keyless one-command root console and removed project-specific access keys.
- Preserved OEM update, CarPlay and Wi-Fi binaries.

## 0.3 / 0.3.1
- Startup sequence/readiness tuning with readback; improved old BusyBox CGI response compatibility.
- Exposed existing OEM audio/wireless settings.

## 0.2 / 0.2.1
- Call-related numeric diagnostics and early mobile console experiments.
- Preserved known defaults.

## 0.1
- Boot milestones, UART debugging and lightweight read-only web diagnostics.
