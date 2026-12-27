# Omnirush Handoff: Luckfox Pico Ultra Build & Peripheral Plan

This document is a complete, self-contained handoff so **Omnirush** on the Ubuntu build machine (`192.168.1.46`) can execute the remaining setup, cross-compilation, and packaging tasks.

---

## 1. Target Board Facts (Verified on Hardware)
- **Board:** Luckfox Pico Ultra (RV1106G3, eMMC, non-W — no onboard Wi-Fi/BT)
- **OS:** Ubuntu 22.04.3 LTS
- **Kernel:** `Linux luckfox 5.10.160 #8 Thu Mar 13 21:14:48 CST 2025 armv7l`
- **Module vermagic (MUST match):** `5.10.160 mod_unload ARMv7 thumb2 p2v8 `
- **Hardware Fault:** Entire **`VCCIO1`** IO bank (`GPIO1_A0..B3`) is dead/frozen on this chip.
  - Therefore `UART2_M1` (default `FIQtty`), `UART3_M0`, and `UART4_M0` are **DEAD**.
- **USB Switch (`U10`):** Wired to USB-C `VBUS`. USB-A port (`J2`) is active **only when USB-C is unplugged** and the board is powered externally (5V on `P1.2`/`P1.4` or PoE).

---

## 2. Chosen Peripheral & Debug Architecture (Zero GPIO Conflicts)
- **Display (one at a time):**
  - `LF40-720720-ARK` (720×720 RGB666, `30 MHz`, requires extra 10 MB CMA `0xA00000`; check wiki resistor note and remove if soldered)
  - `LF40-480480-ARK` (480×480 RGB666, `16.5 MHz`)
  - Both use `GPIO1_C0..D3` + `GPIO2_A0..B1` (`VCCIO6`). **Keep `luckfox-uart3.service` disabled** so `GPIO1_D0` (`DEN`) and `GPIO1_D1` (`HSYNC`) are never hijacked.
- **Touch (both panels):** Goodix **`GT911`** on **`I2C3M2`** (`GPIO3_D1`/`D2`, address `0x14`), IRQ `GPIO0_A3`, RST `GPIO0_A4`.
  - Enable via `luckfox-config` → `Compatible Devices` → `TouchScreen` → `0x14` → reboot.
- **Camera:** **`SC3336 3MP Camera Module (B)`** on 2-lane **MIPI CSI (`csi2_dphy0`)**, **`I2C4_M2`** (`GPIO3_C7`/`D0`, `0x30`), `MCLK` `GPIO3_C4`, RST `GPIO3_C5`.
  - IQ files in SDK: `sc3336_CMK-OT2119-PC1_30IRC-F16.{json,bin}` + `CAC_sc3336_CMK-OT2119-PC1_30IRC-F16`.
  - **Note:** Official Luckfox Ultra CSI Camera wiki states Buildroot only for official `rkipc`/`rkaiq` pipeline; Ubuntu is not officially supported for that stack.
- **Debug Console (Chosen Option 2):** Small **USB 2.0 hub** on **USB-A (`J2`)** holding:
  1. **RTL8723DU** USB Wi-Fi + Bluetooth adapter (`0bda:d723`)
  2. **USB-to-UART adapter** (CP210x `10c4:ea60`, FT232 `0403:6001`, or CH340 `1a86:7523`) → `/dev/ttyDEBUG` at `115200 8N1`
- **Primary Network & OTA:** Built-in **Ethernet (`eth0`)** — SSH debug + GitHub Releases OTA updater.
- **Unused 1.8V pins:** `GPIO4_C0` (`SARADC_IN0`) and `GPIO4_C1` (`SARADC_IN1` / `PWM1_M1`) — 1.8V max, **no UART mux**.

---

## 3. Existing Build Workspace (`~/luckfox_build/` on `192.168.1.46`)
- `repos/luckfox-pico-main/` — full official Luckfox Pico SDK (kernel `5.10.160`, `sysdrv`, `media`, bundled toolchain `tools/linux/toolchain/arm-rockchip830-linux-uclibcgnueabihf`)
- `repos/luckfox_pico_lvgl_example-*` — LVGL 8.3 UI demo (Ubuntu & Buildroot supported; Ubuntu currently supports `PAD` and `GIF`)
- `repos/luckfox_pico_rkmpi_example-*` — 5 SC3336 RKMPI/RTSP/OpenCV/RKNN demos
- `repos/luckfox_pico_86panel_ui_demo.tar.gz` — related 86-panel UI demo
- `drivers/rtl8723du-*` — `lwfinger/rtl8723du` source
- `firmware/rtl8723d_fw.bin` — RTL8723D Bluetooth firmware
- `dts/rv1106-luckfox-pico-ultra-ipc.dtsi` — official Pico Ultra DTSI
- `docs/` — `Luckfox-Pico-Ultra-W.pdf`, `Rockchip_RV1106_Datasheet_V2.2.pdf`, `SC3336-3MP-Camera-B.pdf`, `Luckfox_Pico_Ultra_Pin_Mux_Verified.xlsx`, `HARDWARE_NOTES.md`
- `plan/` — `DEBUG_AND_PINMUX_PLAN.md`, `dts_720x720_gt911_sc3336.dtsi`, `dts_480x480_gt911_sc3336.dtsi`, `ota/` (`luckfox-ota-update.sh`, `luckfox-ota.service`, `luckfox-ota.timer`, `luckfox-ota.env.example`)
- `prebuilt/luckfox_lvgl_demo` — prebuilt LVGL demo binary
- `tools/upgrade_tool_v2.17.zip` — Linux x86_64 flashing tool

