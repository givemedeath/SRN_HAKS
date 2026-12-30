[CmdletBinding()]
param(
    [string]$ChangedSince,
    [switch]$AllPacks,
    [switch]$SkipBuild
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

Import-Module (Join-Path $PSScriptRoot 'SrnHaks.Common.psm1') -Force

$repoRoot = Get-SrnRepositoryRoot
$configuration = Get-SrnConfiguration
$errors = [System.Collections.Generic.List[string]]::new()

function Add-ValidationError {
    param([Parameter(Mandatory)][string]$Message)
    $script:errors.Add($Message)
}

function Normalize-RelativePath {
    param([Parameter(Mandatory)][string]$Path)
    return $Path.Replace('\\', '/').TrimStart('./').TrimEnd('/')
}

function Test-GitLfsPointer {
    param([Parameter(Mandatory)][string]$Path)
    $signature = [System.Text.Encoding]::ASCII.GetBytes('version https://git-lfs.github.com/spec/v1')
    $stream = [System.IO.File]::OpenRead($Path)
    try {
        if ($stream.Length -lt $signature.Length) { return $false }
        $buffer = [byte[]]::new($signature.Length)
        if ($stream.Read($buffer, 0, $buffer.Length) -ne $buffer.Length) { return $false }
        return [System.Linq.Enumerable]::SequenceEqual($buffer, $signature)
    }
    finally { $stream.Dispose() }
}

function Get-SizeExceptions {
    $entries = @{}
    $provenanceText = Get-Content -LiteralPath (Join-Path $repoRoot 'PROVENANCE.md') -Raw
    $matches = [regex]::Matches($provenanceText, '<!--\s*srn-size-exception\s+(\{.*?\})\s*-->', 'Singleline')
    foreach ($match in $matches) {
        try {
            $entry = $match.Groups[1].Value | ConvertFrom-Json
            $path = Normalize-RelativePath ([string]$entry.path)
            if ([string]::IsNullOrWhiteSpace($path) -or [string]::IsNullOrWhiteSpace([string]$entry.reason)) {
                Add-ValidationError 'A PROVENANCE.md size exception is missing path or reason.'
                continue
            }
            if ($entries.ContainsKey($path)) { Add-ValidationError "Duplicate size exception for '$path'." }
            else { $entries[$path] = [string]$entry.reason }
        }
        catch { Add-ValidationError "Invalid PROVENANCE.md size-exception marker: $($_.Exception.Message)" }
    }
    return $entries
}

$packByName = @{}
$packByPath = @{}
$copiesByPack = @{}
foreach ($pack in @($configuration.HakList)) {
    $name = [string]$pack.Name
    $relativePath = Normalize-RelativePath ([string]$pack.Path)
    if ($name -cnotmatch '^srn_[a-z0-9_]+$' -or $name.Length -gt 16) {
        Add-ValidationError "Invalid HAK name '$name'; expected lowercase srn_* and at most 16 characters."
    }
    if ($packByName.ContainsKey($name)) { Add-ValidationError "Duplicate HAK name '$name'." }
    else { $packByName[$name] = $pack }
    if ($relativePath -ne $name) { Add-ValidationError "HAK '$name' must use the flat path './$name/'." }
    if ($packByPath.ContainsKey($relativePath)) { Add-ValidationError "Duplicate HAK path '$relativePath'." }
    else { $packByPath[$relativePath] = $pack }
    if ($pack.CompileModels -ne $false) { Add-ValidationError "HAK '$name' must set CompileModels to false." }
    # A copies list (Get-SrnHakCopies) names real files of the pack and no file the pack holds. It is read once:
    # an invalid one is said here, and the checks below go on without it.
    try { $copiesByPack[$name] = Get-SrnHakCopies -Hak $pack } catch { Add-ValidationError "Invalid copies list: $($_.Exception.Message)" }
}

$registeredNames = @($packByName.Keys)
$topLevelHakDirectories = @(Get-ChildItem -LiteralPath $repoRoot -Directory | Where-Object { $_.Name -like 'srn_*' -and $_.Name -ne 'srn_tlk' })
foreach ($directory in $topLevelHakDirectories) {
    if (-not $packByName.ContainsKey($directory.Name)) { Add-ValidationError "Unregistered top-level HAK directory '$($directory.Name)'." }
}

$sizeExceptions = Get-SizeExceptions
$resourceProviders = @{}
$provenanceText = Get-Content -LiteralPath (Join-Path $repoRoot 'PROVENANCE.md') -Raw
$softLimit = 15MB
$hardLimit = 100MB
$packLimit = 1900MB

foreach ($name in $registeredNames) {
    $pack = $packByName[$name]
    $packPath = Resolve-SrnRepositoryPath -Path ([string]$pack.Path)
    if (-not (Test-Path -LiteralPath $packPath -PathType Container)) {
        Add-ValidationError "Registered HAK directory '$name' does not exist."
        continue
    }
    if (@(Get-ChildItem -LiteralPath $packPath -Directory -Force).Count -gt 0) {
        Add-ValidationError "HAK '$name' contains subdirectories; packable directories must be flat."
    }
    $files = @(Get-ChildItem -LiteralPath $packPath -File -Force)
    # A built hak past 2 GiB loads without an error and silently loses every resource stored past 2 GiB (client probe,
    # docs/pbr/plan.md, 2026-11-28); nwn_erf refuses one anyway. Packs are kept under the 1,900 MiB envkit fills to.
    $packBytes = if ($files.Count -gt 0) { [int64](($files | Measure-Object -Property Length -Sum).Sum) } else { [int64]0 }
    if ($copiesByPack.ContainsKey($name)) {
        foreach ($held in $copiesByPack[$name].Values) {
            $heldPath = Join-Path $packPath $held
            if (Test-Path -LiteralPath $heldPath -PathType Leaf) { $packBytes += (Get-Item -LiteralPath $heldPath).Length }
        }
    }
    if ($packBytes -gt $packLimit) {
        Add-ValidationError ("HAK '$name' holds {0:N0} MiB; a pack is kept under {1:N0} MiB (a built hak past 2 GiB loses resources silently)." -f ($packBytes / 1MB), ($packLimit / 1MB))
    }
    if ($files.Count -gt 0 -and $provenanceText -cnotmatch [regex]::Escape($name)) {
        Add-ValidationError "PROVENANCE.md has no content-batch entry mentioning '$name'."
    }
    $identities = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::OrdinalIgnoreCase)
    foreach ($file in $files) {
        if ($file.Name -cne $file.Name.ToLowerInvariant()) { Add-ValidationError "Resource '$name/$($file.Name)' must be lowercase." }
        if ($file.BaseName -cnotmatch '^[a-z0-9_-]{1,16}$') { Add-ValidationError "Resource stem '$name/$($file.BaseName)' must match [a-z0-9_-]{1,16}." }
        if ([string]::IsNullOrWhiteSpace($file.Extension)) { Add-ValidationError "Resource '$name/$($file.Name)' has no extension." }
        $identity = $file.Name.ToLowerInvariant()
        if (-not $identities.Add($identity)) { Add-ValidationError "HAK '$name' has a case-insensitive duplicate resource '$identity'." }
        if (-not $resourceProviders.ContainsKey($identity)) { $resourceProviders[$identity] = [System.Collections.Generic.List[string]]::new() }
        $resourceProviders[$identity].Add($name)
        if ($file.Extension -ieq '.2da' -and $name -ne 'srn_2da') { Add-ValidationError "2DA resource '$name/$($file.Name)' must live in srn_2da." }
        $relativeFile = "$name/$($file.Name)"
        if ($file.Length -ge $hardLimit) { Add-ValidationError "Resource '$relativeFile' is at or above GitHub's 100 MiB limit." }
        elseif ($file.Length -gt $softLimit -and -not $sizeExceptions.ContainsKey($relativeFile)) {
            Add-ValidationError "Resource '$relativeFile' exceeds 15 MiB without a PROVENANCE.md exception."
        }
        if ($file.Length -lt 1024 -and (Test-GitLfsPointer -Path $file.FullName)) {
            Add-ValidationError "Git LFS pointer detected at '$relativeFile'; this repository does not use LFS."
        }
        if ($file.Extension -ieq '.set') {
            $setLineNumber = 0
            foreach ($setLine in [System.IO.File]::ReadLines($file.FullName)) {
                $setLineNumber++
                if ($setLine -match '^(Interior|HasHeightTransition|Grass|MainLight1|MainLight2|SourceLight1|SourceLight2|AnimLoop1|AnimLoop2|AnimLoop3)=(-?\d+)$' -and $Matches[2] -notin @('0', '1')) {
                    Add-ValidationError "SET boolean field '$($Matches[1])' must be 0 or 1 at '$relativeFile`:$setLineNumber'; found '$($Matches[2])'."
                }
                # A tile model (and its walkmesh, which has its name) is named in 15 characters at most (tilekit.TILE_MODEL): the Toolset
                # (v89.8193.37), saving an edited area, turned every tile whose model's name was a full 16 characters into another tile
                # (the Motorpool Garage's ek_gr_garage_t00 and on, each saved as tile 512; SRN_SPRAWLER, 2026-12-02).
                if ($setLine -match '^Model=(\S{16,})\s*$') {
                    Add-ValidationError "SET tile model '$($Matches[1])' at '$relativeFile`:$setLineNumber' is named in $($Matches[1].Length) characters; the Toolset loses a tile whose model's name is longer than 15."
                }
            }
            $setText = [System.Text.Encoding]::GetEncoding(28591).GetString([System.IO.File]::ReadAllBytes($file.FullName))
            $loneLineFeed = [regex]::Match($setText, '(?<!\r)\n')
            if ($loneLineFeed.Success) {
                $setLineNumber = $setText.Substring(0, $loneLineFeed.Index).Split("`n").Count
                Add-ValidationError "SET resource '$relativeFile`:$setLineNumber' has a lone LF; SET files must use CRLF."
            }
        }
    }
    # A copy is a resource of the built pack though the folder has no file of its name: another pack holding
    # that name is a cross-HAK duplicate all the same.
    if ($copiesByPack.ContainsKey($name)) {
        foreach ($copy in $copiesByPack[$name].Keys) {
            if (-not $identities.Add($copy)) { Add-ValidationError "HAK '$name' has a case-insensitive duplicate resource '$copy'." }
            if (-not $resourceProviders.ContainsKey($copy)) { $resourceProviders[$copy] = [System.Collections.Generic.List[string]]::new() }
            $resourceProviders[$copy].Add($name)
        }
    }
}

