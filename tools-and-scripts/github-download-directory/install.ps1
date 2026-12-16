param([switch]$Automatic)

$ErrorActionPreference = 'Stop'

function Get-DirectoryToolUv {
    $existing = Get-Command uv -CommandType Application -ErrorAction SilentlyContinue |
        Select-Object -First 1
    if ($existing) { return $existing.Source }
    if ($env:OS -ne 'Windows_NT') {
        throw 'Installa uv da https://docs.astral.sh/uv/ e riprova.'
    }

    $version = '0.13.13'
    $platform = $env:PROCESSOR_ARCHITEW6432
    if (-not $platform) { $platform = $env:PROCESSOR_ARCHITECTURE }
    $arch = @{ AMD64 = 'x86_64'; ARM64 = 'aarch64'; x86 = 'i686' }[$platform]
    if (-not $arch) { throw "Architettura non supportata: $platform" }
    # Checksum degli archivi .zip pubblicati da Astral insieme alla release.
    $hash = @{
        x86_64  = 'b656d0fee47bfac6d2656743c74131b248aaadcfa7359fa0b0c05b07d8ed576a'
        aarch64 = 'c01879cbb34ff21add63abe9a3ff44ce164eebf630b559b9a0fc3776604a86b9'
        i686    = 'f8be9a4d1ed5bd928eada85dbffe75a8b4acbc080716a8f0e1f492d9e0607c39'
    }
    $exe = Join-Path $root 'uv.exe'
    if (Test-Path -LiteralPath $exe -PathType Leaf) { return $exe }
    Write-Host "Scarico uv $version per Windows ($arch)..."
    $url = "https://github.com/astral-sh/uv/releases/download/$version/uv-$arch-pc-windows-msvc.zip"
    $archive = [IO.Path]::GetTempFileName()
    $partial = Join-Path $root ([IO.Path]::GetRandomFileName())
    try {
        $ProgressPreference = 'SilentlyContinue'
        Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $archive
        $sha = [Security.Cryptography.SHA256]::Create()
        try {
            $digest = $sha.ComputeHash([IO.File]::ReadAllBytes($archive))
        } finally {
            $sha.Dispose()
        }
        if ([BitConverter]::ToString($digest).Replace('-', '') -ne $hash[$arch]) {
            throw 'Verifica SHA-256 di uv fallita. Installazione interrotta.'
        }
        [void][IO.Directory]::CreateDirectory($root)
        Add-Type -AssemblyName System.IO.Compression.FileSystem
        $zip = [IO.Compression.ZipFile]::OpenRead($archive)
        try {
            [IO.Compression.ZipFileExtensions]::ExtractToFile($zip.GetEntry('uv.exe'), $partial)
            [IO.File]::Move($partial, $exe)
        } finally {
            $zip.Dispose()
        }
    } finally {
        [IO.File]::Delete($archive)
        if ([IO.File]::Exists($partial)) { [IO.File]::Delete($partial) }
    }
    return $exe
}

$userHome = if ($env:OS -eq 'Windows_NT') { $env:USERPROFILE } else { $HOME }
$root = Join-Path $userHome '.local/share/github-download-directory'
$envDir = Join-Path $root '.venv'
$python = Join-Path $envDir 'Scripts/python.exe'
if (-not $IsWindows -and $PSVersionTable.PSEdition -eq 'Core') {
    $python = Join-Path $envDir 'bin/python'
}
if (-not (Test-Path -LiteralPath $python)) {
    $uv = Get-DirectoryToolUv
    & $uv venv --python '>=3.10' $envDir
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
}
if ($Automatic -and $args -notcontains '--variant' -and $args -notcontains '--uninstall') {
    $variant = if (Get-Command git -CommandType Application -ErrorAction SilentlyContinue) {
        'python-git'
    } else {
        'python-zip'
    }
    Write-Host "Variante selezionata: $variant"
    $args = @('--variant', $variant) + $args
}
if ($args -notcontains '--profile') {
    if (-not $PROFILE) { throw 'Profilo PowerShell non disponibile. Specifica --profile.' }
    $args = @('--profile', [string]$PROFILE) + $args
}
& $python (Join-Path $PSScriptRoot 'install.py') --shell powershell @args
exit $LASTEXITCODE
