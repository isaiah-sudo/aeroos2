FROM debian:trixie-slim

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    curl \
    wget \
    gnupg \
    debootstrap \
    squashfs-tools \
    xorriso \
    grub-pc-bin \
    grub-efi-amd64-bin \
    grub-common \
    grub2-common \
    mtools \
    dosfstools \
    parted \
    e2fsprogs \
    dpkg-dev \
    apt-utils \
    cmake \
    ninja-build \
    g++ \
    pkg-config \
    extra-cmake-modules \
    qt6-base-dev \
    qt6-declarative-dev \
    libkdecorations3-dev \
    kwin-dev \
    libkf6configwidgets-dev \
    libkf6coreaddons-dev \
    libkf6i18n-dev \
    libkf6windowsystem-dev \
    python3 \
    python3-pil \
    python3-numpy \
    rsync \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace
