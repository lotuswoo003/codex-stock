[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$ArtCode,

    [Parameter(Mandatory = $true)]
    [string]$OutputPath
)

$ErrorActionPreference = 'Stop'
$detailUri = "https://np-cnotice-stock.eastmoney.com/api/content/ann?art_code=$ArtCode&client_source=web&page_index=1"
$detail = Invoke-RestMethod -Uri $detailUri -TimeoutSec 60 -Headers @{
    'User-Agent' = 'stock-research/1.0'
}

if ($null -eq $detail.data -or [string]::IsNullOrWhiteSpace($detail.data.attach_url)) {
    throw "Announcement attachment was not found for $ArtCode"
}

$resolvedOutput = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputPath)
$parent = Split-Path -Parent $resolvedOutput
if ($parent -and -not (Test-Path -LiteralPath $parent)) {
    New-Item -ItemType Directory -Path $parent -Force | Out-Null
}

Invoke-WebRequest -Uri $detail.data.attach_url -OutFile $resolvedOutput -UseBasicParsing -TimeoutSec 120 -Headers @{
    'User-Agent' = 'stock-research/1.0'
}

[ordered]@{
    art_code = $detail.data.art_code
    title = $detail.data.notice_title
    notice_date = $detail.data.notice_date
    source_url = $detail.data.attach_url
    saved_path = $resolvedOutput
    retrieved_at = (Get-Date).ToString('yyyy-MM-dd HH:mm:ss zzz')
} | ConvertTo-Json | Set-Content -LiteralPath "$resolvedOutput.source.json" -Encoding UTF8

Write-Output $resolvedOutput
