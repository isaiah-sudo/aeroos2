param(
    [ValidateSet("debs", "iso", "preview", "all")]
    [string]$Target = "iso"
)

$ErrorActionPreference = "Stop"
Write-Host "=== AeroOS 2 Builder ($Target) ===" -ForegroundColor Cyan

if ($Target -eq "debs" -or $Target -eq "all") {
    docker compose run --rm builder bash -c "for p in kwin-decoration-liquidglass aeroos-theme-liquidglass aeroos-liquid-shell aeroos-installer aeroos-oobe aeroos-apps; do bash /workspace/packages/`$p/build-deb.sh /workspace/dist/debs; done"
}

if ($Target -eq "iso" -or $Target -eq "all") {
    docker compose run --rm builder bash /workspace/iso/build-iso.sh
    Write-Host "ISO ready at: s:\aeroos2\dist\AeroOS-2.0-LiquidGlass-amd64.iso" -ForegroundColor Green
}

if ($Target -eq "preview") {
    docker compose run --rm preview
}
