param([ValidateSet("start", "model")] [string] $Action)
$ErrorActionPreference = "Stop"
$env:PYTHONUTF8 = "1"
$python = ".venv\Scripts\python.exe"
$marker = ".venv\jv-installed"

try {
    $stamp = (Get-FileHash -LiteralPath "pyproject.toml" -Algorithm SHA256).Hash + "|" + $PWD.Path
    if (!(Test-Path -LiteralPath $python) -or !(Test-Path -LiteralPath $marker) -or
        ([string](Get-Content -LiteralPath $marker -Raw -Encoding UTF8)).Trim() -cne $stamp) {
        $version = "0.8.22"
        $uv = ".uv\$version\uv.exe"
        if (!(Test-Path -LiteralPath $uv)) {
            Write-Host "Installing uv $version ..."
            [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
            $folder = New-Item -ItemType Directory -Force -Path ".uv\$version"
            $release = Invoke-RestMethod "https://pypi.org/pypi/uv/$version/json" -TimeoutSec 60
            $wheel = $release.urls | Where-Object { $_.filename -like "*-win_amd64.whl" }
            if (!$wheel) { throw "Windows package unavailable" }
            Invoke-WebRequest -UseBasicParsing -Uri $wheel.url -OutFile ".uv\uv.zip" -TimeoutSec 300
            if ((Get-FileHash ".uv\uv.zip" -Algorithm SHA256).Hash -ne $wheel.digests.sha256) {
                throw "Incomplete uv download"
            }
            Expand-Archive -LiteralPath ".uv\uv.zip" -DestinationPath ".uv\package" -Force
            Get-ChildItem ".uv\package" -Filter uv.exe -Recurse | Copy-Item -Destination $folder.FullName
        }
        Write-Host "Installing Python 3.11 and Jyotish Vidya ..."
        & $uv venv --managed-python --python 3.11 --allow-existing .venv
        if ($LASTEXITCODE) { throw "Python setup failed" }
        & $uv pip install --python $python -e .
        if ($LASTEXITCODE) { throw "App setup failed" }
        Set-Content -LiteralPath $marker -Value $stamp -Encoding UTF8
    }
    & $python -m jyotish_vidya.launcher $Action
    exit $LASTEXITCODE
} catch {
    $message = "इंस्टॉल नहीं हुआ। इंटरनेट और खाली जगह जाँचें। फ़ोल्डर निकालकर फिर कोशिश करें।`nInstallation failed. Check internet and free space. Extract the folder and try again."
    Write-Host $message
    Add-Type -AssemblyName System.Windows.Forms
    [void][System.Windows.Forms.MessageBox]::Show($message, "Jyotish Vidya")
    exit 1
}
