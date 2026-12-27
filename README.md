# Luckfox Pico Ultra Bring-Up & Peripheral Integration

Clean bring-up documentation, device-tree snippets, USB-hub serial debug configuration, GitHub Releases OTA updater, and verified pin-mux reference for **Luckfox Pico Ultra** (RV1106G3, eMMC, Ubuntu 22.04.3 LTS, kernel `5.10.160 armv7l`).

## Hardware Covered
- **Displays:** `LF40-720720-ARK` (720×720 RGB666) & `LF40-480480-ARK` (480×480 RGB666)
- **Touch:** Goodix `GT911` (`I2C3M2`, `0x14`, `GPIO0_A3` IRQ, `GPIO0_A4` RST)
- **Camera:** `SC3336 3MP Camera Module (B)` (2-lane MIPI CSI, `I2C4_M2`, `0x30`)
- **USB Wi-Fi + Bluetooth:** Realtek `RTL8723DU` (`0bda:d723`) on USB-A (`J2`)
- **Debug Console (Option 2):** USB-to-UART adapter on a shared USB 2.0 hub (`/dev/ttyDEBUG`, `115200 8N1`) + `eth0` SSH — zero GPIO conflicts with RGB666/touch/camera
- **OTA Updates:** Atomic GitHub Releases updater over `eth0` (`ota/`)

## Repository Layout
- `docs/` — hardware notes, verified pin-mux spreadsheet & conflict analysis
- `dts/` — reference DTSI snippets for 720×720 and 480×480 panels + GT911 + SC3336
- `usb_uart_debug/` — udev rule & systemd unit for automatic `/dev/ttyDEBUG` login console
- `ota/` — atomic SHA256-verified GitHub Releases updater with rollback
- `omnirush/` — build-machine handoff & mutual communication bridge specification
