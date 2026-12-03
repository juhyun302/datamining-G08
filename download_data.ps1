# Download the 36 GH Archive hour files used in this project.
# Existing nonempty files are kept. Compare them with data/raw_manifest.csv.
$ErrorActionPreference = 'Stop'
$rawDir = Join-Path $PSScriptRoot 'data/raw'
New-Item -ItemType Directory -Force -Path $rawDir | Out-Null
$names = @(
    0..23 | ForEach-Object { "2026-03-31-$_.json.gz" }
    0..11 | ForEach-Object { "2026-04-01-$_.json.gz" }
)
foreach ($name in $names) {
    $destination = Join-Path $rawDir $name
    if ((Test-Path -LiteralPath $destination -PathType Leaf) -and
        (Get-Item -LiteralPath $destination).Length -gt 0) {
        Write-Host "Keeping $name"
        continue
    }
    $partial = "$destination.part"
    Write-Host "Downloading $name"
    & curl.exe --fail --location --retry 3 --silent --show-error --output $partial "https://data.gharchive.org/$name"
    if ($LASTEXITCODE -ne 0) {
        throw "Download failed: $name. Incomplete data remains in $partial."
    }
    Move-Item -LiteralPath $partial -Destination $destination -Force
}
Write-Host 'Done. Compare file sizes and SHA-256 hashes with data/raw_manifest.csv.'
