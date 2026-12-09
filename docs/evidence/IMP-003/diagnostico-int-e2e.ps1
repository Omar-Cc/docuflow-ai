param(
    [string]$OutputPath = (Join-Path $PSScriptRoot 'diagnostico-int-e2e.json')
)

$ErrorActionPreference = 'Stop'

function Invoke-Probe {
    param([string]$Command, [string]$Arguments, [string]$VersionPattern)
    $tool = Get-Command $Command -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $tool) { return @{ status = 'MISSING'; version = $null } }
    $start = [System.Diagnostics.ProcessStartInfo]::new()
    $start.FileName = $tool.Source
    $start.Arguments = $Arguments
    $start.UseShellExecute = $false
    $start.CreateNoWindow = $true
    $start.RedirectStandardOutput = $true
    $start.RedirectStandardError = $true
    $process = [System.Diagnostics.Process]::new()
    $process.StartInfo = $start
    try {
        if (-not $process.Start()) { return @{ status = 'NOT_VERIFIED'; version = $null } }
        $stdout = $process.StandardOutput.ReadToEndAsync()
        $stderr = $process.StandardError.ReadToEndAsync()
        if (-not $process.WaitForExit(10000)) {
            $process.Kill()
            return @{ status = 'TIMEOUT'; version = $null }
        }
        $null = $stderr.GetAwaiter().GetResult()
        $value = [regex]::Match($stdout.GetAwaiter().GetResult(), $VersionPattern).Value
        $status = if ($process.ExitCode -eq 0 -and $value) { 'PASS' } else { 'NOT_VERIFIED' }
        return @{ status = $status; version = if ($value) { $value } else { $null }; exitCode = $process.ExitCode }
    } catch {
        return @{ status = 'NOT_VERIFIED'; reason = $_.Exception.GetType().Name }
    } finally {
        $process.Dispose()
    }
}

function Find-Executable {
    param([string]$Name, [string[]]$Roots)
    $candidates = @()
    $onPath = Get-Command $Name -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($onPath) { $candidates += $onPath.Source }
    foreach ($base in $Roots) {
        if ($base -and (Test-Path -LiteralPath $base -PathType Container)) {
            $direct = Join-Path $base $Name
            if (Test-Path -LiteralPath $direct -PathType Leaf) { $candidates += $direct }
            $candidates += @(Get-ChildItem -LiteralPath $base -Filter $Name -File -Recurse -ErrorAction SilentlyContinue |
                Select-Object -First 3 -ExpandProperty FullName)
        }
    }
    if ($candidates.Count -eq 0) { return @{ status = 'MISSING'; version = $null } }
    $item = Get-Item -LiteralPath $candidates[0] -ErrorAction SilentlyContinue
    $match = [regex]::Match([string]$item.VersionInfo.ProductVersion, '\d+\.\d+(?:\.\d+){0,3}')
    return @{ status = 'PRESENT_FUNCTION_NOT_VERIFIED'; version = if ($match.Success) { $match.Value } else { $null } }
}

function Find-ExtensionMetadata {
    param([string]$UserData)
    $seen = $false
    foreach ($profile in @(Get-ChildItem -LiteralPath $UserData -Directory -ErrorAction SilentlyContinue |
        Where-Object Name -Match '^(Default|Profile \d+)$')) {
        $extensions = Join-Path $profile.FullName 'Extensions'
        foreach ($manifest in @(Get-ChildItem -LiteralPath $extensions -Filter 'manifest.json' -File -Recurse -ErrorAction SilentlyContinue)) {
            # Report presence only. Do not export browser profile data.
            if (Select-String -LiteralPath $manifest.FullName -Pattern 'uipath' -Quiet -ErrorAction SilentlyContinue) {
                $seen = $true
                break
            }
        }
        if ($seen) { break }
    }
    return @{ status = if ($seen) { 'METADATA_FOUND_ENABLEMENT_NOT_VERIFIED' } else { 'NOT_OBSERVED_MANUAL_CHECK' } }
}

