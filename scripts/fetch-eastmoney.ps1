[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidatePattern('^\d{6}$')]
    [string]$Code,

    [ValidateSet('SH', 'SZ')]
    [string]$Market = 'SH',

    [string]$OutputPath
)

$ErrorActionPreference = 'Stop'
$marketId = if ($Market -eq 'SH') { '1' } else { '0' }
$secuCode = "$Code.$Market"
$emCode = "$Market$Code"
$filter = [Uri]::EscapeDataString("(SECUCODE=`"$secuCode`")")
$securityFilter = [Uri]::EscapeDataString("(SECURITY_CODE=`"$Code`")")

function Invoke-JsonRequest {
    param([Parameter(Mandatory = $true)][string]$Uri)

    Invoke-RestMethod -Uri $Uri -TimeoutSec 30 -Headers @{
        'User-Agent' = 'stock-research/1.0'
    }
}

$quoteFields = 'f43,f44,f45,f46,f47,f48,f57,f58,f60,f86,f116,f117,f162,f167,f168,f170'
$quoteUri = "https://push2.eastmoney.com/api/qt/stock/get?secid=$marketId.$Code&fields=$quoteFields"
$epoch = [DateTime]'1970-01-01T00:00:00Z'
try {
    $quoteRaw = (Invoke-JsonRequest -Uri $quoteUri).data
    if ($null -eq $quoteRaw) {
        throw "Quote API returned no data for $secuCode"
    }

    $quote = [ordered]@{
        security_code       = $secuCode
        security_name       = $quoteRaw.f58
        trade_time          = $epoch.AddSeconds([double]$quoteRaw.f86).ToLocalTime().ToString('yyyy-MM-dd HH:mm:ss zzz')
        close_cny           = $quoteRaw.f43 / 100
        open_cny            = $quoteRaw.f46 / 100
        high_cny            = $quoteRaw.f44 / 100
        low_cny             = $quoteRaw.f45 / 100
        previous_close_cny  = $quoteRaw.f60 / 100
        change_pct          = $quoteRaw.f170 / 100
        volume_shares       = $quoteRaw.f47 * 100
        turnover_cny        = $quoteRaw.f48
        market_cap_cny      = $quoteRaw.f116
        float_market_cap_cny = $quoteRaw.f117
        provider_pe         = $quoteRaw.f162 / 100
        provider_pb         = $quoteRaw.f167 / 100
        turnover_rate_pct   = $quoteRaw.f168 / 100
        quote_provider      = 'Eastmoney public web API'
    }
}
catch {
    $tencentPrefix = if ($Market -eq 'SH') { 'sh' } else { 'sz' }
    $tencentUri = "https://qt.gtimg.cn/q=$tencentPrefix$Code"
    $tencentText = (Invoke-WebRequest -Uri $tencentUri -UseBasicParsing -TimeoutSec 30 -Headers @{
        'User-Agent' = 'stock-research/1.0'
    }).Content
    $payload = ($tencentText -split '="', 2)[1].TrimEnd('"', ';')
    $fields = $payload -split '~'
    if ($fields.Count -lt 47) {
        throw "Both Eastmoney and Tencent quote APIs failed for $secuCode"
    }

    $quote = [ordered]@{
        security_code       = $secuCode
        security_name       = $fields[1]
        trade_time          = [DateTime]::ParseExact($fields[30], 'yyyyMMddHHmmss', $null).ToString('yyyy-MM-dd HH:mm:ss')
        close_cny           = [double]$fields[3]
        open_cny            = [double]$fields[5]
        high_cny            = [double]$fields[33]
        low_cny             = [double]$fields[34]
        previous_close_cny  = [double]$fields[4]
        change_pct          = [double]$fields[32]
        volume_shares       = [double]$fields[36] * 100
        turnover_cny        = [double]$fields[37] * 10000
        market_cap_cny      = [double]$fields[45] * 100000000
        float_market_cap_cny = [double]$fields[44] * 100000000
        provider_pe         = [double]$fields[39]
        provider_pb         = [double]$fields[46]
        turnover_rate_pct   = [double]$fields[38]
        float_shares        = [double]$fields[72]
        total_shares        = [double]$fields[73]
        quote_provider      = 'Tencent public quote API fallback'
    }
}

