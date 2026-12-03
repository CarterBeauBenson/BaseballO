[CmdletBinding()]
param()
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '..\..\..\scripts\infra\common.ps1')
. (Join-Path $PSScriptRoot 'game-lock.ps1')
. (Join-Path $PSScriptRoot 'repair-budget.ps1')
Invoke-MlbRepairBudget -StateRoot $script:StateRoot -Worker 'targeted-compound-addition' -Action {
    $worker = Join-Path $PSScriptRoot 'targeted-compound-addition.py'
    $selection = & python -B $worker --state-root $script:StateRoot --next
    if ($LASTEXITCODE -ne 0) { throw 'K1 inventory failed.' }
    $gamePk = $selection | ConvertFrom-Json
    if ($null -eq $gamePk) { return }
    $admissionWorker = Join-Path $PSScriptRoot 'admission-evidence-queue.py'
    $batch = [Diagnostics.Stopwatch]::StartNew()
    $processed = 0
    # Retain the existing one-writer lease for a bounded batch, including only
    # each repaired game's dependent admission work before SQL may take over.
    do {
        $lock = Enter-MlbGameLock -StateRoot $script:StateRoot -GamePk $gamePk -TimeoutSeconds 60
        try {
            & python -B $worker --state-root $script:StateRoot --game-pk $gamePk `
                --java (Get-JavaExecutable) --mapper (Get-RMLMapperJar) `
                --jena-classpath (Join-Path $script:FusekiHome 'fuseki-server.jar')
            if ($LASTEXITCODE -ne 0) {
                Write-Warning 'Compound repair failed; its owner records and limits retries before selecting the next game.'
            }
            else {
                $admissionJson = & python -B $admissionWorker --state-root $script:StateRoot --game-pk $gamePk `
                    --java (Get-JavaExecutable) --jena-classpath (Join-Path $script:FusekiHome 'fuseki-server.jar')
                if ($LASTEXITCODE -ne 0) { throw 'Post-compound admission refresh failed; preserve its recorded retry.' }
                $admissionJson
                $admission = $admissionJson | ConvertFrom-Json
                $outcomes = $admission.PSObject.Properties['outcomes']
                if ($null -ne $outcomes -and @($outcomes.Value.PSObject.Properties | Where-Object {
                        $_.Name -in @('waiting-for-memory', 'failed', 'partial-refreshed', 'refreshed') -and $_.Value -gt 0
                    }).Count -gt 0) { return }
            }
        }
        finally { $lock.Dispose() }
        $processed++
        if ($processed -ge 20 -or $batch.Elapsed.TotalSeconds -ge 600) { break }
        $selection = & python -B $worker --state-root $script:StateRoot --next
        if ($LASTEXITCODE -ne 0) { throw 'Compound repair inventory failed.' }
        $gamePk = $selection | ConvertFrom-Json
    }
    while ($null -ne $gamePk)
}
