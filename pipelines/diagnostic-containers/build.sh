#!/usr/bin/env bash
# Build the diagnostic image of one Resolve edition.
#   build.sh studio|free INSTALLER_DIR MAKERESOLVEDEB.sh
# INSTALLER_DIR holds one vendor zip (DaVinci_Resolve_[Studio_]<version>_Linux.zip); the .deb files are made
# there, inside a throwaway container, so nothing is installed on the host. Image: resolve-diag-<edition>:<version>.
# Studio only: INSTALLER_DIR/extras holds the Extras packages Resolve requires at start, one folder each, as
# found in /opt/resolve/Extras of an install that has downloaded them (the container has no network to do it).
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
edition="${1:?usage: build.sh studio|free INSTALLER_DIR MAKERESOLVEDEB.sh}"
dir="$(cd "${2:?installer folder}" && pwd)"
maker="$(realpath "${3:?path to makeresolvedeb_*.sh}")"
case "$edition" in
    studio) pattern='DaVinci_Resolve_Studio_*_Linux.zip' ;;
    free) pattern='DaVinci_Resolve_[0-9]*_Linux.zip' ;;
    *) echo "edition must be studio or free" >&2; exit 2 ;;
esac
mapfile -t zips < <(find "$dir" -maxdepth 1 -name "$pattern")
[[ ${#zips[@]} -eq 1 ]] || { echo "expected exactly one $pattern in $dir, found ${#zips[@]}" >&2; exit 2; }
zip="$(basename "${zips[0]}")"
version="${zip%_Linux.zip}"; version="${version##*_}"

if ! compgen -G "$dir/debs/*.deb" >/dev/null; then
    cp "$maker" "$dir/makeresolvedeb.sh"
    docker run --rm --init --label "resolve-update=${RESOLVE_DIAG_LABEL:-0}" -v "$dir:/work" -w /work -e UID_GID="$(id -u):$(id -g)" debian:trixie-slim bash -euc '
        apt-get update -qq
        DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends fakeroot dpkg-dev xorriso unzip file >/dev/null
        trap "chown -R $UID_GID /work" EXIT
        unzip -o -q '"'$zip'"'
        DPKG_DEB_COMPRESSOR_TYPE=zstd DPKG_DEB_COMPRESSOR_LEVEL=1 bash makeresolvedeb.sh DaVinci_Resolve_*_Linux.run
        mkdir -p debs && mv ./*.deb debs/
        rm -f DaVinci_Resolve_*_Linux.run'
fi

ctx="$dir/ctx"
rm -rf "$ctx"; mkdir -p "$ctx/repo/pipelines"
cp -r "$here/../mcp-benchmark" "$here/../regression" "$ctx/repo/pipelines/"
cp -r "$here/container" "$ctx/repo/pipelines/diagnostic"
cp "$here/Dockerfile" "$ctx/"
cp -al "$dir/debs" "$ctx/debs"
mkdir -p "$ctx/extras"
if [[ -d "$dir/extras" ]]; then cp -r "$dir/extras/." "$ctx/extras/"; fi
if [[ "$edition" == studio && -z "$(ls -A "$ctx/extras")" ]]; then
    echo "warning: no $dir/extras: resolve -nogui will exit at start in this image" >&2
fi
# RESOLVE_DIAG_CANDIDATE=<tag>: build under that tag only, so an untested image never becomes "latest"
if [[ -n "${RESOLVE_DIAG_CANDIDATE:-}" ]]; then
    tags=(-t "resolve-diag-$edition:$RESOLVE_DIAG_CANDIDATE")
else
    tags=(-t "resolve-diag-$edition:$version" -t "resolve-diag-$edition:latest")
fi
DOCKER_BUILDKIT=1 docker build "${tags[@]}" "$ctx"
rm -rf "$ctx"
