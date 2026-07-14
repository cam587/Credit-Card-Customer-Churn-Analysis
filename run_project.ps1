$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Python = "C:\Users\colin\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"

Set-Location $Root
$env:MPLCONFIGDIR = Join-Path $Root ".matplotlib"
& $Python "src\run_analysis.py"

$env:JUPYTER_PATH = Join-Path $Root ".jupyter\share\jupyter"
& $Python "src\build_notebook.py"

& $Python "tests\test_project_outputs.py"
