# AeroOS 2 — Liquid Glass Edition

**AeroOS 2** is a modern, Windows 11-inspired desktop Linux distribution built lightly on **Debian 13 (Trixie)** with `apt` as the native package manager, featuring an authentic **iOS 26-inspired Liquid Glass** design system, custom-compiled `.deb` packages, a **Windows-style Dual-Mode OS Installer** (Standard + **OEM Pre-Install Mode**), and a **First-Boot Out-Of-Box Experience (OOBE)**.

---

## Key Features

- **Authentic Liquid Glass UI**: Dual-layer translucent frosted glass renderer (`_KDE_NET_WM_BLUR_BEHIND_REGION` for KWin 6 + live Gaussian-blurred backdrop sampling) with specular iOS 26 rim highlights.
- **Native C++20 KWin 6 Decoration (`kwin-decoration-liquidglass`)**: Custom `KDecoration3` plugin with rounded corners, translucent titlebars, and iOS pill / Windows Fluent window controls.
- **Aero Glass Studio (`aeroos-settings`)**: Live-customize Glass Material Presets (*Crystal Aurora*, *Arctic Frost*, *Deep Obsidian*, *Rose Quartz*, *Cyber Emerald*, *Golden Horizon*), Blur Radius, Opacity, Corner Curvature, Specular Rim Light, Taskbar Floating/Docked & Centered/Left alignment, and 4K procedural wallpapers.
- **Windows-Style Dual-Mode Installer (`aeroos-installer`)**:
  - **OEM / Standard Install (Recommended)**: Formats GPT/EFI/ext4, extracts the system, configures GRUB2, and arms `/var/lib/aeroos/oobe-pending`, letting you shut down or reboot into the **First-Boot OOBE** just like Windows.
  - **Express Personal Install**: Create your user account immediately during setup.
- **First-Boot OOBE (`aeroos-oobe`)**: Region, Account creation, and interactive Liquid Glass personalization on first boot.
- **Aero Store (`aeroos-store`)**: Native `apt` GUI Software Center + full Debian `apt` CLI compatibility.

---

## Quick Start (Docker Build & Test)

### 1. Build the Hybrid UEFI + BIOS ISO
On Windows (PowerShell):
```powershell
.\build.ps1 -Target iso
```
On Linux / macOS / WSL:
```bash
./build.sh iso
```
Output ISO: `dist/AeroOS-2.0-LiquidGlass-amd64.iso` (plus `.sha256`).

### 2. Build Only Custom `.deb` Packages
```powershell
.\build.ps1 -Target debs
```

### 3. Run Live Desktop Render & Screenshot Tests
```powershell
.\build.ps1 -Target preview
```
Screenshots are saved to `assets/screenshots/`.

---

## Project Structure

- `packages/kwin-decoration-liquidglass/` — C++20 Qt6 / KDecoration3 window decoration plugin
- `packages/aeroos-theme-liquidglass/` — 4K procedural wallpapers, Kvantum Qt6 theme, GTK3/4 CSS, Plymouth boot splash
- `packages/aeroos-liquid-shell/` — Desktop, Taskbar, Start Menu, Control Center, Aero Glass Studio
- `packages/aeroos-installer/` — Windows-style Dual-Mode OS Installer
- `packages/aeroos-oobe/` — First-Boot Out-Of-Box Experience
- `packages/aeroos-apps/` — Aero Store (APT GUI), Aero System Monitor, Aero Browser
- `iso/build-iso.sh` — Reproducible Debian Trixie `debootstrap` + `squashfs` + `grub-mkrescue` ISO builder

## License
MIT License — see [LICENSE](LICENSE).
