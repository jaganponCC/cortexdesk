# Adds helpdesk.localhost -> 127.0.0.1 for local Docker dev on Windows.
# Run in an elevated PowerShell: Right-click PowerShell -> Run as administrator

$hostsPath = Join-Path $env:SystemRoot "System32\drivers\etc\hosts"
$entry = "127.0.0.1 helpdesk.localhost"

if (Select-String -Path $hostsPath -Pattern "helpdesk\.localhost" -Quiet) {
    Write-Host "hosts entry already present for helpdesk.localhost"
    exit 0
}

try {
    Add-Content -Path $hostsPath -Value "`n$entry"
    Write-Host "Added: $entry"
    Write-Host "Open http://helpdesk.localhost:8000/login"
} catch {
    Write-Error "Could not update hosts file. Run this script as Administrator."
    exit 1
}
