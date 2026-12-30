$ErrorActionPreference = 'Stop'
$entry = Join-Path $PSScriptRoot 'install.py'
if (Get-Command python -ErrorAction SilentlyContinue) {
    & python -X utf8 $entry @args
} elseif (Get-Command py -ErrorAction SilentlyContinue) {
    & py -3 -X utf8 $entry @args
} else {
    throw 'Install Python 3.10+ first.'
}
exit $LASTEXITCODE
