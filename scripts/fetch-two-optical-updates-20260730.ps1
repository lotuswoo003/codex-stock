[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$items = @(
    @{ Code = '300308'; ArtCode = 'AN202607281827401691'; Name = '20260728-h-share-offer-price.pdf' },
    @{ Code = '300308'; ArtCode = 'AN202607281827429093'; Name = '20260729-buyback-proposal.pdf' },
    @{ Code = '300308'; ArtCode = 'AN202607281827430032'; Name = '20260728-ir-record.pdf' },
    @{ Code = '300308'; ArtCode = 'AN202607301827498677'; Name = '20260730-h-share-listing.pdf' },
    @{ Code = '300308'; ArtCode = 'AN202607301827498678'; Name = '20260730-shareholding-change.pdf' }
)

$research = Join-Path $root 'companies\300308-innolight\data\research'
New-Item -ItemType Directory -Path $research -Force | Out-Null

foreach ($item in $items) {
    $output = Join-Path $research $item.Name
    & (Join-Path $PSScriptRoot 'fetch-announcement.ps1') -ArtCode $item.ArtCode -OutputPath $output
}

& (Join-Path $PSScriptRoot 'fetch-eastmoney.ps1') -Code '300308' -Market 'SZ' -OutputPath (Join-Path $root 'companies\300308-innolight\data\raw-eastmoney-20260730.json')
& (Join-Path $PSScriptRoot 'fetch-eastmoney.ps1') -Code '300502' -Market 'SZ' -OutputPath (Join-Path $root 'companies\300502-eoptolink\data\raw-eastmoney-20260730.json')

$hQuoteText = (Invoke-WebRequest -Uri 'https://qt.gtimg.cn/q=hk03308' -UseBasicParsing -TimeoutSec 30 -Headers @{
    'User-Agent' = 'stock-research/1.0'
}).Content
$hPayload = ($hQuoteText -split '="', 2)[1].TrimEnd('"', ';')
$hFields = $hPayload -split '~'
[ordered]@{
    security_code = '03308.HK'
    security_name = $hFields[1]
    close_hkd = [double]$hFields[3]
    previous_close_hkd = [double]$hFields[4]
    trade_time = $hFields[30]
    change_pct = [double]$hFields[32]
    total_shares = [double]$hFields[69]
    h_shares = [double]$hFields[70]
    quote_provider = 'Tencent public quote API'
    raw_response = $hQuoteText
} | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $root 'companies\300308-innolight\data\raw-tencent-hk03308-20260730.json') -Encoding UTF8