foreach ($exceptionPath in $sizeExceptions.Keys) {
    $absoluteExceptionPath = Join-Path $repoRoot $exceptionPath.Replace('/', [IO.Path]::DirectorySeparatorChar)
    if (-not (Test-Path -LiteralPath $absoluteExceptionPath -PathType Leaf)) {
        Add-ValidationError "Stale size exception references missing file '$exceptionPath'."
    }
}

# An overlay pack (a PBR companion, docs/pbr/plan.md) is listed above its base in every module and holds new versions of
# the base's resources: a name the two share is an expected override without an entry of its own.
$overlayBase = @{}
$overlays = if ($configuration.PSObject.Properties.Name -contains 'Overlays') { @($configuration.Overlays) } else { @() }
foreach ($overlay in $overlays) {
    if ($null -eq $overlay) { continue }
    # Each field is looked for before it is read: strict mode stops the whole check on a missing one.
    $top = if ($overlay -is [pscustomobject] -and $overlay.PSObject.Properties['Pack']) { [string]$overlay.Pack } else { '' }
    $under = if ($overlay -is [pscustomobject] -and $overlay.PSObject.Properties['Over']) { [string]$overlay.Over } else { '' }
    if (-not $packByName.ContainsKey($top) -or -not $packByName.ContainsKey($under) -or $top -eq $under) {
        Add-ValidationError "Overlay '$top' over '$under' must name two different registered packs."
    }
    elseif ($overlayBase.ContainsKey($top)) { Add-ValidationError "Overlay '$top' is declared twice." }
    else { $overlayBase[$top] = $under }
}
# An overlay covers pictures and materials only (user, 2026-11-29): any other file a companion shares with its base (a
# stray model or blueprint) would replace the original silently, so it still needs its ExpectedOverrides entry.
$overlayKinds = @('.dds', '.tga', '.plt', '.mtr', '.txi')
foreach ($resource in @($resourceProviders.Keys)) {
    if ($overlayKinds -notcontains [System.IO.Path]::GetExtension([string]$resource).ToLowerInvariant()) { continue }
    $providers = @($resourceProviders[$resource] | Sort-Object -Unique)
    $kept = @($providers | Where-Object { -not ($overlayBase.ContainsKey($_) -and $providers -contains $overlayBase[$_]) })
    if ($kept.Count -ne $providers.Count) {
        $resourceProviders[$resource] = [System.Collections.Generic.List[string]]::new()
        foreach ($provider in $kept) { $resourceProviders[$resource].Add($provider) }
    }
}

