#ifndef MyAppVersion
  #define MyAppVersion "0.2.8"
#endif
#ifndef MyOutBaseName
  #define MyOutBaseName "Matrix-Core-Windows-x64-V0.2.8"
#endif

[Setup]
AppId={{8D4F9E3A-61C2-4B7E-9A15-2F8C0E4D7101}
AppName=Matrix Core
AppVersion={#MyAppVersion}
AppVerName=Matrix Core V{#MyAppVersion} (MTX)
AppPublisher=Matrix Sovereign Silicon Swarm Protocol
AppPublisherURL=https://mycode8899.github.io/matrix/
AppSupportURL=https://github.com/mycode8899/matrix
AppUpdatesURL=https://github.com/mycode8899/matrix/releases
DefaultDirName={autopf}\Matrix Core
DefaultGroupName=Matrix Core
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=..\dist
OutputBaseFilename={#MyOutBaseName}
SetupIconFile=..\dist\matrix.ico
UninstallDisplayIcon={app}\Matrix-Core.exe
Compression=lzma2/fast
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
CloseApplications=force
DisableProgramGroupPage=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "..\dist\Matrix-Core\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Matrix Core"; Filename: "{app}\Matrix-Core.exe"
Name: "{autodesktop}\Matrix Core"; Filename: "{app}\Matrix-Core.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Matrix-Core.exe"; Description: "Launch Matrix Core Now"; Flags: nowait postinstall skipifsilent
