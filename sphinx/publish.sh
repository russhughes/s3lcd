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

# Only the repository snapshot owns the generated files in docs/.
options=(--exclude='.buildinfo')
if [[ $destination == "$PWD/docs" ]]; then
    touch "$stage/.nojekyll"
    # Restrict stale file removal to Sphinx output. Keep original artwork,
    # screenshots and any other unrelated files at the repository destination.
    options+=(--delete-after --include='/_static/' --include='/_images/'
        --include='/_downloads/' --include='/_sources/' --include='/*.html'
        --include='/searchindex.js' --include='/objects.inv'
        --include='/.nojekyll' --exclude='/*')
fi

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
"${prefix[@]}" rsync -rcp --chmod=D755,F644 "${options[@]}" -- "$stage/" "$destination/"
printf 'Published s3lcd documentation to %s\n' "$destination"
