<#
.SYNOPSIS
    Build a CA bundle from the Windows trust store.

.DESCRIPTION
    This machine runs Norton Antivirus, which intercepts TLS: it terminates HTTPS
    connections and re-signs them with "Norton Web/Mail Shield Root". Windows trusts that
    root, so browsers and PowerShell work fine - but pip, npm, huggingface_hub and requests
    all ship their own bundled certificate lists that do not contain it, so they fail with
    CERTIFICATE_VERIFY_FAILED.

    Exporting the Windows trust store to a PEM file and pointing those tools at it fixes
    every one of them without disabling verification anywhere.

    Re-run this if certificates change or Norton is reinstalled. The output is gitignored
    because it is specific to this machine.

.EXAMPLE
    .\scripts\setup_certs.ps1
#>

$repo = Split-Path -Parent $PSScriptRoot
$certDir = Join-Path $repo "certs"
$out = Join-Path $certDir "ca-bundle.pem"

New-Item -ItemType Directory -Force -Path $certDir | Out-Null

$sb = New-Object System.Text.StringBuilder
$count = 0

foreach ($store in @('Cert:\LocalMachine\Root', 'Cert:\CurrentUser\Root', 'Cert:\LocalMachine\CA')) {
    try {
        foreach ($cert in (Get-ChildItem $store -ErrorAction Stop)) {
            try {
                $b64 = [Convert]::ToBase64String($cert.RawData, 'InsertLineBreaks')
                [void]$sb.AppendLine("# Subject: $($cert.Subject)")
                [void]$sb.AppendLine("-----BEGIN CERTIFICATE-----")
                [void]$sb.AppendLine($b64)
                [void]$sb.AppendLine("-----END CERTIFICATE-----")
                $count++
            } catch { }
        }
    } catch { }
}

Set-Content -Path $out -Value $sb.ToString() -Encoding ascii
Write-Host "Exported $count certificates to $out" -ForegroundColor Green

# Point the package managers at it permanently.
$venvPython = Join-Path $repo "backend\.venv\Scripts\python.exe"
if (Test-Path $venvPython) {
    & $venvPython -m pip config set global.cert $out | Out-Null
    Write-Host "pip configured" -ForegroundColor DarkGray
}
if (Get-Command npm -ErrorAction SilentlyContinue) {
    npm config set cafile $out | Out-Null
    Write-Host "npm configured" -ForegroundColor DarkGray
}

Write-Host "For the current shell, also set:" -ForegroundColor DarkGray
Write-Host "  `$env:SSL_CERT_FILE = '$out'" -ForegroundColor DarkGray
Write-Host "  `$env:NODE_EXTRA_CA_CERTS = '$out'" -ForegroundColor DarkGray
