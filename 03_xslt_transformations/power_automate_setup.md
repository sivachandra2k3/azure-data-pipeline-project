# Automated Daily XML Extraction — Power Automate + Task Scheduler

## Overview

A scheduled flow pulls XML exports from a source system every day and lands them securely in Azure Blob Storage, where they're picked up for XSLT transformation and Bronze ingestion.

## Power Automate Flow

1. **Trigger**: Recurrence trigger, daily at a fixed time (e.g. 02:00 local).
2. **Action — Get files**: connector action (SharePoint / FTP / on-prem file share via On-Premises Data Gateway) to retrieve the day's XML export.
3. **Action — Create blob**: `Azure Blob Storage` connector, "Create blob (V2)" action, writes the XML into a date-partitioned container path: `raw-xml/{yyyy}/{mm}/{dd}/filename.xml`.
4. **Action — Compose/Log**: writes a run summary (file count, byte size) to a monitoring list/table for observability.
5. **Error handling**: a parallel "configure run after" branch on failure sends a Teams/email alert.

## Windows Task Scheduler Companion Script

Because some source systems only expose files on a local on-prem share (not reachable directly by cloud connectors), a lightweight PowerShell script — triggered by Windows Task Scheduler — stages the files locally and kicks off the Power Automate flow via an HTTP trigger.

```powershell
# trigger_xml_extraction.ps1
# Run daily via Windows Task Scheduler at 01:45 (15 min before the Power Automate flow trigger)

$sourcePath = "\\fileserver\exports\xml"
$stagingPath = "C:\staging\xml_export"
$logFile = "C:\staging\logs\extraction_$(Get-Date -Format 'yyyyMMdd').log"

try {
    if (!(Test-Path $stagingPath)) {
        New-Item -ItemType Directory -Path $stagingPath -Force | Out-Null
    }

    Copy-Item -Path "$sourcePath\*.xml" -Destination $stagingPath -Force

    Add-Content -Path $logFile -Value "$(Get-Date): Staged $(Get-ChildItem $stagingPath -Filter *.xml).Count) XML files."

    # Kick off the Power Automate HTTP-triggered flow
    Invoke-RestMethod -Method Post -Uri "https://prod-00.westus.logic.azure.com:443/workflows/<FLOW_ID>/triggers/manual/paths/invoke" `
        -Headers @{ "Content-Type" = "application/json" } `
        -Body (@{ stagingPath = $stagingPath } | ConvertTo-Json)

    Add-Content -Path $logFile -Value "$(Get-Date): Flow triggered successfully."
}
catch {
    Add-Content -Path $logFile -Value "$(Get-Date): ERROR - $($_.Exception.Message)"
    exit 1
}
```

## Task Scheduler configuration

| Setting | Value |
|---|---|
| Trigger | Daily, 01:45 AM |
| Action | `powershell.exe -ExecutionPolicy Bypass -File "C:\scripts\trigger_xml_extraction.ps1"` |
| Run whether user logged in or not | Yes |
| Retry on failure | 3 attempts, 5 min apart |