function Find-PackageCache {
    param([string[]]$PackageNames)
    $cache = Join-Path $env:USERPROFILE '.nuget\packages'
    $versions = @()
    foreach ($package in $PackageNames) {
        $path = Join-Path $cache $package
        $versions += @(Get-ChildItem -LiteralPath $path -Directory -ErrorAction SilentlyContinue |
            Select-Object -ExpandProperty Name | Where-Object { $_ -match '^[0-9]+(\.[0-9]+){1,3}$' })
    }
    return @{ status = if ($versions.Count) { 'CACHED_EXECUTION_NOT_VERIFIED' } else { 'NOT_OBSERVED_MANUAL_CHECK' }
              versions = @($versions | Sort-Object -Unique) }
}

function Test-Ports {
    param([int[]]$Ports)
    $result = [ordered]@{}
    $listeners = Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue
    foreach ($p in $Ports) {
        $hits = @($listeners | Where-Object { $_.LocalPort -eq $p })
        $result["port_$p"] = if ($hits.Count -gt 0) { 'IN_USE' } else { 'FREE' }
    }
    return $result
}

function Test-HttpsHosts {
    param([string[]]$Hosts)
    $result = [ordered]@{}
    foreach ($h in $Hosts) {
        try {
            $r = Test-NetConnection -ComputerName $h -Port 443 -WarningAction SilentlyContinue
            $result[$h] = if ($r.TcpTestSucceeded) { 'PASS' } else { 'FAIL' }
        } catch {
            $result[$h] = 'NOT_VERIFIED'
        }
    }
    return $result
}

function Test-DotEnvPresence {
    $envFile = Join-Path (Resolve-Path (Join-Path $PSScriptRoot '..\..\..')) '.env'
    if (-not (Test-Path -LiteralPath $envFile -PathType Leaf)) {
        return @{ exists = $false; keys = @{} }
    }
    $keys = [ordered]@{}
    foreach ($line in (Get-Content -LiteralPath $envFile -Encoding UTF8)) {
        if ($line -match '^\s*([A-Z0-9_]+)\s*=(.*)$') {
            $k = $Matches[1]
            $v = $Matches[2].Trim()
            $keys[$k] = if ([string]::IsNullOrWhiteSpace($v)) { 'EMPTY' } else { 'SET' }
        }
    }
    return @{ exists = $true; keys = $keys }
}

$os = Get-CimInstance Win32_OperatingSystem -ErrorAction SilentlyContinue
$cpu = Get-CimInstance Win32_Processor -ErrorAction SilentlyContinue | Select-Object -First 1
$cs = Get-CimInstance Win32_ComputerSystem -ErrorAction SilentlyContinue
$drives = @(Get-PSDrive -PSProvider FileSystem -ErrorAction SilentlyContinue | ForEach-Object {
    [ordered]@{
        name = $_.Name
        freeGB = [math]::Round($_.Free / 1GB, 2)
        totalGB = [math]::Round(($_.Used + $_.Free) / 1GB, 2)
    }
})

$uipathRoots = @(
    (Join-Path $env:ProgramFiles 'UiPath'),
    (Join-Path $env:LOCALAPPDATA 'Programs\UiPath'),
    (Join-Path $env:LOCALAPPDATA 'UiPath')
)

