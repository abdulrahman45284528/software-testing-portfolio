param(
    [Parameter(Mandatory = $true)][string]$ReportPath,
    [Parameter(Mandatory = $true)][string]$Status
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
$notification = New-Object System.Windows.Forms.NotifyIcon
try {
    $notification.Icon = [System.Drawing.SystemIcons]::Information
    $notification.Visible = $true
    $notification.BalloonTipTitle = 'QA portfolio daily maintenance'
    $notification.BalloonTipText = "Result: $Status. Report: $ReportPath"
    $notification.ShowBalloonTip(10000)
    Start-Sleep -Seconds 10
}
finally {
    $notification.Dispose()
}