$declaredOverrides = @{}
foreach ($override in @($configuration.ExpectedOverrides)) {
    $resource = ([string]$override.Resource).ToLowerInvariant()
    $providers = @($override.Packs | ForEach-Object { [string]$_ } | Sort-Object -Unique)
    if ($resource -cnotmatch '^[a-z0-9_-]{1,16}\.[a-z0-9_]+$') { Add-ValidationError "Invalid ExpectedOverrides resource '$resource'." }
    if ($providers.Count -lt 2) { Add-ValidationError "Expected override '$resource' must name at least two packs." }
    foreach ($provider in $providers) {
        if (-not $packByName.ContainsKey($provider)) { Add-ValidationError "Expected override '$resource' references unknown pack '$provider'." }
    }
    if ($declaredOverrides.ContainsKey($resource)) { Add-ValidationError "Duplicate ExpectedOverrides entry for '$resource'." }
    else { $declaredOverrides[$resource] = $providers }
}

foreach ($resource in $resourceProviders.Keys) {
    $actualProviders = @($resourceProviders[$resource] | Sort-Object -Unique)
    if ($actualProviders.Count -le 1) { continue }
    if (-not $declaredOverrides.ContainsKey($resource)) {
        Add-ValidationError "Cross-HAK duplicate '$resource' occurs in $($actualProviders -join ', ') but is not declared as an expected override."
        continue
    }
    $declared = @($declaredOverrides[$resource] | Sort-Object -Unique)
    if (($actualProviders -join "`n") -cne ($declared -join "`n")) { Add-ValidationError "Expected override '$resource' pack list does not match its actual providers." }
}
foreach ($resource in $declaredOverrides.Keys) {
    if (-not $resourceProviders.ContainsKey($resource) -or @($resourceProviders[$resource] | Sort-Object -Unique).Count -le 1) {
        Add-ValidationError "Stale ExpectedOverrides entry '$resource' does not describe a current cross-HAK duplicate."
    }
}

try {
    $registry = Get-Content -LiteralPath (Join-Path $repoRoot 'srn_tlk/allocations.json') -Raw | ConvertFrom-Json
    $tlk = Get-Content -LiteralPath (Join-Path $repoRoot 'srn_tlk/srn.tlk.json') -Raw | ConvertFrom-Json
    $allocations = @($registry.allocations)
    $tlkEntries = @($tlk.entries)
    $nextId = [int64]$registry.nextId
    if ([int]$registry.schemaVersion -ne 1) { Add-ValidationError 'The TLK allocation registry must use schemaVersion 1.' }
    if ([int]$tlk.language -ne 0) { Add-ValidationError 'The canonical TLK source must use language 0.' }
    if ($nextId -lt 0 -or $allocations.Count -ne $nextId) { Add-ValidationError 'TLK nextId must equal the number of permanent allocation records.' }
    $keys = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::Ordinal)
    $ids = [System.Collections.Generic.HashSet[int64]]::new()
    foreach ($entry in $allocations) {
        $id = [int64]$entry.id
        $entryKeys = @([string]$entry.key)
        if ($entry.PSObject.Properties.Name -contains 'aliases') { $entryKeys += @($entry.aliases) }
        foreach ($entryKey in $entryKeys) {
            if ([string]$entryKey -cnotmatch '^[a-z0-9]+(?:[._-][a-z0-9]+)*$') {
                Add-ValidationError "TLK allocation '$($entry.key)' has invalid key or alias '$entryKey'."
            }
            if (-not $keys.Add([string]$entryKey)) { Add-ValidationError "Duplicate TLK allocation key or alias '$entryKey'." }
        }
        if (-not $ids.Add($id)) { Add-ValidationError "Duplicate TLK allocation ID '$id'." }
        if ([string]$entry.owner -notin @('shared', 'SR_NWN', 'SRN_NWN')) { Add-ValidationError "TLK allocation '$($entry.key)' has invalid owner '$($entry.owner)'." }
        if ([string]$entry.status -notin @('active', 'retired')) { Add-ValidationError "TLK allocation '$($entry.key)' has invalid status '$($entry.status)'." }
    }
    for ($id = 0; $id -lt $nextId; $id++) {
        if (-not $ids.Contains($id)) { Add-ValidationError "TLK allocation ID '$id' is missing and may not be reused." }
    }
    $tlkIds = [System.Collections.Generic.HashSet[int64]]::new()
    foreach ($entry in $tlkEntries) {
        $id = [int64]$entry.id
        if (-not $tlkIds.Add($id)) { Add-ValidationError "Duplicate canonical TLK entry ID '$id'." }
    }
    if ($tlkIds.Count -ne $ids.Count) { Add-ValidationError 'Canonical TLK entries must correspond one-to-one with allocation records, including retired IDs.' }
    foreach ($id in $ids) { if (-not $tlkIds.Contains($id)) { Add-ValidationError "Canonical TLK entry '$id' is missing." } }
}
catch { Add-ValidationError "TLK allocation validation failed: $($_.Exception.Message)" }

