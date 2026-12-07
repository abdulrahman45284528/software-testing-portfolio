param([switch]$ValidateOnly)

$ErrorActionPreference = 'Stop'
$taskName = 'QA Portfolio Daily Maintenance'
$repositoryRoot = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
$runtimeRoot = Join-Path $repositoryRoot '.maintenance'
$installedRoot = Join-Path $runtimeRoot 'installed'
$expectedRemote = 'https://github.com/abdulrahman45284528/software-testing-portfolio.git'
if ((git -C $repositoryRoot remote get-url origin) -notin @($expectedRemote, $expectedRemote.Substring(0, $expectedRemote.Length - 4))) {
    throw 'This installer is scoped to the software-testing-portfolio repository.'
}
if ((Get-TimeZone).Id -ne 'W. Europe Standard Time') {
    throw 'Set Windows timezone to Berlin (W. Europe Standard Time) before installing.'
}
$pythonExecutable = (Get-Command python.exe -ErrorAction Stop).Source
$codexExecutable = (Get-Command codex.exe -ErrorAction Stop).Source
$gitExecutable = (Get-Command git.exe -ErrorAction Stop).Source
$nodeDirectory = Get-ChildItem -LiteralPath (Join-Path $repositoryRoot '.tools') -Directory -ErrorAction SilentlyContinue |
    Where-Object { $_.Name -like 'node-*-win-x64' } |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1 -ExpandProperty FullName
if (-not $nodeDirectory) {
    $nodeDirectory = Split-Path -Parent (Get-Command node.exe -ErrorAction Stop).Source
}
$files = @('runner.py', 'publish.py', 'prompt.txt', 'report.schema.json', 'launch.ps1', 'notify.ps1')
foreach ($file in $files) {
    if (-not (Test-Path -LiteralPath (Join-Path $PSScriptRoot $file) -PathType Leaf)) {
        throw "Missing reviewed scheduler file: $file"
    }
}
$configuration = [ordered]@{
    repo_root = $repositoryRoot
    repository_url = $expectedRemote
    python_executable = $pythonExecutable
    codex_executable = $codexExecutable
    git_executable = $gitExecutable
    node_directory = $nodeDirectory
    timezone = 'Europe/Berlin'
    windows_timezone = 'W. Europe Standard Time'
    timeout_minutes = 45
    task_name = $taskName
}
$firstRun = [datetime]::Today.AddHours(9)
if ($firstRun -le (Get-Date)) { $firstRun = $firstRun.AddDays(1) }
if ($ValidateOnly) {
    [ordered]@{ configuration = $configuration; first_run = $firstRun.ToString('s'); installed = $false } | ConvertTo-Json -Depth 4
    exit 0
}

$existing = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
if ($existing) {
    $existingArguments = @($existing.Actions | ForEach-Object { $_.Arguments }) -join ' '
    if (-not $existingArguments.Contains($runtimeRoot)) {
        throw 'A task with this name belongs to another workspace; refusing to replace it.'
    }
    if ($existing.State -eq 'Running') {
        throw 'The daily task is running; update it after that execution finishes.'
    }
}
New-Item -ItemType Directory -Force -Path $installedRoot | Out-Null
foreach ($file in $files) {
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot $file) -Destination (Join-Path $installedRoot $file) -Force
}
[System.IO.File]::WriteAllText((Join-Path $runtimeRoot 'config.json'), ($configuration | ConvertTo-Json), [System.Text.UTF8Encoding]::new($false))
& $pythonExecutable (Join-Path $installedRoot 'runner.py') --runtime-root $runtimeRoot --check
if ($LASTEXITCODE -ne 0) { throw 'Maintenance preflight failed. Task has not been registered.' }

$powershellExecutable = Join-Path $PSHOME 'powershell.exe'
$arguments = '-NoProfile -NonInteractive -WindowStyle Hidden -File "{0}" -RuntimeRoot "{1}"' -f (Join-Path $installedRoot 'launch.ps1'), $runtimeRoot
$action = New-ScheduledTaskAction -Execute $powershellExecutable -Argument $arguments -WorkingDirectory $repositoryRoot
$trigger = New-ScheduledTaskTrigger -Daily -DaysInterval 1 -At $firstRun
# Keep local wall-clock time, rather than a fixed UTC offset across DST changes.
$trigger.StartBoundary = $firstRun.ToString('yyyy-MM-ddTHH:mm:ss')
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 60) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
$principal = New-ScheduledTaskPrincipal -UserId ([System.Security.Principal.WindowsIdentity]::GetCurrent().Name) -LogonType Interactive -RunLevel Limited
$task = New-ScheduledTask -Action $action -Trigger $trigger -Settings $settings -Principal $principal -Description 'One meaningful verified QA portfolio improvement at 09:00 Berlin time. Isolated clone, daily report, review branch/PR, never automatic merge.'
Register-ScheduledTask -TaskName $taskName -InputObject $task -Force | Out-Null
$registered = Get-ScheduledTask -TaskName $taskName
$information = Get-ScheduledTaskInfo -TaskName $taskName
[ordered]@{
    task_name = $registered.TaskName
    state = [string]$registered.State
    next_run = $information.NextRunTime.ToString('s')
    timezone = 'Europe/Berlin'
    reports = (Join-Path $runtimeRoot 'reports')
    automatic_merges = $false
} | ConvertTo-Json
