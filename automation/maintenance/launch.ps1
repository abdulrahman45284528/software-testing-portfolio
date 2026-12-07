param([Parameter(Mandatory = $true)][string]$RuntimeRoot)

$ErrorActionPreference = 'Stop'
$configuration = Get-Content -LiteralPath (Join-Path $RuntimeRoot 'config.json') -Raw | ConvertFrom-Json
$env:PATH = (Split-Path -Parent $configuration.git_executable) + ';' + (Split-Path -Parent $configuration.python_executable) + ';' + $configuration.node_directory + ';' + $env:PATH
& $configuration.python_executable (Join-Path $RuntimeRoot 'installed/runner.py') --runtime-root $RuntimeRoot
exit $LASTEXITCODE