# Additions catalog: above the imported baseline, the placeables table's rows and each listed tileset's tiles and
# groups are exactly the catalog's, and each listed model, walkmesh and blueprint is a file of the pack named.
$additionsPath = Join-Path $repoRoot 'docs/additions/catalog.json'
try {
    $additions = Get-Content -LiteralPath $additionsPath -Raw | ConvertFrom-Json
    if ($additions.kind -cne 'srn-additions-catalog' -or $additions.schemaVersion -ne 1) { throw 'not an additions catalog (schema 1)' }
    $tableRelative = [string]$additions.baseline.placeables.table
    $gameText = [Text.Encoding]::GetEncoding(1252)  # as envkit writes the table and the set files
    $lastImported = [int]$additions.baseline.placeables.lastImportedRow
    # A model with a glow map has the whole lights-out set of docs/envkit/lights.md, and its entry says so.
    $packFolders = @(Get-ChildItem -LiteralPath $repoRoot -Directory -Filter 'srn_*' | ForEach-Object { $_.Name })
    $packFile = { param($pack, $name) Test-Path -LiteralPath (Join-Path $repoRoot (Join-Path $pack $name)) -PathType Leaf }
    $checkLights = {
        param($entry, $material, $what, [bool]$named)  # $named: the entry's model is its material; a group's tiles have its own and its parts' (<group>p<n>)
        $lights = if ($entry.PSObject.Properties['lights']) { $entry.lights } else { $null }
        if (-not $named) {
            # A group lists the lights of each lit material its tiles show: its own, and each model's placed in it.
            $listed = @(@($lights) | Where-Object { $_ } | ForEach-Object { [string]$_.lit })
            # Each part's stem is found in the pack, however many parts a group may hold (convert.MAX_PARTS).
            $partStems = @(Get-ChildItem -LiteralPath (Join-Path $repoRoot $entry.pack) -Filter "${material}p*_i.dds" -File -ErrorAction SilentlyContinue |
                ForEach-Object { $_.Name.Substring(0, $_.Name.Length - 6) } | Where-Object { $_ -cmatch "^$([regex]::Escape($material))p\d+$" })
            foreach ($stem in @($material) + $partStems) {
                if ((& $packFile $entry.pack "${stem}_i.dds") -and $listed -cnotcontains $stem) { Add-ValidationError "$what has a glow map ($($entry.pack)/${stem}_i.dds) and no lights in the additions catalog." }
            }
            foreach ($one in @(@($lights) | Where-Object { $_ })) {
                if ([string]$one.lit -cnotmatch "^$([regex]::Escape($material))(p\d+)?$") { Add-ValidationError "The lights of $what name $($one.lit), which is not a material of the group." }
                & $checkOne $entry ([string]$one.lit) $one $what
            }
            return
        }
        if (-not $lights) {
            if (& $packFile $entry.pack "${material}_i.dds") { Add-ValidationError "$what has a glow map ($($entry.pack)/${material}_i.dds) and no lights in the additions catalog." }
            return
        }
        & $checkOne $entry $material $lights $what
    }
    $checkOne = {
        param($entry, $material, $lights, $what)  # one lit material's lights-out set, as docs/envkit/lights.md has it
        if ([string]$lights.lit -cne $material -or [string]$lights.out -cne "${material}_o" -or [string]$lights.glow -cne "${material}_i") { Add-ValidationError "The lights of $what do not follow its material $material." }
        $needed = @("$($lights.lit).mtr", "$($lights.out).mtr", "$($lights.out).dds", "$($lights.glow).dds")
        if ($lights.PSObject.Properties['halo']) { $needed += "$($lights.halo).mtr", "$($lights.halo).dds", "$($lights.halo).txi" }
        elseif (& $packFile $entry.pack "${material}_h.mtr") { Add-ValidationError "$what has a halo ($($entry.pack)/${material}_h.mtr) that its lights in the additions catalog do not name." }
        foreach ($name in $needed) { if (-not (& $packFile $entry.pack $name)) { Add-ValidationError "$($entry.pack) has no $name for the lights of $what." } }
        if ($lights.PSObject.Properties['dark']) {
            foreach ($suffix in '.mtr', '.dds', '.txi') {
                if (-not ($packFolders | Where-Object { & $packFile $_ "$($lights.dark)$suffix" })) { Add-ValidationError "No pack has $($lights.dark)$suffix, the dark halo of $what." }  # in two, it is a cross-HAK duplicate above
            }
        }
    }
    $tableRows = @{}
    foreach ($line in [IO.File]::ReadAllLines((Join-Path $repoRoot $tableRelative), $gameText)) {
        if ($line -notmatch '^\s*(\d+)\s' -or [int]$Matches[1] -le $lastImported) { continue }
        $tokens = @([regex]::Matches($line, '"[^"]*"|\S+') | ForEach-Object { $_.Value })
        if ($tokens.Count -gt 3) { $tableRows[[int]$tokens[0]] = @($tokens[1].Trim('"'), $tokens[3].ToLowerInvariant()) }
    }
    $listedRows = @{}
    foreach ($entry in @($additions.placeables)) {
        if ($listedRows.ContainsKey([int]$entry.row)) { Add-ValidationError "The additions catalog has more than one entry for row $($entry.row)." }
        $listedRows[[int]$entry.row] = $entry
    }
    foreach ($row in @($tableRows.Keys | Sort-Object)) {
        if (-not $listedRows.ContainsKey($row)) { Add-ValidationError "$tableRelative row $row ($($tableRows[$row][1])) is not in docs/additions/catalog.json."; continue }
        $entry = $listedRows[$row]
        if ($tableRows[$row][0] -cne [string]$entry.label -or $tableRows[$row][1] -cne ([string]$entry.model).ToLowerInvariant()) {
            Add-ValidationError "Row $row is $($tableRows[$row][1]) '$($tableRows[$row][0])' in $tableRelative and $($entry.model) '$($entry.label)' in the additions catalog."
        }
        & $checkLights $entry ([string]$entry.model) "placeables row $row" $true
        $needed = @("$($entry.model).mdl")
        if ($entry.PSObject.Properties['blueprint']) { $needed += "$($entry.blueprint).utp" }
        foreach ($name in $needed) {
            if (-not (Test-Path -LiteralPath (Join-Path $repoRoot (Join-Path $entry.pack $name)) -PathType Leaf)) { Add-ValidationError "$($entry.pack) has no $name for placeables row $row." }
        }
    }
    foreach ($row in @($listedRows.Keys | Sort-Object)) {
        if (-not $tableRows.ContainsKey($row)) { Add-ValidationError "The additions catalog lists row $row ($($listedRows[$row].model)), which $tableRelative does not have." }
    }
    $expectedRow = $lastImported + 1
    foreach ($row in @($tableRows.Keys | Sort-Object)) {
        if ($row -ne $expectedRow) { Add-ValidationError "$tableRelative has a gap in its rows after $lastImported (found $row where $expectedRow was expected)."; break }
        $expectedRow++
    }
    $baselineNames = @($additions.baseline.tilesets.PSObject.Properties | ForEach-Object { $_.Name })
    foreach ($entry in @($additions.tileGroups)) {
        if ($baselineNames -cnotcontains [string]$entry.tileset) { Add-ValidationError "The additions catalog lists a group of $($entry.tileset), which has no baseline." }
    }
    $terrainEntries = @(if ($additions.PSObject.Properties['terrainTiles']) { $additions.terrainTiles | Where-Object { $_ } })  # optional in the catalog: absent, nothing
    foreach ($entry in $terrainEntries) {
        if ($baselineNames -cnotcontains [string]$entry.tileset) { Add-ValidationError "The additions catalog lists terrain tiles of $($entry.tileset), which has no baseline." }
    }
    foreach ($tilesetName in $baselineNames) {
        $baseline = $additions.baseline.tilesets.$tilesetName
        $setText = [IO.File]::ReadAllText((Join-Path $repoRoot $baseline.set), $gameText)
        $tileModels = @{}
        foreach ($match in [regex]::Matches($setText, '(?m)^\[TILE(\d+)\]\r?\nModel=([^\r\n]+)')) { $tileModels[[int]$match.Groups[1].Value] = $match.Groups[2].Value }
        $setGroups = @{}
        foreach ($match in [regex]::Matches($setText, '(?ms)^\[GROUP(\d+)\]\r?\n(.*?)(?=^\[|\z)')) {
            $fields = @{}
            foreach ($line in ($match.Groups[2].Value -split '\r?\n')) { $pair = $line -split '=', 2; if ($pair.Count -eq 2) { $fields[$pair[0]] = $pair[1] } }
            $count = [int]$fields['Rows'] * [int]$fields['Columns']
            $setGroups[[int]$match.Groups[1].Value] = @{ name = $fields['Name']; rows = [int]$fields['Rows']; columns = [int]$fields['Columns']
                tiles = @(for ($index = 0; $index -lt $count; $index++) { [int]$fields["Tile$index"] }) }
        }
        $listedGroups = @{}
        foreach ($entry in @($additions.tileGroups | Where-Object { $_.tileset -ceq $tilesetName })) {
            if ($listedGroups.ContainsKey([int]$entry.group)) { Add-ValidationError "The additions catalog has more than one entry for group $($entry.group) of $tilesetName." }
            $listedGroups[[int]$entry.group] = $entry
        }
        $collected = [System.Collections.Generic.HashSet[int]]::new()
        foreach ($number in @($setGroups.Keys | Where-Object { $_ -ge [int]$baseline.importedGroups } | Sort-Object)) {
            if (-not $listedGroups.ContainsKey($number)) { Add-ValidationError "$($baseline.set) group $number ($($setGroups[$number].name)) is not in docs/additions/catalog.json."; continue }
            $entry = $listedGroups[$number]; $group = $setGroups[$number]
            & $checkLights $entry (([string]@($entry.models)[0]) -replace '_t\d\d$', '') "group $number of $tilesetName" $false
            if ($group.name -cne [string]$entry.name -or $group.rows -ne [int]$entry.rows -or $group.columns -ne [int]$entry.columns -or (($group.tiles -join ',') -cne (@($entry.tiles) -join ','))) {
                Add-ValidationError "Group $number of $tilesetName is '$($group.name)' $($group.rows)x$($group.columns) [$($group.tiles -join ',')] in the set file and '$($entry.name)' $($entry.rows)x$($entry.columns) [$(@($entry.tiles) -join ',')] in the additions catalog."
            }
            for ($index = 0; $index -lt @($entry.tiles).Count; $index++) {
                $tile = [int]@($entry.tiles)[$index]; $model = [string]@($entry.models)[$index]
                if ($tile -lt 0) { continue }  # a blank cell of the group (-1), which has no tile or model
                [void]$collected.Add($tile)
                if (-not $tileModels.ContainsKey($tile) -or $tileModels[$tile].ToLowerInvariant() -cne $model.ToLowerInvariant()) {
                    Add-ValidationError "Tile $tile of $tilesetName is '$($tileModels[$tile])' in the set file and '$model' in the additions catalog."
                }
                foreach ($suffix in '.mdl', '.wok') {
                    if (-not (Test-Path -LiteralPath (Join-Path $repoRoot (Join-Path $entry.pack "$model$suffix")) -PathType Leaf)) { Add-ValidationError "$($entry.pack) has no $model$suffix for tile $tile of $tilesetName." }
                }
            }
        }
        foreach ($number in @($listedGroups.Keys | Sort-Object)) {
            if (-not $setGroups.ContainsKey($number) -or $number -lt [int]$baseline.importedGroups) { Add-ValidationError "The additions catalog lists group $number ($($listedGroups[$number].name)) of $tilesetName, which $($baseline.set) does not have above its imported groups." }
        }
        # A tile of no group (a copied terrain's) is listed by its terrain under terrainTiles.
        $terrainListed = [System.Collections.Generic.HashSet[int]]::new(); $terrainNames = [System.Collections.Generic.HashSet[string]]::new()
        foreach ($entry in @($terrainEntries | Where-Object { $_.tileset -ceq $tilesetName })) {
            if (-not $terrainNames.Add([string]$entry.terrain)) { Add-ValidationError "The additions catalog has more than one entry for terrain $($entry.terrain) of $tilesetName." }
            for ($index = 0; $index -lt @($entry.tiles).Count; $index++) {
                $tile = [int]@($entry.tiles)[$index]; $model = [string]@($entry.models)[$index]; [void]$collected.Add($tile)
                if (-not $terrainListed.Add($tile)) { Add-ValidationError "The additions catalog lists tile $tile of $tilesetName under more than one terrain." }
                if ($tile -lt [int]$baseline.importedTiles -or -not $tileModels.ContainsKey($tile) -or $tileModels[$tile].ToLowerInvariant() -cne $model.ToLowerInvariant()) {
                    Add-ValidationError "Tile $tile of $tilesetName is '$($tileModels[$tile])' in the set file above its imported tiles and '$model' under terrain $($entry.terrain) in the additions catalog."
                }
                $section = [regex]::Match($setText, "(?ms)^\[TILE$tile\]\r?\n(.*?)(?=^\[|\z)")
                $corners = @([regex]::Matches($section.Groups[1].Value, '(?m)^(?:TopLeft|TopRight|BottomLeft|BottomRight)=([^\r\n]*)') | ForEach-Object { $_.Groups[1].Value.Trim() })
                if ($corners -notcontains [string]$entry.terrain) { Add-ValidationError "Tile $tile of $tilesetName has no corner of terrain $($entry.terrain), under which the additions catalog lists it." }
                foreach ($suffix in '.mdl', '.wok') {
                    if (-not (Test-Path -LiteralPath (Join-Path $repoRoot (Join-Path $entry.pack "$model$suffix")) -PathType Leaf)) { Add-ValidationError "$($entry.pack) has no $model$suffix for tile $tile of $tilesetName." }
                }
            }
        }
        foreach ($tile in @($tileModels.Keys | Where-Object { $_ -ge [int]$baseline.importedTiles } | Sort-Object)) {
            if (-not $collected.Contains($tile)) { Add-ValidationError "$($baseline.set) tile $tile ($($tileModels[$tile])) belongs to no group or terrain in docs/additions/catalog.json." }
        }
    }
}
catch { Add-ValidationError "Additions catalog validation failed: $($_.Exception.Message)" }

