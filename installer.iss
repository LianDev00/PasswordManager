; Instalador del Gestor de Contraseñas (Inno Setup)
; Para publicar una actualización: sube AppVersion y ejecuta build_installer.bat

#define AppName "Gestor de Contraseñas"
#define AppVersion "1.0.0"
#define AppExe "Gestor de Contraseñas.exe"

[Setup]
; AppId fijo: NUNCA cambiarlo. Es lo que permite que las versiones nuevas
; se instalen encima de la anterior como actualización.
AppId={{476F79DA-2ADE-4956-A8BB-51ED31BD2B07}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=Lian
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
UninstallDisplayIcon={app}\{#AppExe}
OutputDir=installer
OutputBaseFilename=GestorDeContrasenas-Setup-{#AppVersion}
SetupIconFile=icon.ico
LicenseFile=LICENSE
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
; Instalación por usuario: no pide administrador y actualizar es más simple
PrivilegesRequired=lowest
; Cierra la app si está abierta durante una actualización
CloseApplications=yes

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "dist\{#AppExe}"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent
