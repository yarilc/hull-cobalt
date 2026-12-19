#!/usr/bin/env bash
# Run inside the built image as a non-root user with a read-only root.
set -Eeuo pipefail
[[ $(id -u) != 0 ]]
for tool in agy bash git python3 bwrap podman rg nano curl jq \
    openssl tar gzip bzip2 zip unzip \
    file ps find patch diff awk xz sed grep less sha512sum; do
    command -v "$tool" >/dev/null
done
# OpenSpec comes from the operator toolchain library, not from the image.
for absent in openspec dbus-daemon dbus-run-session gnome-keyring-daemon secret-tool; do
    if command -v "$absent" >/dev/null; then printf 'unexpected tool: %s\n' "$absent" >&2; exit 1; fi
done
[[ -f /opt/hull-egress/relay.py && -f /opt/hull-egress/mux.py && ! -e /opt/hull-egress/guard ]]
agy --version
agy --help >/dev/null
file /usr/local/bin/agy
linking=$(ldd /usr/local/bin/agy 2>&1) || {
    [[ "$linking" == *'not a dynamic executable'* || "$linking" == *'statically linked'* ]]
}
[[ "$linking" != *'not found'* ]]
printf '%s\n' "$linking"
getconf GNU_LIBC_VERSION
[[ "$AGY_CLI_DISABLE_AUTO_UPDATE" == true ]]
[[ -w "$HOME" && -w /tmp && ! -w /usr ]]
root_options=$(findmnt --noheadings --output OPTIONS --target /)
grep -Eq '(^|,)ro(,|$)' <<< "$root_options"
touch /tmp/antigravity-image-smoke
printf 'Image smoke checks passed.\n'