*(Note: `plan/usb_uart_debug/` files — `USB_UART_DEBUG_PLAN.md`, `99-luckfox-usb-debug.rules`, `luckfox-usb-debug@.service` — need to be uploaded once SSH reconnects or copied from Windows scratch.)*

---

## 4. Omnirush Build & Compilation Tasks

### Task A — Install Host Build Dependencies
`git`, `make`, and `gcc` were missing on `192.168.1.46`. Install:
```bash
sudo apt update
sudo apt install -y git make gcc g++ bc bison flex libssl-dev libncurses-dev \
  cmake python3 device-tree-compiler gcc-arm-linux-gnueabihf g++-arm-linux-gnueabihf \
  libc6-i386 lib32stdc++6 lib32z1
```

### Task B — Prepare Kernel `5.10.160` Tree for Module Compilation
```bash
export SDK=~/luckfox_build/repos/luckfox-pico-main
export KDIR="$SDK/sysdrv/source/kernel"
export CROSS_COMPILE="$SDK/tools/linux/toolchain/arm-rockchip830-linux-uclibcgnueabihf/bin/arm-rockchip830-linux-uclibcgnueabihf-"
export ARCH=arm

cd "$KDIR"
make luckfox_rv1106_linux_defconfig
```
Enable as modules (`=m`) in `.config` (via `scripts/config` + `make olddefconfig`):
- **Bluetooth:** `CONFIG_BT=m`, `CONFIG_BT_BREDR=y`, `CONFIG_BT_HS=y`, `CONFIG_BT_LE=y`, `CONFIG_BT_HCIUART=m`, `CONFIG_BT_HCIBTUSB=m`, `CONFIG_BT_HCIBTUSB_RTL=y`, `CONFIG_BT_RTL=m`
- **USB-to-UART Debug (Option 2):** `CONFIG_USB_SERIAL=m`, `CONFIG_USB_SERIAL_CP210X=m`, `CONFIG_USB_SERIAL_FTDI_SIO=m`, `CONFIG_USB_SERIAL_CH341=m`
- **Wi-Fi prerequisites:** verify `CONFIG_CFG80211` / `CONFIG_MAC80211` match the running board (board already has `cfg80211.ko` and `mac80211.ko` in `/oem/usr/ko/`).

Then prepare and build the in-tree modules:
```bash
make -j$(nproc) olddefconfig
make -j$(nproc) modules_prepare
make -j$(nproc) M=net/bluetooth modules
make -j$(nproc) M=drivers/bluetooth modules
make -j$(nproc) M=drivers/usb/serial modules
```

### Task C — Cross-Compile Out-of-Tree `8723du.ko`
```bash
cd ~/luckfox_build/drivers/rtl8723du-*
make -j$(nproc) ARCH=arm CROSS_COMPILE="$CROSS_COMPILE" KSRC="$KDIR" modules
```

### Task D — Verify Vermagic & Stage Output Bundle
Collect all built `.ko` files + firmware + configs into `~/luckfox_build/out_modules/`:
- `8723du.ko`
- `bluetooth.ko`, `btrtl.ko`, `btusb.ko`
- `usbserial.ko`, `cp210x.ko`, `ftdi_sio.ko`, `ch341.ko`
- `rtl8723d_fw.bin`
- `plan/usb_uart_debug/` (`99-luckfox-usb-debug.rules`, `luckfox-usb-debug@.service`)
- `plan/ota/` (`luckfox-ota-update.sh`, `luckfox-ota.service`, `luckfox-ota.timer`, `luckfox-ota.env.example`)

Verify every module's `vermagic`:
```bash
modinfo ~/luckfox_build/out_modules/*.ko | grep -E 'filename|vermagic'
```
Confirm it matches `5.10.160 mod_unload ARMv7 thumb2 p2v8 ` (if `LOCALVERSION` or `+` differs, pass `LOCALVERSION=""` or check `include/generated/utsrelease.h`).

### Task E — Cross-Compile Ubuntu LVGL UI Demo (Optional)
```bash
cd ~/luckfox_build/repos/luckfox_pico_lvgl_example-*
export GLIBC_COMPILER=/usr/bin/arm-linux-gnueabihf-
mkdir -p build && cd build
cmake ..
make -j$(nproc)
make install
```
Package the resulting binary + required dynamic libs for deployment to `/opt/luckfox-app/releases/<tag>/` (compatible with the GitHub Releases OTA updater in `plan/ota/`).

---

## 5. Safety Constraints
- **Do NOT flash `/dev/mmcblk0p4`** or overwrite bootloader/DTB partitions without explicit user approval.
- **Keep `luckfox-uart3.service` disabled** when either RGB display is attached.
- **Never commit secrets or `GITHUB_TOKEN`** into repositories; configure `/etc/luckfox-ota.env` with `chmod 600` on the board only.