# Armor parts (tools/armorkit/publish.py): once the part registry is published, srn_parts and srn_robe hold every model and
# inventory icon it implies and no other model, hold exactly the files the handoff records, each in its own pack (a robe's
# files in srn_robe, user 2026-12-04; an outfit with a pack of its own in that, user 2026-12-08: publish.py pack_of
# and OUTFIT_PACKS), every part has its
# live row in its parts table, the table's rows count from 0 without a gap, and the packs are registered. The names are derived as tools/armorkit/registry.py does.
$partsRegistryPath = Join-Path $repoRoot 'docs/armorkit/parts-registry.json'
$partsPackPath = Join-Path $repoRoot 'srn_parts'
$robePackPath = Join-Path $repoRoot 'srn_robe'
$outfitPacks = @{ 4010 = 'srn_vendor'; 4020 = 'srn_vendor'; 4021 = 'srn_vendor'; 4022 = 'srn_vendor'; 4023 = 'srn_vendor'; 5010 = 'srn_office'; 5011 = 'srn_office' }  # publish.py OUTFIT_PACKS
$armorPackPaths = @($partsPackPath, $robePackPath) + @($outfitPacks.Values | Sort-Object -Unique | ForEach-Object { Join-Path $repoRoot $_ })
function Get-ArmorPackName([string]$Name) {
    if ($Name -cmatch '(^|_)robe\d') { return 'srn_robe' }
    if ($Name -cmatch '[a-z](\d{3,4})(?=[a-z_.])' -and $outfitPacks.ContainsKey([int]$Matches[1])) { return $outfitPacks[[int]$Matches[1]] }
    'srn_parts'
}
function Get-ArmorPackPath([string]$Name) { Join-Path $repoRoot (Get-ArmorPackName $Name) }
if ((Test-Path -LiteralPath $partsRegistryPath -PathType Leaf) -or (Test-Path -LiteralPath $partsPackPath -PathType Container) -or (Test-Path -LiteralPath $robePackPath -PathType Container) -or @($armorPackPaths | Where-Object { Test-Path -LiteralPath $_ -PathType Container }).Count) {
    try {
        if (-not (Test-Path -LiteralPath $partsRegistryPath -PathType Leaf)) { throw 'srn_parts or srn_robe exists without docs/armorkit/parts-registry.json' }
        $partsRegistry = Get-Content -LiteralPath $partsRegistryPath -Raw | ConvertFrom-Json
        if ($partsRegistry.kind -cne 'srn-armorkit-registry' -or $partsRegistry.schemaVersion -ne 1) { throw 'not a part registry (schema 1)' }
        $partsHandoffPath = Join-Path $repoRoot 'docs/armorkit/parts-handoff.json'
        if (-not (Test-Path -LiteralPath $partsHandoffPath -PathType Leaf)) { Add-ValidationError 'The part registry is published without docs/armorkit/parts-handoff.json, which holds the hashes of what was published.' }
        else {
            # The packs hold exactly the files the handoff records: each outfit's resources and the inventory icons.
            # The coat overlays robes play are srn_body's (body contract 1.10.0), not recorded here.
            $partsHandoff = Get-Content -LiteralPath $partsHandoffPath -Raw | ConvertFrom-Json
            $partsRecorded = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::Ordinal)
            $partsHashes = [System.Collections.Generic.Dictionary[string, string]]::new([System.StringComparer]::Ordinal)
            $partsResources = @(foreach ($outfit in @($partsHandoff.outfits)) { @($outfit.resources) })
            if ($partsHandoff.PSObject.Properties['iconFiles']) { $partsResources += @($partsHandoff.iconFiles) }
            # An outfit's toolset blueprints (publish --look), in the pack pack_of names (an outfit's own pack by number).
            if ($partsHandoff.PSObject.Properties['blueprints']) { $partsResources += @($partsHandoff.blueprints) }
            foreach ($resource in $partsResources) {
                [void]$partsRecorded.Add([string]$resource.name)
                $partsHashes[[string]$resource.name] = [string]$resource.sha256
            }
            # A published file is the one its handoff records, by hash: one changed afterwards passed here until
            # the next publication's own gate met it (review of PR 158, 2026-11-15).
            # A published file the pack leaves out is a copy its copies list packs from a held file of the same
            # bytes (Get-SrnHakCopies; user decision 2026-11-15: tint textures that are one image are kept once).
            $partsCopies = if ($copiesByPack.ContainsKey('srn_parts')) { $copiesByPack['srn_parts'] } else { [ordered]@{} }
            $partsHeldHashes = @{}
            foreach ($name in $partsRecorded) {
                $held = if ($partsCopies.Contains($name)) { [string]$partsCopies[$name] } else { $name }
                $heldPack = Get-ArmorPackName $held
                $partsFile = Join-Path (Get-ArmorPackPath $held) $held
                if (-not (Test-Path -LiteralPath $partsFile -PathType Leaf)) { Add-ValidationError "$heldPack has no $name, which the parts handoff records as published."; continue }
                if (-not $partsHeldHashes.ContainsKey($held)) { $partsHeldHashes[$held] = (Get-FileHash -LiteralPath $partsFile -Algorithm SHA256).Hash }
                if ($partsHeldHashes[$held] -ine $partsHashes[$name]) {
                    if ($held -ceq $name) { Add-ValidationError "$heldPack/$name is not the file the parts handoff records as published: its hash differs." }
                    else { Add-ValidationError "The copies list packs srn_parts/$held as $name, and it is not the file the parts handoff records as published under that name: its hash differs." }
                }
            }
            foreach ($name in $partsCopies.Keys) {
                if (-not $partsRecorded.Contains($name)) { Add-ValidationError "The copies list of srn_parts names $name, which is not a file the parts handoff records as published." }
            }
            foreach ($packPath in $armorPackPaths) {
                if (-not (Test-Path -LiteralPath $packPath -PathType Container)) { continue }
                $packName = Split-Path -Leaf $packPath
                foreach ($file in @(Get-ChildItem -LiteralPath $packPath -File)) {
                    if (-not $partsRecorded.Contains($file.Name)) { Add-ValidationError "$packName/$($file.Name) is not a file the parts handoff records as published." }
                    elseif ((Get-ArmorPackName $file.Name) -cne $packName) { Add-ValidationError "$packName/$($file.Name) belongs in $(Get-ArmorPackName $file.Name)." }
                }
            }
            if (@($partsCopies.Keys) + @($partsCopies.Values) | Where-Object { (Get-ArmorPackName ([string]$_)) -cne 'srn_parts' }) { Add-ValidationError 'The copies list of srn_parts names a file of another pack: srn_robe and the outfits'' own packs have no copies list.' }
        }
        if (-not $packByName.ContainsKey('srn_parts')) { Add-ValidationError 'The part registry is published and hakbuilder.json does not register srn_parts.' }
        foreach ($outfitPack in @($outfitPacks.Values | Sort-Object -Unique)) {
            if ((Test-Path -LiteralPath (Join-Path $repoRoot $outfitPack) -PathType Container) -and -not $packByName.ContainsKey($outfitPack)) { Add-ValidationError "$outfitPack holds published parts and hakbuilder.json does not register it." }
        }
        if (@($partsRegistry.parts | Where-Object { $_.slot -ceq 'robe' }).Count -and -not $packByName.ContainsKey('srn_robe')) { Add-ValidationError 'The part registry publishes a robe and hakbuilder.json does not register srn_robe.' }
        $partTokens = @{ neck = @('neck'); chest = @('chest'); belt = @('belt'); pelvis = @('pelvis'); robe = @('robe'); shoulder = @('shol', 'shor')
            bicep = @('bicepl', 'bicepr'); forearm = @('forel', 'forer'); hand = @('handl', 'handr'); thigh = @('legl', 'legr'); shin = @('shinl', 'shinr'); foot = @('footl', 'footr') }
        $partIconSlots = @('chest', 'pelvis', 'belt', 'shoulder', 'robe')
        $partModels = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::Ordinal)
        $partTables = @{}
        foreach ($part in @($partsRegistry.parts)) {
            $slot = [string]$part.slot; $number = [int]$part.number
            if (-not $partTokens.ContainsKey($slot)) { Add-ValidationError "The part registry has a part in the unknown slot '$slot'."; continue }
            if ($number -lt 1000) { Add-ValidationError "The part registry publishes $slot $number, a stock, buffer or test number." }
            if ($number -gt 9999) { Add-ValidationError "The part registry publishes $slot $number, above the last open number 9999." }
            if (@($part.bodies | Sort-Object -Unique).Count -ne 20) { Add-ValidationError "Published part $slot $number does not list all 20 bodies." }
            $tokens = @($partTokens[$slot])
            if ($part.PSObject.Properties['sides']) { $tokens = @($tokens | Where-Object { @($part.sides) -ccontains $_.Substring($_.Length - 1) }) }
            foreach ($token in $tokens) {
                foreach ($body in @($part.bodies)) {
                    $model = '{0}_{1}{2:000}' -f $body, $token, $number
                    [void]$partModels.Add($model)
                    # By the file's name, as publish.py pack_of reads it: the outfit number is followed by its extension.
                    if (-not (Test-Path -LiteralPath (Join-Path (Get-ArmorPackPath "$model.mdl") "$model.mdl") -PathType Leaf)) { Add-ValidationError "$(Get-ArmorPackName "$model.mdl") has no $model.mdl for $slot $number of the part registry." }
                }
                if ($partIconSlots -ccontains $slot) {
                    foreach ($gender in 'm', 'f') {
                        $icon = 'ip{0}_{1}{2:000}.plt' -f $gender, $token, $number
                        if (-not (Test-Path -LiteralPath (Join-Path (Get-ArmorPackPath $icon) $icon) -PathType Leaf)) { Add-ValidationError "$(Get-ArmorPackName $icon) has no inventory icon $icon for $slot $number of the part registry." }
                    }
                }
            }
            $table = if ($slot -eq 'thigh') { 'parts_legs' } else { "parts_$slot" }
            if (-not $partTables.ContainsKey($table)) {
                $rows = [System.Collections.Generic.List[string[]]]::new()
                $tablePath = Join-Path $repoRoot "srn_2da/$table.2da"
                if (Test-Path -LiteralPath $tablePath -PathType Leaf) {
                    $tableLines = @([IO.File]::ReadAllLines($tablePath, [Text.Encoding]::GetEncoding(1252)) | Where-Object { $_.Trim() })
                    for ($index = 2; $index -lt $tableLines.Count; $index++) {
                        $cells = @($tableLines[$index].Trim() -split '\s+')
                        if ($cells[0] -cne [string]($index - 2)) { Add-ValidationError "srn_2da/$table.2da has a gap: row $($index - 2) is labelled $($cells[0])."; break }
                        $rows.Add($cells)
                    }
                }
                else { Add-ValidationError "srn_2da has no $table.2da for the part registry." }
                $partTables[$table] = $rows
            }
            $rows = $partTables[$table]
            if ($number -ge $rows.Count -or $rows[$number][1] -ceq '****') { Add-ValidationError "srn_2da/$table.2da has no live row $number for the part registry." }
        }
        foreach ($packPath in $armorPackPaths) {
            if (-not (Test-Path -LiteralPath $packPath -PathType Container)) { continue }
            foreach ($file in @(Get-ChildItem -LiteralPath $packPath -File -Filter '*.mdl')) {
                if (-not $partModels.Contains($file.BaseName)) { Add-ValidationError "$(Split-Path -Leaf $packPath)/$($file.Name) is no model of the part registry." }
            }
        }
        # A robe plays its clips from its supermodel chain: every coat overlay of it is srn_body's (body contract
        # 1.10.0), down to the base game's coat model (publish.py gate `overlays`, held here for later body releases).
        $bodyPackPath = Join-Path $repoRoot 'srn_body'
        $overlaySupers = @{}
        function Get-AsciiSupermodel([string]$Path) {
            $reader = [System.IO.StreamReader]::new($Path)
            try {
                while ($null -ne ($line = $reader.ReadLine())) {
                    if ($line -match '^\s*setsupermodel\s+\S+\s+(\S+)') { return $Matches[1].ToLowerInvariant() }
                    if ($line -match '^\s*beginmodelgeom\b') { break }
                }
                ''
            }
            finally { $reader.Dispose() }
        }
        if (Test-Path -LiteralPath $robePackPath -PathType Container) {
            foreach ($file in @(Get-ChildItem -LiteralPath $robePackPath -File -Filter '*.mdl')) {
                $chained = Get-AsciiSupermodel $file.FullName
                $seen = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::Ordinal)
                # A detailed coat's own seated layer (tk_lap1_<body>, tools/tailorkit/coat_release.py) is srn_body's too, over the coat overlays.
                while (($chained.StartsWith('srn_') -or $chained.StartsWith('tk_lap')) -and $seen.Add($chained)) {
                    if (-not $overlaySupers.ContainsKey($chained)) {
                        $overlayPath = Join-Path $bodyPackPath "$chained.mdl"
                        $overlaySupers[$chained] = if (Test-Path -LiteralPath $overlayPath -PathType Leaf) { Get-AsciiSupermodel $overlayPath } else { $null }
                    }
                    if ($null -eq $overlaySupers[$chained]) { Add-ValidationError "srn_robe/$($file.Name) plays its clips from $chained, and srn_body has no $chained.mdl."; break }
                    $chained = $overlaySupers[$chained]
                }
            }
        }
    }
    catch { Add-ValidationError "Armor parts validation failed: $($_.Exception.Message)" }
}

