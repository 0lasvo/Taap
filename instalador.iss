; Instalador de Taap (Inno Setup 6: https://jrsoftware.org/isinfo.php)
; Lo compila construir_exe.bat automaticamente si Inno Setup esta instalado.
; Instala para el usuario actual (no pide permisos de administrador). Los datos de cada persona
; quedan en %LOCALAPPDATA%\Taap y NO se borran al desinstalar.

#define AppName "Taap"
#ifndef AppVersion
  #define AppVersion "2.4.0"
#endif

[Setup]
AppId={{8F3C2A71-4C1E-4B8E-9E2B-6B1F0C2D9A11}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=Taap
DefaultDirName={localappdata}\Programs\Taap
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=dist
OutputBaseFilename=Taap-Instalador-{#AppVersion}
SetupIconFile=static\app.ico
UninstallDisplayIcon={app}\Taap.exe
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "Crear un acceso directo en el Escritorio"; GroupDescription: "Accesos directos:"

[Files]
Source: "dist\Taap\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
; AppUserModelID: el mismo que pone Taap a su ventana (barra_tareas.py), para que se agrupen en la barra de tareas.
Name: "{group}\{#AppName}"; Filename: "{app}\Taap.exe"; IconFilename: "{app}\_internal\static\app.ico"; AppUserModelID: "Taap.App"
Name: "{userdesktop}\{#AppName}"; Filename: "{app}\Taap.exe"; IconFilename: "{app}\_internal\static\app.ico"; AppUserModelID: "Taap.App"; Tasks: desktopicon

[UninstallDelete]
Type: filesandordirs; Name: "{app}"

[Run]
Filename: "{app}\Taap.exe"; Description: "Abrir {#AppName}"; Flags: nowait postinstall skipifsilent
