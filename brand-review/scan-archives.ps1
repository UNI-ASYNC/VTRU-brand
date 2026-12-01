$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression.FileSystem
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$sha = [System.Security.Cryptography.SHA256]::Create()
try {
    $result = foreach ($file in Get-ChildItem -LiteralPath $root -File -Recurse -Filter '*.zip' -Force | Where-Object { $_.FullName -notmatch '[\\/]\.git[\\/]' -and $_.FullName -notmatch '[\\/]brand-review[\\/]' }) {
        $relative = $file.FullName.Substring($root.Length + 1).Replace('\', '/')
        $zip = [System.IO.Compression.ZipFile]::OpenRead($file.FullName)
        try {
            foreach ($entry in $zip.Entries) {
                if (-not $entry.Name) { continue }
                $stream = $entry.Open()
                try { $hash = [BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-', '').ToLowerInvariant() }
                finally { $stream.Dispose() }
                [PSCustomObject]@{ archive = $relative; member = $entry.FullName; bytes = $entry.Length; sha256 = $hash }
            }
        } finally { $zip.Dispose() }
    }
    ConvertTo-Json -InputObject @($result) -Depth 4 -Compress
} finally { $sha.Dispose() }
