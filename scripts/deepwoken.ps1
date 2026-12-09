$project = Split-Path -Parent $PSScriptRoot
$runtime = Join-Path $env:USERPROFILE '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
$managedPython = Join-Path $project '.venv/Scripts/python.exe'
$python = if (Test-Path -LiteralPath $managedPython) { $managedPython } elseif (Test-Path -LiteralPath $runtime) {
    $runtime
} else { 'python' }
$paths = @((Join-Path $project 'src'), (Join-Path $project '.local-deps'), $env:PYTHONPATH) | Where-Object { $_ }
$previous = $env:PYTHONPATH
try {
    $env:PYTHONPATH = $paths -join [IO.Path]::PathSeparator
    & $python -m deepwoken --root $project @args
    $code = $LASTEXITCODE
} finally {
    $env:PYTHONPATH = $previous
}
exit $code
