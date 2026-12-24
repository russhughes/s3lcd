#!/usr/bin/env bash
# Build a clean copy of the s3lcd API reference before updating the web root.
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
destination=${1:-/var/www/html/s3lcd}
if (( $# > 1 )) || [[ $destination != /* || $destination == / ]]; then
    echo "Usage: $0 [/absolute/path/to/s3lcd]" >&2
    exit 2
fi

mkdir -p NOTES
export TMPDIR="$PWD/NOTES" PYTHONDONTWRITEBYTECODE=1
if [[ -z ${PYTHON:-} && -x NOTES/sphinx-env/bin/python ]]; then
    export PYTHON="$PWD/NOTES/sphinx-env/bin/python"
fi
stage=$(mktemp -d "$TMPDIR/publish.XXXXXXXX")
trap 'rm -rf -- "$stage"' EXIT

make -C sphinx html HTMLDIR="$stage"
test -s "$stage/index.html"

# Only elevate the final copy to the default web directory.
prefix=()
if [[ $destination == /var/www/html/s3lcd ]]; then
    parent=$destination
    if [[ ! -d $parent ]]; then
        parent=/var/www/html
    fi
    if [[ ! -w $parent ]]; then
        prefix=(sudo)
    fi
fi
"${prefix[@]}" rsync -rtp --chmod=D755,F644 --exclude='.buildinfo' -- "$stage/" "$destination/"
printf 'Published s3lcd documentation to %s\n' "$destination"
