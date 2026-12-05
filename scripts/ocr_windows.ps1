<# OCR local con los idiomas YA instalados de Windows. Sin red ni instalación. #>
param(
    [string]$Entrada,
    [string]$Salida,
    [string]$Lista,
    [string]$Idioma = 'es-ES'
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
[Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime] | Out-Null
[Windows.Storage.Streams.IRandomAccessStream,Windows.Storage.Streams,ContentType=WindowsRuntime] | Out-Null
[Windows.Graphics.Imaging.BitmapDecoder,Windows.Graphics.Imaging,ContentType=WindowsRuntime] | Out-Null
[Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime] | Out-Null
[Windows.Globalization.Language,Windows.Globalization,ContentType=WindowsRuntime] | Out-Null
$puente = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and
    $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
} | Select-Object -First 1
function Esperar($Operacion, [Type]$Tipo) {
    $tarea = $puente.MakeGenericMethod($Tipo).Invoke($null, @($Operacion))
    $tarea.Wait()
    return $tarea.Result
}
$lengua = New-Object Windows.Globalization.Language($Idioma)
$motor = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage($lengua)
if ($null -eq $motor) { throw 'Idioma OCR no instalado: no se descarga automáticamente.' }
$entradas = if ($Lista) { Get-Content -LiteralPath $Lista -Raw -Encoding UTF8 | ConvertFrom-Json } else { @(@{entrada=$Entrada;salida=$Salida}) }
foreach ($elemento in $entradas) {
$archivo = Esperar ([Windows.Storage.StorageFile]::GetFileFromPathAsync([IO.Path]::GetFullPath($elemento.entrada))) ([Windows.Storage.StorageFile])
$flujo = Esperar ($archivo.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
try {
    $decoder = Esperar ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($flujo)) ([Windows.Graphics.Imaging.BitmapDecoder])
    $bitmap = Esperar ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
    try {
        $resultado = Esperar ($motor.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
        $texto = ($resultado.Lines | ForEach-Object { $_.Text }) -join "`n"
        [IO.File]::WriteAllText([IO.Path]::GetFullPath($elemento.salida), $texto, (New-Object Text.UTF8Encoding($false)))
    } finally { $bitmap.Dispose() }
} finally { $flujo.Dispose() }
}
# WinRT puede mantener hilos vivos al finalizar powershell.exe. Todos los archivos
# ya están cerrados; terminar este proceso auxiliar evita esperas de salida COM.
[Environment]::Exit(0)
