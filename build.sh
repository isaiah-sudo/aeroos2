#!/usr/bin/env bash
set -euo pipefail
TARGET="${1:-iso}"
case "$TARGET" in
    debs)
        docker compose run --rm builder bash -c 'for p in kwin-decoration-liquidglass aeroos-theme-liquidglass aeroos-liquid-shell aeroos-installer aeroos-oobe aeroos-apps; do bash /workspace/packages/$p/build-deb.sh /workspace/dist/debs; done'
        ;;
    iso)
        docker compose run --rm builder bash /workspace/iso/build-iso.sh
        ;;
    preview)
        docker compose run --rm preview
        ;;
    *)
        echo "Usage: $0 [debs|iso|preview]"
        exit 1
        ;;
esac
