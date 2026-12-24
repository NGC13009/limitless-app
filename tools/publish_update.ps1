#Requires -Version 7.0
<#
.SYNOPSIS
    将当前版本的 APK 与 version 文件发布到更新服务器。

.DESCRIPTION
    发布前依次检查：
      1. version.properties 与 dist/Limitless-<版本>.apk 一致（有 aapt2 时额外校验 badging）；
      2. dist/version 的版本号、APK 文件名与当前版本一致；
      3. 服务器上的 version 版本严格小于本地版本，防止忘记递增版本号。
    校验通过后先上传 APK，再把 version 传到 version.part，远端校验两者
    SHA-256 后原子替换 version。

.PARAMETER Notes
    可选。按当前版本重写 dist/version（UTF-8 无 BOM、LF）：第一行 v<版本>，
    第二行 APK 文件名，其余行为本次更新说明。

.PARAMETER Server
    SSH 登录目标，默认 root@limitless.net.cn。

.PARAMETER RemoteDir
    服务器更新目录，默认 /www/wwwroot/limitless.net.cn/forDown/LAPP。

.PARAMETER DryRun
    只做本地与服务器版本检查，不上传。

.EXAMPLE
    pwsh tools/publish_update.ps1

.EXAMPLE
    pwsh tools/publish_update.ps1 -Notes "修复输入框无法输入的问题"

.EXAMPLE
    pwsh tools/publish_update.ps1 -DryRun
#>
[CmdletBinding()]
param(
    [string]$Notes,
    [string]$Server = 'root@limitless.net.cn',
    [string]$RemoteDir = '/www/wwwroot/limitless.net.cn/forDown/LAPP',
    [string]$Root = (Split-Path -Parent $PSScriptRoot),
    [switch]$DryRun
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Read-VersionProperties {
    param([string]$Path)

    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) {
        throw "找不到版本文件：$Path"
    }
    $values = @{}
    foreach ($line in [System.IO.File]::ReadAllLines($Path, [System.Text.Encoding]::UTF8)) {
        $trimmed = $line.Trim()
        if ($trimmed.Length -eq 0 -or $trimmed.StartsWith('#')) {
            continue
        }
        $index = $trimmed.IndexOf('=')
        if ($index -lt 1) {
            continue
        }
        $values[$trimmed.Substring(0, $index).Trim()] = $trimmed.Substring($index + 1).Trim()
    }
    $code = $values['VERSION_CODE']
    $name = $values['VERSION_NAME']
    if ($code -notmatch '^[0-9]+$' -or $name -notmatch '^[0-9]+(\.[0-9]+)*$') {
        throw "version.properties 缺少合法的 VERSION_CODE / VERSION_NAME"
    }
    return [pscustomobject]@{ Code = $code; Name = $name }
}

function ConvertTo-NormalizedVersion {
    param([string]$Value)

    if ($null -eq $Value) {
        return $null
    }
    $text = $Value.Trim().TrimStart([char]0xFEFF).Trim()
    if ($text.StartsWith('v') -or $text.StartsWith('V')) {
        $text = $text.Substring(1)
    }
    if ($text -notmatch '^[0-9]+(\.[0-9]+)*$') {
        return $null
    }
    return $text
}

# 点分版本号按数字段比较，语义与 UpdateInfo.compareVersions 一致：
# 返回正数表示 Left 更新，0 表示相等，负数表示 Right 更新。
function Compare-NumericVersion {
    param([string]$Left, [string]$Right)

    $leftParts = $Left.Split('.')
    $rightParts = $Right.Split('.')
    $count = [Math]::Max($leftParts.Count, $rightParts.Count)
    for ($i = 0; $i -lt $count; $i++) {
        $a = if ($i -lt $leftParts.Count) {
            $leftParts[$i].TrimStart([char[]]'0')
        } else {
            ''
        }
        $b = if ($i -lt $rightParts.Count) {
            $rightParts[$i].TrimStart([char[]]'0')
        } else {
            ''
        }
        if ($a.Length -ne $b.Length) {
            return [Math]::Sign($a.Length - $b.Length)
        }
        $compared = [string]::CompareOrdinal($a, $b)
        if ($compared -ne 0) {
            return [Math]::Sign($compared)
        }
    }
    return 0
}

function Write-VersionFile {
    param(
        [string]$Path,
        [string]$VersionName,
        [string]$ApkName,
        [string]$Body
    )

    $lines = @("v$VersionName", $ApkName)
    if (-not [string]::IsNullOrWhiteSpace($Body)) {
        $normalized = $Body.Trim().Replace("`r`n", "`n").Replace("`r", "`n")
        $lines += $normalized.Split([char]"`n")
    }
    $text = ($lines -join "`n") + "`n"
    [System.IO.File]::WriteAllText($Path, $text, [System.Text.UTF8Encoding]::new($false))
}

