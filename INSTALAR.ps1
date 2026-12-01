# INSTALADOR de la fábrica de series para un PC nuevo (Windows 10/11).
# Uso: clic derecho en INSTALAR.ps1 → «Ejecutar con PowerShell»  (o:  powershell -ExecutionPolicy Bypass -File INSTALAR.ps1)
# Funciona en cualquier carpeta (no hace falta que sea F:\BUNKER_IA). Necesita internet y ~8 GB libres (modelos de voz).
$ErrorActionPreference = "Stop"
$raiz = $PSScriptRoot
Set-Location $raiz
function Paso($t) { Write-Host "`n=== $t ===" -ForegroundColor Green }

Paso "1/6 Python 3.12 (programas) y 3.11 (voz)"
if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
    winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
}
winget install -e --id Python.Python.3.11 --accept-package-agreements --accept-source-agreements 2>$null
py -3.12 -m pip install --upgrade pip numpy pillow

Paso "2/6 ffmpeg"
if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) {
    winget install -e --id Gyan.FFmpeg --accept-package-agreements --accept-source-agreements
    Write-Host "Si 'ffmpeg' no se reconoce, cierra y vuelve a abrir PowerShell y ejecuta este instalador otra vez." -ForegroundColor Yellow
}

Paso "3/6 Entorno de voz humana (Chatterbox es-ES, solo CPU)"
$voz = Join-Path $raiz "voz_humana"
if (-not (Test-Path "$voz\env\Scripts\python.exe")) { py -3.11 -m venv "$voz\env" }
$pyv = "$voz\env\Scripts\python.exe"
& $pyv -m pip install --upgrade pip
& $pyv -m pip install torch==2.6.0 torchaudio==2.6.0 --index-url https://download.pytorch.org/whl/cpu
& $pyv -m pip install numpy==1.26.4 "setuptools<81" librosa==0.10.0 resampy==0.4.3 transformers==4.46.3 tokenizers==0.20.3 `
    diffusers==0.29.0 omegaconf==2.3.0 resemble-perth==1.0.1 silero-vad==5.1.2 conformer==0.3.2 s3tokenizer==0.3.0 `
    safetensors==0.5.3 soundfile pyloudnorm einops huggingface_hub==0.36.2 scipy

Paso "4/6 Descargar los modelos de voz (~6 GB, solo la primera vez)"
$env:HF_HOME = "$voz\hf"
& $pyv -c "import sys,os; sys.path.insert(0, r'$voz\space'); os.chdir(r'$voz\space'); from chatterbox.src.chatterbox.tts import ChatterboxTTS; ChatterboxTTS.from_pretrained('cpu'); print('modelos OK')"

Paso "5/6 Configuración"
if (-not (Test-Path "$raiz\config.json")) {
    Copy-Item "$raiz\config.ejemplo.json" "$raiz\config.json"
    Write-Host "Creado config.json desde la plantilla. Rellénalo con las claves de TUS cuentas (ver GUIA_PARA_CHATGPT.md §5)." -ForegroundColor Yellow
}
foreach ($d in "salida","trabajo","logs","informes","datos","PRUEBAS","entrada\comentarios") { New-Item -ItemType Directory -Force "$raiz\$d" | Out-Null }

Paso "6/6 Prueba rápida de montaje (vista previa del EP 1 de ejemplo)"
Push-Location "$raiz\motor"
py -3.12 montar.py ..\guion\ms01_p1.json --previa
Pop-Location
Write-Host "`nLISTO. Vista previa en salida\ms01_p1\. Siguiente: rellena config.json y, cuando las cuentas estén conectadas," -ForegroundColor Green
Write-Host "programa las tareas diarias con:  .\instalar_tarea.ps1   y   .\instalar_piloto.ps1" -ForegroundColor Green