# Merge conflict markers in a tracked text file: a merge committed with its conflict left in (PR 211, 2026-11-29: CI
# durations pushed with markers when the script resolving them failed). git grep reads the tracked text files of the
# working tree. It exits 1 when nothing matches; anything above that is a failed search, which must not read as clean.
$conflicted = @(& git -C $repoRoot grep -I -n -E '^(<<<<<<<|>>>>>>>)( |$)' 2>$null)
if ($LASTEXITCODE -gt 1) { Add-ValidationError "The merge conflict marker search failed (git grep exit $LASTEXITCODE)." }
$global:LASTEXITCODE = 0  # git grep's 1 for no match is not this script's result
foreach ($line in $conflicted) { Add-ValidationError "Merge conflict marker left in $line" }

if ($errors.Count -gt 0) {
    foreach ($validationError in $errors) { Write-Error $validationError -ErrorAction Continue }
    throw "Repository validation failed with $($errors.Count) error(s)."
}
Write-Host "Repository structure validated ($($registeredNames.Count) registered HAK pack(s))."
if ($SkipBuild) { return }

& (Join-Path $PSScriptRoot 'Build-Tlk.ps1')
$packsToBuild = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::Ordinal)
if ($AllPacks -or [string]::IsNullOrWhiteSpace($ChangedSince)) {
    foreach ($name in $registeredNames) { [void]$packsToBuild.Add($name) }
}
else {
    $changedPaths = @(& git -C $repoRoot diff --name-only --no-renames "$ChangedSince...HEAD")
    if ($LASTEXITCODE -ne 0) { throw "Unable to determine changes since '$ChangedSince'." }
    $mustBuildAll = $false
    $packBuildPatterns = @((Get-Content -LiteralPath (Join-Path $PSScriptRoot 'ci-scope.json') -Raw | ConvertFrom-Json).packBuild)
    foreach ($changedPath in $changedPaths) {
        $normalized = $changedPath.Replace('\\', '/')
        if ($packBuildPatterns | Where-Object { $normalized -match $_ }) { $mustBuildAll = $true }
        $firstSegment = $normalized.Split('/')[0]
        if ($packByName.ContainsKey($firstSegment)) { [void]$packsToBuild.Add($firstSegment) }
        # A pack's copies list is packed with it, and lies outside its folder.
        foreach ($pack in @($configuration.HakList)) {
            if ($pack.PSObject.Properties['Copies'] -and (Normalize-RelativePath ([string]$pack.Copies)) -ceq $normalized) { [void]$packsToBuild.Add([string]$pack.Name) }
        }
    }
    if ($mustBuildAll) { foreach ($name in $registeredNames) { [void]$packsToBuild.Add($name) } }
}
if ($packsToBuild.Count -gt 0) { & (Join-Path $PSScriptRoot 'Build-Haks.ps1') -Pack @($packsToBuild) -SkipTlk }
else { Write-Host 'No HAK packs require a build for this change.' }
Write-Host 'Repository verification passed.'
