$ErrorActionPreference = 'Stop'
$userHome = if ($env:OS -eq 'Windows_NT') { $env:USERPROFILE } else { $HOME }
$root = Join-Path $userHome '.local/share/github-download-directory'
$envDir = Join-Path $root '.venv'
$python = Join-Path $envDir 'Scripts/python.exe'
if (-not $IsWindows -and $PSVersionTable.PSEdition -eq 'Core') {
    $python = Join-Path $envDir 'bin/python'
}
if (-not (Test-Path -LiteralPath $python)) {
    if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
        throw 'Installa uv da https://docs.astral.sh/uv/ e riprova.'
    }
    & uv venv --python '>=3.10' $envDir
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
}
& $python (Join-Path $PSScriptRoot 'install.py') --shell powershell --profile $PROFILE @args
exit $LASTEXITCODE
