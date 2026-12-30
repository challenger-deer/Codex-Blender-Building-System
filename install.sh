#!/bin/sh
set -eu
cd_here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
exec "${PYTHON:-python3}" -X utf8 "$cd_here/install.py" "$@"