$financeUri = "https://datacenter.eastmoney.com/securities/api/data/v1/get?reportName=RPT_F10_FINANCE_MAINFINADATA&columns=ALL&filter=$filter&pageNumber=1&pageSize=20&sortTypes=-1&sortColumns=REPORT_DATE"
$financeRaw = (Invoke-JsonRequest -Uri $financeUri).result.data
$financials = @($financeRaw | ForEach-Object {
    [ordered]@{
        report_date                 = $_.REPORT_DATE
        notice_date                 = $_.NOTICE_DATE
        report_type                 = $_.REPORT_TYPE
        eps_cny                     = $_.EPSJB
        bps_cny                     = $_.BPS
        parent_equity_cny           = if ($null -ne $_.BPS -and $null -ne $_.TOTAL_SHARE) { $_.BPS * $_.TOTAL_SHARE } else { $null }
        revenue_cny                 = $_.TOTALOPERATEREVE
        parent_net_profit_cny       = $_.PARENTNETPROFIT
        deducted_net_profit_cny     = $_.KCFJCXSYJLR
        operating_cash_flow_cny     = $_.NETCASH_OPERATE_PK
        investing_cash_flow_cny     = $_.NETCASH_INVEST_PK
        financing_cash_flow_cny     = $_.NETCASH_FINANCE_PK
        gross_margin_pct            = $_.XSMLL
        weighted_roe_pct            = $_.ROEJQ
        debt_asset_pct              = $_.ZCFZL
        current_ratio               = $_.LD
        quick_ratio                 = $_.SD
        provider_interest_debt_pct  = $_.INTEREST_DEBT_RATIO
        interest_coverage           = $_.INTSTCOVRATE
        total_shares                = $_.TOTAL_SHARE
    }
})

$balanceUri = "https://datacenter-web.eastmoney.com/api/data/v1/get?reportName=RPT_DMSK_FN_BALANCE&columns=ALL&filter=$securityFilter&pageNumber=1&pageSize=20&sortTypes=-1&sortColumns=REPORT_DATE"
$balanceRaw = (Invoke-JsonRequest -Uri $balanceUri).result.data
$balanceSheets = @($balanceRaw | ForEach-Object {
    [ordered]@{
        report_date            = $_.REPORT_DATE
        notice_date            = $_.NOTICE_DATE
        total_assets_cny       = $_.TOTAL_ASSETS
        fixed_assets_cny       = $_.FIXED_ASSET
        cash_cny               = $_.MONETARYFUNDS
        accounts_receivable_cny = $_.ACCOUNTS_RECE
        inventory_cny          = $_.INVENTORY
        total_liabilities_cny  = $_.TOTAL_LIABILITIES
        accounts_payable_cny   = $_.ACCOUNTS_PAYABLE
        total_equity_cny       = $_.TOTAL_EQUITY
        debt_asset_pct         = $_.DEBT_ASSET_RATIO
        current_ratio          = if ($null -ne $_.CURRENT_RATIO) { $_.CURRENT_RATIO / 100 } else { $null }
    }
})

$businessUri = "https://emweb.securities.eastmoney.com/PC_HSF10/BusinessAnalysis/PageAjax?code=$emCode"
$businessRaw = Invoke-JsonRequest -Uri $businessUri
$segments = @($businessRaw.zygcfx | Where-Object { $_.MAINOP_TYPE -eq '2' } | ForEach-Object {
    [ordered]@{
        report_date       = $_.REPORT_DATE
        product           = $_.ITEM_NAME
        revenue_cny       = $_.MAIN_BUSINESS_INCOME
        revenue_share_pct = $_.MBI_RATIO * 100
        cost_cny          = $_.MAIN_BUSINESS_COST
        gross_profit_cny  = $_.MAIN_BUSINESS_RPOFIT
        gross_margin_pct  = $_.GROSS_RPOFIT_RATIO * 100
    }
})

$announcementUri = "https://np-anotice-stock.eastmoney.com/api/security/ann?sr=-1&page_size=30&page_index=1&ann_type=A&client_source=web&stock_list=$Code"
$announcementRaw = (Invoke-JsonRequest -Uri $announcementUri).data.list
$announcements = @($announcementRaw | ForEach-Object {
    [ordered]@{
        notice_date = $_.notice_date
        title       = $_.title
        art_code    = $_.art_code
        detail_url  = "https://data.eastmoney.com/notices/detail/$Code/$($_.art_code).html"
    }
})

$result = [ordered]@{
    generated_at  = (Get-Date).ToString('yyyy-MM-dd HH:mm:ss zzz')
    provider      = 'Eastmoney public web APIs'
    quote         = $quote
    financials    = $financials
    balance_sheets = $balanceSheets
    segments      = $segments
    announcements = $announcements
}

$json = $result | ConvertTo-Json -Depth 10
if ([string]::IsNullOrWhiteSpace($OutputPath)) {
    $json
    return
}

$resolvedOutput = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputPath)
$parent = Split-Path -Parent $resolvedOutput
if ($parent -and -not (Test-Path -LiteralPath $parent)) {
    New-Item -ItemType Directory -Path $parent -Force | Out-Null
}
$json | Set-Content -LiteralPath $resolvedOutput -Encoding UTF8
Write-Output $resolvedOutput