function Assert-LocalVersionFile {
    param(
        [string]$Path,
        [string]$VersionName,
        [string]$ApkName
    )

    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) {
        throw "找不到 $Path。请先编辑该文件（第一行 v<版本>，第二行 APK 文件名，其余行为更新说明），或运行时传 -Notes `"更新说明`"。"
    }
    $text = [System.IO.File]::ReadAllText($Path, [System.Text.Encoding]::UTF8)
    if ($text.Length -gt 0 -and $text[0] -eq [char]0xFEFF) {
        $text = $text.Substring(1)
    }
    $lines = [regex]::Split($text, "\r\n|\n|\r")
    if ($lines.Count -lt 2) {
        throw "$Path 格式错误：至少需要两行（版本号、APK 文件名）。"
    }
    $fileVersion = ConvertTo-NormalizedVersion $lines[0]
    $expectedVersion = ConvertTo-NormalizedVersion $VersionName
    if ($fileVersion -ne $expectedVersion) {
        throw "$Path 第一行版本（$($lines[0].Trim())）与 version.properties 的 VERSION_NAME（$VersionName）不一致；请更新 $Path，或传 -Notes 重新生成。"
    }
    $fileApk = $lines[1].Trim().TrimStart([char]'/')
    if ($fileApk -ne $ApkName) {
        throw "$Path 第二行 APK 文件名（$fileApk）应为 $ApkName；请更新 $Path。"
    }
    if ($lines.Count -lt 3 -or
        [string]::IsNullOrWhiteSpace((($lines[2..($lines.Count - 1)]) -join "`n"))) {
        Write-Host "提示：$Path 第 3 行起没有更新说明。" -ForegroundColor DarkYellow
    }
}

function Test-ApkBadging {
    param(
        [string]$ApkPath,
        [string]$VersionCode,
        [string]$VersionName
    )

    $aapt2 = Get-Command aapt2 -ErrorAction SilentlyContinue
    if ($null -eq $aapt2) {
        Write-Host "未检测到 aapt2，跳过 APK badging 版本校验。" -ForegroundColor DarkYellow
        return
    }
    $badging = & $aapt2.Source dump badging $ApkPath 2>&1 | Out-String
    if ($LASTEXITCODE -ne 0) {
        throw "aapt2 dump badging 失败：$($badging.Trim())"
    }
    $codeOk = $badging -match ("versionCode='" + [regex]::Escape($VersionCode) + "'")
    $nameOk = $badging -match ("versionName='" + [regex]::Escape($VersionName) + "'")
    if (-not ($codeOk -and $nameOk)) {
        throw "APK 的 versionCode / versionName 与 version.properties 不一致；请重新运行 ./build.sh。"
    }
}

function Quote-Sh {
    param([string]$Value)

    return "'" + $Value.Replace("'", "'\''") + "'"
}

function Invoke-Ssh {
    param(
        [string]$Target,
        [string]$Command
    )

    $output = & ssh -o ConnectTimeout=15 -o LogLevel=ERROR $Target $Command 2>&1
    $exitCode = $LASTEXITCODE
    $text = ($output | ForEach-Object { $_.ToString() }) -join "`n"
    if ($exitCode -ne 0) {
        throw "ssh $Target 失败（退出码 $exitCode）：$($text.Trim())"
    }
    return $text
}

function Invoke-Scp {
    param(
        [string]$Source,
        [string]$Destination
    )

    & scp $Source $Destination
    if ($LASTEXITCODE -ne 0) {
        throw "scp 上传失败（退出码 $LASTEXITCODE）：$Source -> ${Destination}"
    }
}

function Get-RemoteVersion {
    param(
        [string]$Target,
        [string]$Directory
    )

    $quotedVersion = Quote-Sh "$Directory/version"
    $command = "if [ -f $quotedVersion ]; then cat $quotedVersion; else printf '__LIMITLESS_NO_VERSION__\n'; fi"
    $text = Invoke-Ssh -Target $Target -Command $command
    $firstLine = ([regex]::Split($text, "\r\n|\n|\r"))[0].Trim()
    if ($firstLine -eq '__LIMITLESS_NO_VERSION__') {
        return $null
    }
    $normalized = ConvertTo-NormalizedVersion $firstLine
    if ($null -eq $normalized) {
        throw "服务器 version 文件格式异常（第一行：$firstLine）；已中止发布。"
    }
    return $normalized
}

