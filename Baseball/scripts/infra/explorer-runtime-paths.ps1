# Resolve the same installed runtimes used by the Explorer service.
. (Join-Path $PSScriptRoot 'common.ps1')

@{
    node = Join-Path $script:RuntimesRoot ($script:Versions.Node.InstallDirectory + '\node.exe')
    python = Join-Path $script:RuntimesRoot ($script:Versions.ExplorerPython.InstallDirectory + '\python.exe')
    pythonVersion = $script:Versions.ExplorerPython.Version
} | ConvertTo-Json -Compress
