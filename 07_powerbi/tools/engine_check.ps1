# Runs every visual's DAX (from visual_queries.py) against the model that Power BI Desktop has loaded (its local
# Analysis Services instance) and writes errors, row counts and blank results to -Out. Run in Windows PowerShell 5.1.
#   powershell -File tools/engine_check.ps1 -Queries q.json -Out result.json      (or -Dax "EVALUATE ..." for one query)
param([int]$Port, [string]$Queries, [string]$Out, [string]$Dax)
$ErrorActionPreference = 'Stop'
$bin = Join-Path (Get-AppxPackage Microsoft.MicrosoftPowerBIDesktop).InstallLocation 'bin'
[AppDomain]::CurrentDomain.add_AssemblyResolve({ param($s, $e)
    $f = Join-Path $bin (($e.Name -split ',')[0] + '.dll'); if (Test-Path $f) { [Reflection.Assembly]::LoadFrom($f) } })
[Reflection.Assembly]::LoadFrom((Join-Path $bin 'Microsoft.PowerBI.AdomdClient.dll')) | Out-Null
if (-not $Port) {
    $roots = "$env:USERPROFILE\Microsoft\Power BI Desktop Store App\AnalysisServicesWorkspaces", "$env:LOCALAPPDATA\Microsoft\Power BI Desktop Store App\AnalysisServicesWorkspaces"
    $ws = Get-ChildItem ($roots | Where-Object { Test-Path $_ }) -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    $Port = [int](Get-Content (Join-Path $ws.FullName 'Data\msmdsrv.port.txt') -Encoding Unicode)
}
Write-Output "port $Port"
$cn = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection("Data Source=localhost:$Port")
$cn.Open()
function Invoke-Dax([string]$q) {
    $cmd = $cn.CreateCommand(); $cmd.CommandText = $q; $cmd.CommandTimeout = 120
    $rd = $cmd.ExecuteReader(); $rows = @()
    while ($rd.Read()) { $r = [ordered]@{}; for ($i = 0; $i -lt $rd.FieldCount; $i++) { $r[$rd.GetName($i)] = $rd.GetValue($i) }; $rows += [pscustomobject]$r }
    $rd.Close(); return ,$rows
}
if ($Dax) { (Invoke-Dax $Dax) | Format-Table -AutoSize | Out-String -Width 400 }
if ($Queries) {
    $res = @()
    foreach ($q in (Get-Content $Queries -Raw -Encoding UTF8 | ConvertFrom-Json)) {
        $t0 = Get-Date
        try {
            $rows = Invoke-Dax $q.dax; $err = $null; $n = $rows.Count
            $vals = @($rows | ForEach-Object { $_.PSObject.Properties | Where-Object { $_.Name -like '*v0*' } | ForEach-Object { $_.Value } })
            $blank = @($vals | Where-Object { $_ -eq $null -or $_ -is [DBNull] }).Count
            $sample = (($rows | Select-Object -First 1 | ForEach-Object { ($_.PSObject.Properties | ForEach-Object { "$($_.Value)" }) -join ' | ' }) -join '')
        } catch { $err = $_.Exception.Message; $n = -1; $blank = 0; $sample = '' }
        $res += [pscustomobject]@{page = $q.page; type = $q.type; title = $q.title; rows = $n; blank_v0 = $blank; sample = $sample
                                  ms = [int]((Get-Date) - $t0).TotalMilliseconds; error = $err}
    }
    $res | ConvertTo-Json -Depth 3 | Set-Content $Out -Encoding UTF8
    Write-Output ("{0} visuals, {1} errors, {2} empty, {3} all-blank, slowest {4} ms" -f $res.Count, @($res | Where-Object error).Count,
        @($res | Where-Object { $_.rows -eq 0 }).Count, @($res | Where-Object { $_.rows -gt 0 -and $_.blank_v0 -eq $_.rows }).Count, ($res | Measure-Object ms -Maximum).Maximum)
}
$cn.Close()
