@echo off
chcp 65001 >nul
title Construir Taap (.exe e instalador)
cd /d "%~dp0"

rem Genera una version LIMPIA para distribuir: no incluye datos de nadie. Cada persona que instale Taap
rem empieza desde cero (sus datos se crean en su propio %LOCALAPPDATA%\Taap al abrir la app).

echo.
echo  [1/4] Instalando herramientas (PyInstaller) y librerias de la app...
python -m pip install --user --upgrade pyinstaller fsrs flask openpyxl || goto :error

echo.
echo  [2/4] Construyendo Taap.exe...
set "GOOGLE="
if exist google_client.json (
  set "GOOGLE=--add-data google_client.json;."
  echo        Credenciales de Google incluidas: la sincronizacion funcionara al iniciar sesion.
) else (
  echo        AVISO: no hay google_client.json. La app funciona, pero sin sincronizacion con Google.
)
python -m PyInstaller --noconfirm --clean --windowed ^
  --name "Taap" --icon "static\app.ico" ^
  --add-data "templates;templates" --add-data "static;static" ^
  --add-data "vocab_base.json;." --add-data "vocab_extra.json;." --add-data "ejemplos.json;." ^
  --add-data "ipa.json;." --add-data "lecturas.json;." --add-data "LICENCIA_CMUDICT.txt;." %GOOGLE% ^
  --hidden-import openpyxl --hidden-import fsrs ^
  --exclude-module numpy --exclude-module pandas --exclude-module PIL --exclude-module spacy ^
  --exclude-module nltk --exclude-module language_tool_python --exclude-module anthropic --exclude-module pytest ^
  --exclude-module matplotlib --exclude-module lxml --exclude-module jedi --exclude-module IPython --exclude-module tornado ^
  desktop.py || goto :error

echo.
echo  [3/4] Comprimiendo version portable (dist\Taap-portable.zip)...
rem Se usa Python y no PowerShell: PowerShell no puede abrir carpetas con caracteres especiales en la ruta.
if exist "dist\Taap-portable.zip" del "dist\Taap-portable.zip"
python -c "import shutil; shutil.make_archive('dist/Taap-portable', 'zip', 'dist', 'Taap')" || goto :error

echo.
echo  [4/4] Creando el instalador (requiere Inno Setup 6)...
set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
rem La version se lee FUERA del bloque if: dentro de ( ) cmd expande %VER% antes de asignarla y queda vacia.
set "VER="
for /f "delims=" %%v in ('python -c "import rutas; print(rutas.VERSION)"') do set "VER=%%v"
if not defined VER set "VER=2.4.0"
if exist "%ISCC%" (
  "%ISCC%" /Q /DAppVersion=%VER% instalador.iss || goto :error
  echo        Instalador listo: dist\Taap-Instalador-%VER%.exe
) else (
  echo        Inno Setup no esta instalado: se omite el instalador.
  echo        Descargalo gratis en https://jrsoftware.org/isdl.php y vuelve a ejecutar este archivo.
  echo        Mientras tanto puedes compartir dist\Taap-portable.zip
)

echo.
echo  Listo.
echo    Programa:  %~dp0dist\Taap\Taap.exe
echo    Portable:  %~dp0dist\Taap-portable.zip
pause
exit /b 0

:error
echo.
echo  Hubo un error. Revisa los mensajes de arriba.
pause
exit /b 1
