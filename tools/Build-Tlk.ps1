[CmdletBinding()]
param()

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
Import-Module (Join-Path $PSScriptRoot 'SrnHaks.Common.psm1') -Force

$configuration = Get-SrnConfiguration
$source = Resolve-SrnRepositoryPath -Path $configuration.TlkSource
$output = Resolve-SrnRepositoryPath -Path $configuration.TlkPath
if (-not (Test-Path -LiteralPath $source -PathType Leaf)) { throw "Missing canonical TLK source: $source" }

$outputDirectory = Split-Path -Parent $output
New-Item -ItemType Directory -Force -Path $outputDirectory | Out-Null
$tool = Get-SrnTool -Name tlk

# Built and read back in a folder of its own, then renamed over the old table, as Build-Haks.ps1 does with a pack: the
# old file may be a hard link to an archive, and nwn_tlk writes into the file it is given.
$building = Join-Path $outputDirectory ".building-$(Split-Path -Leaf $output)"
$built = Join-Path $building (Split-Path -Leaf $output)
if (Test-Path -LiteralPath $building) { Remove-Item -LiteralPath $building -Recurse -Force }
New-Item -ItemType Directory -Path $building | Out-Null
try {
    & $tool -i $source -l json -o $built -k tlk
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $built -PathType Leaf)) {
        throw 'nwn_tlk failed to produce the shared TLK.'
    }
    & $tool -i $built -l tlk -o "$built.json" -k json
    if ($LASTEXITCODE -ne 0) { throw 'Failed to reopen the shared TLK.' }
    [IO.File]::Move($built, $output, $true)
}
finally { Remove-Item -LiteralPath $building -Recurse -Force }
Write-Host "Built $output"
