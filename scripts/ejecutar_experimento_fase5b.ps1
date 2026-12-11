<# Reanuda exclusivamente experimentos privados. No activa índices ni usa el LLM. #>
$ErrorActionPreference = 'Stop'
$proyectoRag = Split-Path -Parent $PSScriptRoot
Push-Location -LiteralPath $proyectoRag
try {
    $pythonRag = Join-Path $proyectoRag '.venv\Scripts\python.exe'
    foreach ($faseRag in @('preparar', 'small', 'base')) {
        & $pythonRag -X utf8 -B scripts/experimento_fase5b.py --fase $faseRag
        if ($LASTEXITCODE -ne 0) { throw "Fallo en $faseRag. Se conservan los checkpoints." }
    }
    & $pythonRag -X utf8 -B scripts/reranking_fase5b.py
    if ($LASTEXITCODE -ne 0) { throw 'Fallo en reranking. Se conservan los checkpoints.' }
} finally {
    Pop-Location
}