function Invoke-PublishUpdate {
    param(
        [string]$Root,
        [string]$Server,
        [string]$RemoteDir,
        [bool]$WriteNotes,
        [string]$Notes,
        [bool]$DryRun
    )

    $rootPath = (Resolve-Path -LiteralPath $Root).Path
    $version = Read-VersionProperties -Path (Join-Path $rootPath 'version.properties')
    $apkName = "Limitless-$($version.Name).apk"
    $distDir = Join-Path $rootPath 'dist'
    $apkPath = Join-Path $distDir $apkName
    $versionPath = Join-Path $distDir 'version'
    $remoteDir = $RemoteDir.TrimEnd('/')
    if ($remoteDir.Length -eq 0) {
        throw "RemoteDir 不能为空"
    }

    Write-Host "本地版本：v$($version.Name)（versionCode $($version.Code)）"

    if (-not (Test-Path -LiteralPath $apkPath -PathType Leaf)) {
        throw "找不到 $apkPath；请先修改 version.properties 并运行 ./build.sh。"
    }
    if ($WriteNotes) {
        Write-VersionFile -Path $versionPath -VersionName $version.Name `
            -ApkName $apkName -Body $Notes
        Write-Host "已写入 $versionPath"
    }
    Assert-LocalVersionFile -Path $versionPath -VersionName $version.Name -ApkName $apkName
    Test-ApkBadging -ApkPath $apkPath -VersionCode $version.Code -VersionName $version.Name

    $remoteVersion = Get-RemoteVersion -Target $Server -Directory $remoteDir
    if ($null -eq $remoteVersion) {
        Write-Host "服务器上尚无 version 文件，按首次发布继续。" -ForegroundColor DarkYellow
    } else {
        $compared = Compare-NumericVersion -Left $remoteVersion -Right $version.Name
        if ($compared -ge 0) {
            throw "服务器现有版本 v$remoteVersion 不小于本地版本 v$($version.Name)。请先递增 version.properties 的 VERSION_CODE / VERSION_NAME 并重新运行 ./build.sh。"
        }
        Write-Host "服务器版本 v$remoteVersion < 本地版本 v$($version.Name)，版本校验通过。"
    }

    if ($DryRun) {
        Write-Host "DryRun：跳过上传。"
        Write-Host "  将上传 $apkPath -> ${Server}:${remoteDir}/$apkName"
        Write-Host "  将上传 $versionPath -> ${Server}:${remoteDir}/version.part（校验后替换 version）"
        return
    }

    $apkHash = (Get-FileHash -LiteralPath $apkPath -Algorithm SHA256).Hash.ToLowerInvariant()
    $versionHash = (Get-FileHash -LiteralPath $versionPath -Algorithm SHA256).Hash.ToLowerInvariant()

    Write-Host "上传 APK：$apkName"
    Invoke-Scp -Source $apkPath -Destination "${Server}:${remoteDir}/${apkName}"
    Write-Host "上传 version 临时文件"
    Invoke-Scp -Source $versionPath -Destination "${Server}:${remoteDir}/version.part"

    $quotedDir = Quote-Sh $remoteDir
    $quotedApk = Quote-Sh $apkName
    $quotedPart = Quote-Sh 'version.part'
    $quotedVersion = Quote-Sh 'version'
    $finalizeCommand =
        "cd $quotedDir || exit 40; " +
        "a=`$(sha256sum -- $quotedApk | cut -d' ' -f1) || exit 41; " +
        "[ `"`$a`" = '$apkHash' ] || { echo APK_SHA256_MISMATCH >&2; exit 42; }; " +
        "v=`$(sha256sum -- $quotedPart | cut -d' ' -f1) || exit 43; " +
        "[ `"`$v`" = '$versionHash' ] || { echo VERSION_SHA256_MISMATCH >&2; exit 44; }; " +
        "mv -f -- $quotedPart $quotedVersion || exit 45; " +
        "echo __PUBLISHED__"
    Write-Host "服务器校验 SHA-256 并切换 version"
    $finalizeOutput = Invoke-Ssh -Target $Server -Command $finalizeCommand
    if ($finalizeOutput -notmatch '__PUBLISHED__') {
        throw "服务器校验结果异常：$($finalizeOutput.Trim())"
    }

    Write-Host "发布完成：v$($version.Name)" -ForegroundColor Green
    Write-Host "  服务器：${Server}:${remoteDir}/${apkName}"
    Write-Host "  版本文件：${Server}:${remoteDir}/version"
    Write-Host "  APK SHA-256：$apkHash"
    Write-Host "提示：客户端下次启动即可检测到更新；记得提交 git、推送 tag，并把 APK 复制到 /sdcard/Download/DSH-Go/。"
}

try {
    Invoke-PublishUpdate -Root $Root -Server $Server -RemoteDir $RemoteDir `
        -WriteNotes $PSBoundParameters.ContainsKey('Notes') -Notes $Notes `
        -DryRun $DryRun.IsPresent
} catch {
    Write-Host "发布失败：$($_.Exception.Message)" -ForegroundColor Red
    exit 1
}
