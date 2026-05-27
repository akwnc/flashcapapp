; FlashCap Windows installer (Inno Setup 6)

#define MyAppName "FlashCap"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "FlashCap"
#define MyAppExeName "FlashCap.exe"
#define MyAppURL "https://github.com/flashcap/flashcap"

[Setup]
AppId={{A7C3E9F1-2B4D-4F8A-9C1E-5D6F7A8B9C0D}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
OutputDir=..\dist
OutputBaseFilename=FlashCapSetup-{#MyAppVersion}
SetupIconFile=assets\icon.ico
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\{#MyAppExeName}
DisableProgramGroupPage=no

[Languages]
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Masaüstü kısayolu oluştur"; GroupDescription: "Ek kısayollar:"; Flags: unchecked
Name: "startup"; Description: "Windows başlatıldığında FlashCap'i aç (yalnızca tray)"; GroupDescription: "Başlangıç:"; Flags: unchecked

[Files]
Source: "..\dist\FlashCap\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\{#MyAppName} Kaldır"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "FlashCap'i başlat"; Flags: nowait postinstall skipifsilent

[Code]
const
  RunKey = 'Software\Microsoft\Windows\CurrentVersion\Run';

procedure SetStartupEnabled(Enabled: Boolean);
var
  Command: String;
begin
  if Enabled then
  begin
    Command := ExpandConstant('"{app}\{#MyAppExeName}" --tray-only');
    RegWriteStringValue(HKEY_CURRENT_USER, RunKey, '{#MyAppName}', Command);
  end
  else if RegValueExists(HKEY_CURRENT_USER, RunKey, '{#MyAppName}') then
    RegDeleteValue(HKEY_CURRENT_USER, RunKey, '{#MyAppName}');
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
    SetStartupEnabled(WizardIsTaskSelected('startup'));
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then
    SetStartupEnabled(False);
end;
