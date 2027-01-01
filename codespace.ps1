# Run the notebooks on the Codespace from the local VS Code.
#   .\codespace.ps1 up       start the Codespace, cluster and Jupyter, open localhost tunnels, print the kernel URL
#   .\codespace.ps1 status   what is running
#   .\codespace.ps1 down     close the tunnels and stop the Codespace
# Needs: GitHub CLI signed in (gh auth login --web --scopes codespace).
param(
    [Parameter(Position = 0)][ValidateSet("up", "status", "down", "_forward")][string]$Command = "status",
    [string]$Name = ""
)
$ErrorActionPreference = "Stop"
$Repo = "akhandchauhan/Spark-learning-practice"
$Gh = if (Get-Command gh -ErrorAction SilentlyContinue) { "gh" } else { "C:\Program Files\GitHub CLI\gh.exe" }
$Here = Split-Path -Parent $MyInvocation.MyCommand.Path
$State = Join-Path $env:LOCALAPPDATA "spark-practice"
New-Item -ItemType Directory -Force $State | Out-Null
$PidFile = Join-Path $State "forward.pid"
$Remote = "/workspaces/" + ($Repo -split "/")[1]

function Get-CodespaceName {
    $all = (& $Gh codespace list --json name,repository) -join "" | ConvertFrom-Json
    $n = @($all | Where-Object { $_.repository -eq $Repo })[0].name
    if (-not $n) { throw "No Codespace found for $Repo. Create one at github.com/codespaces." }
    return $n
}
function Get-CodespaceState($n) { ((& $Gh codespace view -c $n --json state) -join "" | ConvertFrom-Json).state }
function Test-Url($url) { try { (Invoke-WebRequest -UseBasicParsing -TimeoutSec 4 $url).StatusCode -eq 200 } catch { $false } }
function Get-ForwardPid {
    if (Test-Path $PidFile) { $p = [int](Get-Content $PidFile); if (Get-Process -Id $p -ErrorAction SilentlyContinue) { return $p } }
    return $null
}
function Stop-Forward {
    $p = Get-ForwardPid
    if ($p) { Stop-Process -Id $p -Force -ErrorAction SilentlyContinue }
    Get-CimInstance Win32_Process -Filter "Name='gh.exe'" | Where-Object { $_.CommandLine -match "ports forward" } |
        ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
    Remove-Item $PidFile -ErrorAction SilentlyContinue
}

switch ($Command) {
    "_forward" {   # hidden supervisor: keeps the tunnels alive, restarts them after sleep or a dropped connection
        $ErrorActionPreference = "Continue"
        while ($true) {
            & $Gh codespace ports forward 8888:8888 8080:8080 -c $Name 2>&1 | Out-Null
            Start-Sleep 5
        }
    }
    "up" {
        $Name = Get-CodespaceName
        Write-Host "Codespace: $Name ($(Get-CodespaceState $Name))"
        while ((Get-CodespaceState $Name) -eq "ShuttingDown") { Write-Host "  waiting for the previous shutdown to finish..."; Start-Sleep 5 }
        Write-Host "Starting Codespace, cluster and Jupyter (a cold start takes 1 to 2 minutes)..."
        foreach ($f in "start-cluster.sh", "start-jupyter.sh") {   # self-heal: ship the scripts, so no git pull is needed
            & $Gh codespace cp -e -c $Name (Join-Path $Here ".devcontainer\$f") "remote:$Remote/.devcontainer/$f" | Out-Null
        }
        & $Gh codespace cp -e -c $Name (Join-Path $Here "sparkcheck.py") "remote:$Remote/sparkcheck.py" | Out-Null   # the grader the remote kernel imports
        $out = & $Gh codespace ssh -c $Name -- "cd $Remote && sed -i 's/\r$//' .devcontainer/*.sh && (pip show jupyter-server >/dev/null 2>&1 || pip install -q jupyter-server nbconvert) && bash .devcontainer/start-cluster.sh && bash .devcontainer/start-jupyter.sh && cat ~/.jupyter_token"
        $out | ForEach-Object { Write-Host "  $_" }
        $token = ($out | Select-Object -Last 1).Trim()
        if ($token -notmatch "^[0-9a-f]{32}$") { throw "Could not read the Jupyter token. See the output above." }

        if (-not (Get-ForwardPid) -or -not (Test-Url "http://localhost:8888/api/status?token=$token")) {
            Stop-Forward
            $p = Start-Process -WindowStyle Hidden -PassThru -FilePath "powershell.exe" `
                -ArgumentList "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "`"$($MyInvocation.MyCommand.Path)`"", "_forward", "-Name", $Name
            $p.Id | Set-Content $PidFile
        }
        for ($i = 0; $i -lt 30 -and -not (Test-Url "http://localhost:8888/api/status?token=$token"); $i++) { Start-Sleep 1 }
        if (-not (Test-Url "http://localhost:8888/api/status?token=$token")) { throw "Tunnel to Jupyter did not come up." }
        Write-Host ""
        Write-Host "Ready."
        Write-Host "  VS Code kernel : Select Kernel > Existing Jupyter Server > http://127.0.0.1:8888/?token=$token"
        Write-Host "  Spark UI       : http://localhost:8080  (Running Applications > app name)"
    }
    "status" {
        $Name = Get-CodespaceName
        $state = Get-CodespaceState $Name
        Write-Host "Codespace : $Name ($state)"
        Write-Host ("Tunnels   : " + $(if (Get-ForwardPid) { "supervisor running" } else { "not running" }))
        Write-Host ("Jupyter   : " + $(if (Test-Url "http://localhost:8888/login") { "reachable on localhost:8888" } else { "not reachable" }))
        Write-Host ("Spark UI  : " + $(if (Test-Url "http://localhost:8080") { "reachable on localhost:8080" } else { "not reachable" }))
    }
    "down" {
        $Name = Get-CodespaceName
        Stop-Forward
        Write-Host "Tunnels closed. Stopping $Name ..."
        & $Gh codespace stop -c $Name
        while ((Get-CodespaceState $Name) -ne "Shutdown") { Start-Sleep 3 }
        Write-Host "Stopped."
    }
}
