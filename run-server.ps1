param(
    [int]$Port = 4173,
    [switch]$NoBrowser
)

$root = $PSScriptRoot
$python = Get-Command python -ErrorAction SilentlyContinue

if (-not $python) {
    $python = Get-Command py -ErrorAction SilentlyContinue
}

if (-not $python) {
    Write-Error "Python을 찾을 수 없습니다. Python을 설치한 뒤 다시 실행해 주세요."
    exit 1
}

$url = "http://127.0.0.1:$Port/"
$timetableUrl = "${url}timetable.html"

try {
    $response = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 2
    $timetableResponse = Invoke-WebRequest -Uri $timetableUrl -UseBasicParsing -TimeoutSec 2
    if ($response.StatusCode -eq 200 -and $timetableResponse.StatusCode -eq 200) {
        Write-Host "이미 실행 중인 서버를 사용합니다: $url"
        if (-not $NoBrowser) {
            Start-Process $url
        }
        exit 0
    }
} catch {
}

Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue |
    ForEach-Object {
        $process = Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue
        if ($process -and $process.ProcessName -eq "python") {
            Stop-Process -Id $process.Id -Force
        }
    }

$arguments = @("-m", "http.server", "$Port", "--bind", "127.0.0.1", "--directory", $root)

if ($python.Name -eq "py.exe") {
    $arguments = @("-3") + $arguments
}

$server = Start-Process -FilePath $python.Source -ArgumentList $arguments -WorkingDirectory $root -WindowStyle Hidden -PassThru

for ($attempt = 0; $attempt -lt 20; $attempt++) {
    Start-Sleep -Milliseconds 250
    try {
        $response = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 2
        if ($response.StatusCode -eq 200) {
            Write-Host "축제 사이트 서버를 시작했습니다: $url"
            if (-not $NoBrowser) {
                Start-Process $url
            }
            exit 0
        }
    } catch {
    }
}

Write-Error "서버를 시작했지만 응답을 확인하지 못했습니다."
exit 1
