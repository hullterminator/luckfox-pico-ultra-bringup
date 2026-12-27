<div align="center">

# Luckfox Pico Ultra — Bring-Up & Peripheral Integration

**Verified pin-mux, conflict-free USB-UART debug, RGB666 + GT911 + SC3336 integration, and atomic GitHub Releases OTA for RV1106G3.**

![Platform](https://img.shields.io/badge/SoC-Rockchip%20RV1106G3-blue?style=flat-square)
![OS](https://img.shields.io/badge/OS-Ubuntu%2022.04.3%20LTS-E95420?style=flat-square)
![Kernel](https://img.shields.io/badge/Kernel-5.10.160%20armv7l-informational?style=flat-square)
![Debug](https://img.shields.io/badge/Debug-USB--UART%20%2B%20eth0%20SSH-success?style=flat-square)
![OTA](https://img.shields.io/badge/OTA-GitHub%20Releases-181717?style=flat-square&logo=github)

</div>

---

> [!CAUTION]
> **Hardware Errata — This Specific Board (`VCCIO1` / `VDDIO1` Damaged)**
>
> The **`VCCIO1` / `VDDIO1`** IO bank (`GPIO1_A0..B3`, 3.3V domain) is **physically damaged / frozen** on this unit.
> - **Dead GPIOs:** `GPIO1_A0`, `GPIO1_A1`, `GPIO1_B0`, `GPIO1_B1`, `GPIO1_B2`, `GPIO1_B3` (stuck in hardware; ignore `DR`, `DDR`, and pull settings; 0 edges observed on logic analyzer).
> - **Non-working peripherals on `VCCIO1`:**
>   - `UART2_M1` (default `FIQtty` debug TX/RX on `GPIO1_B2` / `GPIO1_B3`)
>   - `UART3_M0` (`GPIO1_A0` / `GPIO1_A1`)
>   - `UART4_M0` (`GPIO1_B1` / `GPIO1_B0`)
>   - `I2C2_M0` (`GPIO1_A0` / `GPIO1_A1`)
>   - `PWM7_M0`, `PWM4_M0`, `PWM3_M1`, `PWM7_M1`, `SPI1_CS1_M0`
> - **Debug impact:** No early-boot / U-Boot serial console is available via GPIO without sacrificing RGB666 or TF card pins. Runtime debugging uses **Option 2** (USB-to-UART adapter on a shared USB 2.0 hub → `/dev/ttyDEBUG`) and **Ethernet (`eth0`) SSH**.

---

## System Architecture

```mermaid
flowchart LR
    subgraph Power["Power & USB Routing"]
        PWR["5V on P1.2/P1.4 or PoE"] --> ULTRA["Luckfox Pico Ultra<br/>(RV1106G3 · eMMC)"]
    end

    ULTRA -->|"RGB666 (VCCIO6)"| LCD["4-inch IPS Touch LCD<br/>LF40-720720-ARK / LF40-480480-ARK"]
    ULTRA -->|"I2C3M2 (0x14) + GPIO0_A3/A4"| TP["Goodix GT911 Touch"]
    ULTRA -->|"2-lane MIPI CSI + I2C4_M2 (0x30)"| CAM["SC3336 3MP Camera (B)"]
    ULTRA -->|"eth0 (100 Mbps)"| NET["SSH Debug + GitHub Releases OTA"]

    ULTRA -->|"USB-A (J2) · USB-C unplugged"| HUB["USB 2.0 Hub"]
    HUB --> WIFI["RTL8723DU Wi-Fi + BT<br/>(0bda:d723)"]
    HUB --> UART["USB-to-UART Adapter<br/>(/dev/ttyDEBUG · 115200 8N1)"]
```

---

## Hardware Matrix

| Peripheral | Interface / Pins | Status | Notes |
|---|---|---|---|
| **`LF40-720720-ARK`** (720×720) | RGB666 (`GPIO1_C0..D3`, `GPIO2_A0..B1`) | Supported ([Ubuntu & Buildroot](https://github.com/LuckfoxTECH/luckfox_pico_lvgl_example)) | `30 MHz`, requires extra 10 MB CMA (`0xA00000`). Check the [RGB Screen wiki resistor note](https://wiki.luckfox.com/Luckfox-Pico-Ultra/RGB-Screen/) and remove if soldered. |
| **`LF40-480480-ARK`** (480×480) | RGB666 (`GPIO1_C0..D3`, `GPIO2_A0..B1`) | Supported ([Ubuntu & Buildroot](https://github.com/LuckfoxTECH/luckfox_pico_lvgl_example)) | `16.5 MHz`. No resistor removal needed. Short-press **BOOT** on stock images to toggle resolution ([RGB Screen wiki](https://wiki.luckfox.com/Luckfox-Pico-Ultra/RGB-Screen/)). |
| **Goodix `GT911` Touch** | `I2C3M2` (`GPIO3_D1/D2`, `0x14`), IRQ `GPIO0_A3`, RST `GPIO0_A4` | Supported | Disabled by default — enable via [`luckfox-config`](https://wiki.luckfox.com/Luckfox-Pico-RV1106/Peripherals/Luckfox-config/) → `Compatible Devices` → `TouchScreen` (`0x14`). |
| **`SC3336 3MP Camera (B)`** | 2-lane MIPI CSI (`csi2_dphy0`), `I2C4_M2` (`GPIO3_C7/D0`, `0x30`), RST `GPIO3_C5` | Buildroot official | Ribbon metal contacts face the RV1106 chip ([CSI Camera wiki](https://wiki.luckfox.com/Luckfox-Pico-Ultra/CSI-Camera/), [SC3336 wiki](https://wiki.luckfox.com/SC3336-3MP-Camera/), [Waveshare wiki](https://www.waveshare.com/wiki/SC3336_3MP_Camera_(B)), [interface PDF](https://wiki.luckfox.com/assets/files/SC3336-3MP-Camera-B-c02809bc24b8ac9e6b7a4c0b935c9d9e.pdf)). |
| **RTL8723DU Wi-Fi + BT** | USB-A (`J2`), `0bda:d723` | Out-of-tree driver | Needs [`8723du.ko`](https://github.com/lwfinger/rtl8723du), `bluetooth.ko`, `btrtl.ko`, `btusb.ko` + [`rtl8723d_fw.bin`](https://gitlab.com/kernel-firmware/linux-firmware/-/blob/main/rtl_bt/rtl8723d_fw.bin). |
| **USB-UART Debug Console** | USB-A Hub → `/dev/ttyDEBUG` (`115200 8N1`) | Zero conflicts | Needs `usbserial.ko` + `cp210x.ko` (optional `ftdi_sio.ko`, `ch341.ko`). |
| **Ethernet (`eth0`)** | Onboard RJ45 (100 Mbps) | Active | Primary SSH debug + GitHub Releases OTA channel. |
| **Analog Inputs (2×)** | `GPIO4_C0` (`SARADC_IN0`), `GPIO4_C1` (`SARADC_IN1`) | Free | **1.8V max**, no hardware UART mux. |

> [!TIP]
> **Why Option 2 (USB-A Hub Serial)?**
> Every header UART on `P1`/`P2` is either on the dead **`VCCIO1`** bank (`UART2_M1`, `UART3_M0`, `UART4_M0`) or shared with **RGB666** (`UART3_M1` = `DEN`/`HSYNC`, `UART5_M1` = `CLK`/`VSYNC`, `UART4_M1` = `D2`/`D3`, `UART1_M1` = `D12`/`D13`, `UART0_M1` = `D16`/`D17`). Moving the debug UART onto a USB hub keeps every single peripheral working simultaneously.

---

## Repository Structure

```text
luckfox-pico-ultra-bringup/
├── docs/
│   ├── DEBUG_AND_PINMUX_PLAN.md              # Full conflict matrix & bring-up checklist
│   ├── HARDWARE_NOTES.md                     # Timings, IQ file, vermagic, driver summary
│   └── Luckfox_Pico_Ultra_Pin_Mux_Verified.xlsx
├── dts/
│   ├── dts_720x720_gt911_sc3336.dtsi         # LF40-720720-ARK + GT911 + SC3336 snippet
│   └── dts_480x480_gt911_sc3336.dtsi         # LF40-480480-ARK + GT911 + SC3336 snippet
├── usb_uart_debug/
│   ├── USB_UART_DEBUG_PLAN.md                # Option 2 hardware & kernel module plan
│   ├── 99-luckfox-usb-debug.rules            # udev rule for /dev/ttyDEBUG symlink
│   └── luckfox-usb-debug@.service            # systemd agetty unit (115200 8N1)
├── ota/
│   ├── luckfox-ota-update.sh                 # Atomic GitHub Releases updater + rollback
│   ├── luckfox-ota.service                   # systemd oneshot unit
│   ├── luckfox-ota.timer                     # Periodic check (boot + every 6h)
│   └── luckfox-ota.env.example               # Config template (/etc/luckfox-ota.env)
├── omnirush/
│   ├── OMNIRUSH_HANDOFF.md                   # Complete build-machine handoff
│   └── BRIDGE_SPEC.md                        # Structured status/inbox bridge spec
└── resources/
    ├── README.md                             # Index of collected reference files
    ├── pdfs/                                 # Schematic, RV1106 datasheet V2.2, SC3336 PDF
    ├── screenshots/                          # RGB HSYNC contention photo & Saleae MCP config
    └── firmware/rtl8723d_fw.bin              # RTL8723D Bluetooth firmware (55 KB)
```

---

## Quick Start

### 1. Disable the Old `UART3_M1` Workaround (Before Attaching RGB LCD)
```bash
sudo systemctl disable luckfox-uart3.service
sudo reboot
```
Disconnect any USB-UART jumpers from `P1.13` / `P1.15` so RGB `DEN` and `HSYNC` stay clean.

### 2. Enable `GT911` Touch
```bash
sudo luckfox-config
# Compatible Devices -> TouchScreen -> enable -> address 0x14 -> reboot
i2cdetect -y 3   # 0x14 should report UU
```

### 3. Install USB-UART Debug Console (`/dev/ttyDEBUG`)
```bash
sudo cp usb_uart_debug/99-luckfox-usb-debug.rules /etc/udev/rules.d/
sudo cp usb_uart_debug/luckfox-usb-debug@.service /etc/systemd/system/
sudo udevadm control --reload-rules && sudo systemctl daemon-reload
```

### 4. Install GitHub Releases OTA Updater (`eth0`)
```bash
sudo cp ota/luckfox-ota-update.sh /usr/local/sbin/
sudo chmod +x /usr/local/sbin/luckfox-ota-update.sh
sudo cp ota/luckfox-ota.service ota/luckfox-ota.timer /etc/systemd/system/
sudo cp ota/luckfox-ota.env.example /etc/luckfox-ota.env
sudo chmod 600 /etc/luckfox-ota.env
# Edit /etc/luckfox-ota.env with GITHUB_REPO and ASSET_NAME, then:
sudo systemctl daemon-reload && sudo systemctl enable --now luckfox-ota.timer
```
Updates verify **`SHA256SUMS`** before unpacking, flip `/opt/luckfox-app/current` atomically, and **automatically roll back** if the service fails to restart.

---

## Verification Sources
- **Schematic:** [Luckfox Pico Ultra W Schematic (`Luckfox-Pico-Ultra-W.pdf`)](https://github.com/LuckfoxTECH/Luckfox-Pico-docs/raw/main/Hardware/Schematic/Luckfox-Pico-Ultra-W.pdf) (also linked by Waveshare)
- **SoC Datasheet:** [Rockchip RV1106 Datasheet V2.2](https://github.com/LuckfoxTECH/Luckfox-Pico-docs/raw/main/Docs/datasheets/Rockchip_RV1106_Datasheet_V2.2-20260602.pdf) (`GPIO` mux & voltage bank table)
- **Official SDK & DTSI:** [`LuckfoxTECH/luckfox-pico`](https://github.com/LuckfoxTECH/luckfox-pico) · [`rv1106-luckfox-pico-ultra-ipc.dtsi`](https://github.com/LuckfoxTECH/luckfox-pico/blob/main/sysdrv/source/kernel/arch/arm/boot/dts/rv1106-luckfox-pico-ultra-ipc.dtsi) (kernel `5.10.160`)
- **Displays & Touch:** [Luckfox Pico Ultra RGB Screen Wiki](https://wiki.luckfox.com/Luckfox-Pico-Ultra/RGB-Screen/) · [`luckfox_pico_lvgl_example`](https://github.com/LuckfoxTECH/luckfox_pico_lvgl_example) · [`luckfox-config` Wiki](https://wiki.luckfox.com/Luckfox-Pico-RV1106/Peripherals/Luckfox-config/)
- **Camera:** [Luckfox Ultra CSI Camera Wiki](https://wiki.luckfox.com/Luckfox-Pico-Ultra/CSI-Camera/) · [SC3336 3MP Camera (B) Wiki](https://wiki.luckfox.com/SC3336-3MP-Camera/) · [Waveshare SC3336 Wiki](https://www.waveshare.com/wiki/SC3336_3MP_Camera_(B)) · [`luckfox_pico_rkmpi_example`](https://github.com/LuckfoxTECH/luckfox_pico_rkmpi_example)
- **System Images & Downloads:** [Official Luckfox Downloads](https://wiki.luckfox.com/Luckfox-Pico-RV1106/Downloads/) · [Google Drive Images Folder](https://drive.google.com/drive/folders/1u_NjMInOKLcOb9zYSmoMiDgt_rQ0EnKV?usp=drive_link)
- **Live Hardware Verification:** `VCCIO1` failure confirmed on this unit via `/dev/mem` & Saleae Logic 2
