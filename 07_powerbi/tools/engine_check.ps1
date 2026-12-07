# Runs checks against the model that Power BI Desktop has loaded (its local Analysis Services instance).
#   -Refresh       full refresh of the model first (reads the Data source chosen when the model was generated)
#   -Queries file  JSON from visual_queries.py: every visual's DAX is run, errors and row counts are written to -Out
#   -Dax "..." or -DaxFile f   one ad-hoc DAX query, printed as a table
# Uses the client libraries that ship with Power BI Desktop. Run in Windows PowerShell 5.1.
param([int]$Port, [switch]$Refresh, [string]$Queries, [string]$Out, [string]$Dax, [string]$DaxFile)
if ($DaxFile) { $Dax = Get-Content $DaxFile -Raw -Encoding UTF8 }
$ErrorActionPreference = 'Stop'
$bin = Join-Path (Get-AppxPackage Microsoft.MicrosoftPowerBIDesktop).InstallLocation 'bin'
[AppDomain]::CurrentDomain.add_AssemblyResolve({ param($s, $e)
    $f = Join-Path $bin (($e.Name -split ',')[0] + '.dll'); if (Test-Path $f) { [Reflection.Assembly]::LoadFrom($f) } })
[Reflection.Assembly]::LoadFrom((Join-Path $bin 'Microsoft.PowerBI.Tabular.dll')) | Out-Null
[Reflection.Assembly]::LoadFrom((Join-Path $bin 'Microsoft.PowerBI.AdomdClient.dll')) | Out-Null
if (-not $Port) {
    $roots = "$env:USERPROFILE\Microsoft\Power BI Desktop Store App\AnalysisServicesWorkspaces", "$env:LOCALAPPDATA\Microsoft\Power BI Desktop Store App\AnalysisServicesWorkspaces"
    $ws = Get-ChildItem ($roots | Where-Object { Test-Path $_ }) -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    $Port = [int](Get-Content (Join-Path $ws.FullName 'Data\msmdsrv.port.txt') -Encoding Unicode)
}
Write-Output "port $Port"

if ($Refresh) {
    $srv = New-Object Microsoft.AnalysisServices.Tabular.Server
    $srv.Connect("localhost:$Port")
    $db = $srv.Databases[0]
    $t0 = Get-Date
    $db.Model.RequestRefresh([Microsoft.AnalysisServices.Tabular.RefreshType]::Full)
    $db.Model.SaveChanges() | Out-Null
    Write-Output ("refreshed {0} tables in {1:n0} s" -f $db.Model.Tables.Count, ((Get-Date) - $t0).TotalSeconds)
    $srv.Disconnect()
}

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
        try { $rows = Invoke-Dax $q.dax; $err = $null; $n = $rows.Count
              $blank = @($rows | ForEach-Object { $_.PSObject.Properties | Where-Object { $_.Name -like '*v0*' -and ($_.Value -eq $null -or $_.Value -is [DBNull]) } }).Count }
        catch { $err = $_.Exception.Message; $n = -1; $blank = 0 }
        $res += [pscustomobject]@{report = $q.report; page = $q.page; visual = $q.visual; type = $q.type; rows = $n; blank_v0 = $blank
                                  ms = [int]((Get-Date) - $t0).TotalMilliseconds; error = $err}
    }
    $res | ConvertTo-Json -Depth 3 | Set-Content $Out -Encoding UTF8
    $bad = @($res | Where-Object error)
    Write-Output ("{0} visuals, {1} errors, {2} empty, slowest {3} ms" -f $res.Count, $bad.Count, @($res | Where-Object { $_.rows -eq 0 }).Count, ($res | Measure-Object ms -Maximum).Maximum)
    $bad | ForEach-Object { Write-Output ("ERROR {0} / {1} / {2}: {3}" -f $_.report, $_.page, $_.type, $_.error.Substring(0, [Math]::Min(300, $_.error.Length))) }
}
$cn.Close()
