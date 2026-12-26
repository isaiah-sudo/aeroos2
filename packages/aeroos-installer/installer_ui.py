#!/usr/bin/env python3
"""AeroOS 2 Windows-Style Dual-Mode OS Installer (Standard + OEM Pre-Install)."""
import json
import os
import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import Qt, QThread, pyqtSignal, QRectF
from PyQt6.QtGui import QPainter
from PyQt6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QProgressBar,
    QPushButton,
    QRadioButton,
    QStackedWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

sys.path.insert(0, "/opt/aeroos/shell")
try:
    from glass_config import load_config
    from glass_renderer import enable_x11_blur, paint_liquid_glass_rect
except Exception:
    def load_config():
        return {"tintColor": "#16223c", "glassOpacity": 0.65, "blurRadius": 28, "cornerRadius": 20, "rimIntensity": 0.72}
    def enable_x11_blur(_):
        pass
    def paint_liquid_glass_rect(*_a, **_kw):
        pass


def detect_disks():
    """Return list of (dev_path, model, size_gb) via lsblk."""
    try:
        out = subprocess.check_output(["lsblk", "-J", "-b", "-d", "-o", "NAME,MODEL,SIZE,TYPE"], text=True)
        data = json.loads(out)
        disks = []
        for d in data.get("blockdevices", []):
            if d.get("type") == "disk":
                size_gb = int(d.get("size", 0)) / (1024 ** 3)
                if size_gb >= 4.0:
                    disks.append((f"/dev/{d['name']}", (d.get("model") or "Virtual/SATA Disk").strip(), f"{size_gb:.1f} GB"))
        if disks:
            return disks
    except Exception:
        pass
    return [("/dev/sda", "Demo Virtual Disk (Dry-Run)", "64.0 GB")]


class InstallWorker(QThread):
    progress = pyqtSignal(int, str)
    log = pyqtSignal(str)
    finished_ok = pyqtSignal(bool, str)

    def __init__(self, disk: str, mode: str, username: str = "", password: str = "", hostname: str = "aeroos-pc"):
        super().__init__()
        self.disk = disk
        self.mode = mode  # "oem" or "express"
        self.username = username
        self.password = password
        self.hostname = hostname

    def run(self):
        squashfs = Path("/run/live/medium/live/filesystem.squashfs")
        if not squashfs.exists():
            # Safe simulation mode when previewed outside live ISO
            steps = [
                (15, "Creating GPT partition table & EFI System Partition..."),
                (35, "Formatting /boot/efi (FAT32) and / (ext4)..."),
                (65, "Extracting AeroOS 2 Liquid Glass system image..."),
                (82, "Configuring APT sources & hardware drivers..."),
                (92, "Installing GRUB2 UEFI + BIOS Bootloader..."),
                (100, "Arming Windows-style First-Boot Experience (OOBE)..."),
            ]
            for pct, msg in steps:
                self.progress.emit(pct, msg)
                self.log.emit(f"[SIM] {msg}")
                self.msleep(600)
            self.finished_ok.emit(True, "Simulation complete.")
            return

        try:
            self.progress.emit(10, f"Partitioning {self.disk} (GPT + EFI + Root)...")
            efi_mode = Path("/sys/firmware/efi").exists()
            cmds = [
                ["parted", "-s", self.disk, "mklabel", "gpt"],
                ["parted", "-s", self.disk, "mkpart", "ESP", "fat32", "1MiB", "513MiB"],
                ["parted", "-s", self.disk, "set", "1", "esp", "on"],
                ["parted", "-s", self.disk, "mkpart", "primary", "ext4", "513MiB", "100%"],
            ]
            for c in cmds:
                subprocess.check_call(c)

            part_prefix = f"{self.disk}p" if "nvme" in self.disk else self.disk
            esp_part, root_part = f"{part_prefix}1", f"{part_prefix}2"

            self.progress.emit(25, "Formatting filesystems...")
            subprocess.check_call(["mkfs.fat", "-F32", esp_part])
            subprocess.check_call(["mkfs.ext4", "-F", root_part])

            target = Path("/mnt/aeroos-target")
            target.mkdir(parents=True, exist_ok=True)
            subprocess.check_call(["mount", root_part, str(target)])
            (target / "boot/efi").mkdir(parents=True, exist_ok=True)
            subprocess.check_call(["mount", esp_part, str(target / "boot/efi")])

            self.progress.emit(45, "Extracting AeroOS 2 system image...")
            subprocess.check_call(["unsquashfs", "-f", "-d", str(target), str(squashfs)])

            self.progress.emit(75, "Configuring /etc/fstab & bootloader...")
            root_uuid = subprocess.check_output(["blkid", "-s", "UUID", "-o", "value", root_part], text=True).strip()
            esp_uuid = subprocess.check_output(["blkid", "-s", "UUID", "-o", "value", esp_part], text=True).strip()
            (target / "etc/fstab").write_text(
                f"UUID={root_uuid} / ext4 errors=remount-ro 0 1\nUUID={esp_uuid} /boot/efi vfat umask=0077 0 1\n",
                encoding="utf-8",
            )

            for m in ["dev", "proc", "sys"]:
                subprocess.check_call(["mount", "--bind", f"/{m}", str(target / m)])

            grub_target = "x86_64-efi" if efi_mode else "i386-pc"
            subprocess.check_call(["chroot", str(target), "grub-install", f"--target={grub_target}", self.disk])
            subprocess.check_call(["chroot", str(target), "update-grub"])

            self.progress.emit(92, "Finalizing First-Boot Experience...")
            # Disable live autologin on installed system
            lightdm_conf = target / "etc/lightdm/lightdm.conf"
            if lightdm_conf.exists():
                txt = lightdm_conf.read_text(encoding="utf-8").replace("autologin-user=live", "# autologin-user=")
                lightdm_conf.write_text(txt, encoding="utf-8")

            if self.mode == "oem":
                (target / "var/lib/aeroos").mkdir(parents=True, exist_ok=True)
                (target / "var/lib/aeroos/oobe-pending").write_text("1\n", encoding="utf-8")
            else:
                subprocess.check_call(["chroot", str(target), "useradd", "-m", "-s", "/bin/bash", "-G", "sudo,audio,video,netdev", self.username])
                p = subprocess.Popen(["chroot", str(target), "chpasswd"], stdin=subprocess.PIPE, text=True)
                p.communicate(f"{self.username}:{self.password}\n")
                (target / "etc/hostname").write_text(f"{self.hostname}\n", encoding="utf-8")

            for m in ["sys", "proc", "dev"]:
                subprocess.call(["umount", "-l", str(target / m)])
            subprocess.call(["umount", "-l", str(target / "boot/efi")])
            subprocess.call(["umount", "-l", str(target)])
            self.progress.emit(100, "Installation Complete!")
            self.finished_ok.emit(True, "AeroOS 2 has been installed successfully.")
        except Exception as exc:
            self.finished_ok.emit(False, str(exc))


class InstallerWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.cfg = load_config()
        self.setWindowTitle("Install AeroOS 2")
        self.resize(820, 560)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        self.disks = detect_disks()
        self.selected_disk = self.disks[0][0]
        self.install_mode = "oem"

        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(16)

        hdr = QLabel("❖  AeroOS 2 Setup")
        hdr.setStyleSheet("color: #ffffff; font-size: 22px; font-weight: 800; background: transparent;")
        root.addWidget(hdr)

        self.stack = QStackedWidget()
        self.stack.addWidget(self._page_welcome())
        self.stack.addWidget(self._page_disk())
        self.stack.addWidget(self._page_progress())
        self.stack.addWidget(self._page_done())
        root.addWidget(self.stack, 1)

    def _btn_style(self, primary=False):
        bg = "#3b82f6" if primary else "rgba(255,255,255,0.12)"
        return f"QPushButton {{ background: {bg}; border: 1px solid rgba(255,255,255,0.25); border-radius: 12px; color: #fff; padding: 10px 20px; font-weight: 700; }}"

    def _page_welcome(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(14)

        sub = QLabel("Choose how you want to install AeroOS 2 (Debian 13 + Liquid Glass):")
        sub.setStyleSheet("color: #e2e8f0; font-size: 14px; background: transparent;")
        lay.addWidget(sub)

        self.grp_mode = QButtonGroup(w)
        rb_oem = QRadioButton("Windows-Style OEM / Standard Install (Recommended)\nInstall OS now and let the user personalize & set up their account on first boot (OOBE).")
        rb_oem.setChecked(True)
        rb_exp = QRadioButton("Express Personal Install\nCreate your user account right now during installation.")
        for rb in (rb_oem, rb_exp):
            rb.setStyleSheet("color: #f8fafc; font-size: 13px; font-weight: 600; padding: 10px; background: rgba(255,255,255,0.08); border-radius: 12px;")
            self.grp_mode.addButton(rb)
            lay.addWidget(rb)

        self.user_box = QWidget()
        ul = QHBoxLayout(self.user_box)
        self.in_user = QLineEdit("aero")
        self.in_user.setPlaceholderText("Username")
        self.in_pass = QLineEdit()
        self.in_pass.setEchoMode(QLineEdit.EchoMode.Password)
        self.in_pass.setPlaceholderText("Password")
        for e in (self.in_user, self.in_pass):
            e.setStyleSheet("background: rgba(255,255,255,0.12); border: 1px solid rgba(255,255,255,0.25); border-radius: 10px; color: #fff; padding: 8px;")
            ul.addWidget(e)
        self.user_box.setVisible(False)
        lay.addWidget(self.user_box)

        rb_oem.toggled.connect(lambda c: (setattr(self, "install_mode", "oem" if c else "express"), self.user_box.setVisible(not c)))

        lay.addStretch()
        nxt = QPushButton("Next  →")
        nxt.setStyleSheet(self._btn_style(True))
        nxt.clicked.connect(lambda: self.stack.setCurrentIndex(1))
        lay.addWidget(nxt, alignment=Qt.AlignmentFlag.AlignRight)
        return w

    def _page_disk(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(12)
        lbl = QLabel("Select Target Disk:")
        lbl.setStyleSheet("color: #ffffff; font-size: 16px; font-weight: 700; background: transparent;")
        lay.addWidget(lbl)

        self.grp_disk = QButtonGroup(w)
        for idx, (dev, model, size) in enumerate(self.disks):
            rb = QRadioButton(f"{dev}  —  {model}  ({size})")
            rb.setChecked(idx == 0)
            rb.setStyleSheet("color: #f8fafc; font-size: 13px; padding: 10px; background: rgba(255,255,255,0.08); border-radius: 12px;")
            rb.toggled.connect(lambda c, d=dev: setattr(self, "selected_disk", d) if c else None)
            self.grp_disk.addButton(rb)
            lay.addWidget(rb)

        lay.addStretch()
        row = QHBoxLayout()
        back = QPushButton("←  Back")
        back.setStyleSheet(self._btn_style(False))
        back.clicked.connect(lambda: self.stack.setCurrentIndex(0))
        inst = QPushButton("Install AeroOS 2 Now")
        inst.setStyleSheet(self._btn_style(True))
        inst.clicked.connect(self._start_install)
        row.addWidget(back)
        row.addStretch()
        row.addWidget(inst)
        lay.addLayout(row)
        return w

    def _page_progress(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(14)
        self.lbl_status = QLabel("Preparing installation...")
        self.lbl_status.setStyleSheet("color: #ffffff; font-size: 16px; font-weight: 700; background: transparent;")
        self.pbar = QProgressBar()
        self.pbar.setRange(0, 100)
        self.pbar.setStyleSheet("QProgressBar { background: rgba(255,255,255,0.12); border-radius: 8px; height: 14px; text-align: center; color: #fff; } QProgressBar::chunk { background: #3b82f6; border-radius: 8px; }")
        self.log_view = QTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setStyleSheet("background: rgba(0,0,0,0.35); color: #cbd5e1; border-radius: 12px; font-family: monospace; font-size: 12px;")
        lay.addWidget(self.lbl_status)
        lay.addWidget(self.pbar)
        lay.addWidget(self.log_view, 1)
        return w

    def _page_done(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(16)
        self.lbl_done = QLabel("AeroOS 2 is ready!")
        self.lbl_done.setStyleSheet("color: #ffffff; font-size: 20px; font-weight: 800; background: transparent;")
        lay.addWidget(self.lbl_done)
        lay.addStretch()
        row = QHBoxLayout()
        b_shut = QPushButton("Shut Down PC (Ready for Owner's First Boot)")
        b_shut.setStyleSheet(self._btn_style(False))
        b_shut.clicked.connect(lambda: subprocess.Popen(["systemctl", "poweroff"]))
        b_reb = QPushButton("Restart into Setup (OOBE)")
        b_reb.setStyleSheet(self._btn_style(True))
        b_reb.clicked.connect(lambda: subprocess.Popen(["systemctl", "reboot"]))
        row.addWidget(b_shut)
        row.addWidget(b_reb)
        lay.addLayout(row)
        return w

    def _start_install(self):
        self.stack.setCurrentIndex(2)
        self.worker = InstallWorker(self.selected_disk, self.install_mode, self.in_user.text(), self.in_pass.text())
        self.worker.progress.connect(lambda p, m: (self.pbar.setValue(p), self.lbl_status.setText(m)))
        self.worker.log.connect(self.log_view.append)
        self.worker.finished_ok.connect(self._on_done)
        self.worker.start()

    def _on_done(self, ok: bool, msg: str):
        self.lbl_done.setText("AeroOS 2 Installed Successfully!" if ok else f"Install Error: {msg}")
        self.stack.setCurrentIndex(3)

    def showEvent(self, event):
        enable_x11_blur(int(self.winId()))
        super().showEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        screen = QApplication.primaryScreen().geometry()
        paint_liquid_glass_rect(p, QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), self.cfg, screen_geo=screen, global_pos=self.pos(), radius=20, opacity_override=0.80)


def main():
    app = QApplication(sys.argv)
    w = InstallerWindow()
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