$report = [ordered]@{
    observedAtUtc = [DateTimeOffset]::UtcNow.ToString('o')
    scope = 'INT/E2E local diagnostic (read-only, sanitized); confirm license/extension/HTML run separately'
    windows = [ordered]@{
        caption = if ($os) { $os.Caption } else { $null }
        version = [Environment]::OSVersion.Version.ToString()
        architecture = if ($os) { $os.OSArchitecture } else { $null }
        powershellVersion = $PSVersionTable.PSVersion.ToString()
    }
    hardware = [ordered]@{
        cpuCores = if ($cpu) { $cpu.NumberOfCores } else { $null }
        cpuLogical = if ($cpu) { $cpu.NumberOfLogicalProcessors } else { $null }
        totalRamGB = if ($os) { [math]::Round($os.TotalVisibleMemorySize / 1MB, 2) } else { $null }
        freeRamGB = if ($os) { [math]::Round($os.FreePhysicalMemory / 1MB, 2) } else { $null }
        hypervisorPresent = if ($cs) { [bool]$cs.HypervisorPresent } else { $null }
        drives = $drives
    }
    git = Invoke-Probe 'git.exe' '--version' '\d+\.\d+\.\d+'
    githubCli = Invoke-Probe 'gh.exe' '--version' '\d+\.\d+\.\d+'
    dockerDesktop = Find-Executable 'Docker Desktop.exe' @((Join-Path $env:ProgramFiles 'Docker\Docker'))
    dockerClient = Invoke-Probe 'docker.exe' '--version' '\d+\.\d+\.\d+'
    dockerEngine = Invoke-Probe 'docker.exe' 'version --format "{{.Server.Version}}"' '\d+\.\d+\.\d+'
    dockerCompose = Invoke-Probe 'docker.exe' 'compose version --short' '\d+\.\d+\.\d+(?:-[\w.]+)?'
    wsl = Invoke-Probe 'wsl.exe' '--version' '\d+\.\d+\.\d+'
    ports = Test-Ports @(3000, 3001, 5678, 8000, 8080, 8081, 9090)
    browsers = [ordered]@{
        chrome = Find-Executable 'chrome.exe' @((Join-Path $env:ProgramFiles 'Google\Chrome\Application'), (Join-Path ${env:ProgramFiles(x86)} 'Google\Chrome\Application'))
        edge = Find-Executable 'msedge.exe' @((Join-Path ${env:ProgramFiles(x86)} 'Microsoft\Edge\Application'), (Join-Path $env:ProgramFiles 'Microsoft\Edge\Application'))
    }
    uipathStudio = Find-Executable 'UiPath.Studio.exe' $uipathRoots
    uipathAssistant = Find-Executable 'UiPath.Assistant.exe' $uipathRoots
    uipathRobot = Find-Executable 'UiRobot.exe' $uipathRoots
    attendedLicense = 'MANUAL_CHECK_REQUIRED'
    chromeExtension = Find-ExtensionMetadata (Join-Path $env:LOCALAPPDATA 'Google\Chrome\User Data')
    edgeExtension = Find-ExtensionMetadata (Join-Path $env:LOCALAPPDATA 'Microsoft\Edge\User Data')
    uiAutomation = Find-PackageCache @('uipath.uiautomation.activities')
    httpActivities = Find-PackageCache @('uipath.webapi.activities', 'uipath.integrationservice.activities')
    dotenv = Test-DotEnvPresence
    httpsConnectivity = Test-HttpsHosts @('generativelanguage.googleapis.com', 'api.resend.com', 'github.com', 'ghcr.io', 'registry-1.docker.io', 'cloud.uipath.com')
    localHtmlUiAutomation = 'NOT_RUN'
    liveHttpActivities = 'NOT_RUN'
}

# Preserve earlier evidence. Use a new OutputPath for additional runs.
$stream = [System.IO.File]::Open($OutputPath, [System.IO.FileMode]::CreateNew)
try {
    $encoding = [System.Text.UTF8Encoding]::new($false)
    $bytes = $encoding.GetBytes(($report | ConvertTo-Json -Depth 6) + [Environment]::NewLine)
    $stream.Write($bytes, 0, $bytes.Length)
} finally {
    $stream.Dispose()
}
Write-Output 'Sanitized INT/E2E diagnostic written. License, extension enablement, GitHub repo access and HTML run require separate evidence.'
