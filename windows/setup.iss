[Setup]
AppId=DarkMessiahOnlineGuest
AppName=Dark Messiah Online
AppVersion=0.3.0-alpha.2
AppPublisher=Dark Messiah Online contributors
AppPublisherURL=https://github.com/schwabischetechnik/dark-messiah-online
DefaultDirName={localappdata}\Programs\DarkMessiahOnline
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
DisableProgramGroupPage=yes
DisableDirPage=yes
UninstallDisplayIcon={app}\DMOnline.exe
OutputBaseFilename=Dark-Messiah-Online-Setup
OutputDir=..\release
SetupIconFile=crest.ico
WizardStyle=modern
Compression=lzma2
SolidCompression=yes
ChangesAssociations=yes

[Languages]
Name: "de"; MessagesFile: "compiler:Languages\German.isl"

[Files]
Source: "..\dist\DMOnline\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
Source: "..\LICENSE"; DestDir: "{app}"
Source: "..\WINDOWS-GAST.md"; DestDir: "{app}"
Source: "..\CREDITS.md"; DestDir: "{app}"

[Icons]
Name: "{autoprograms}\Dark Messiah Online"; Filename: "{app}\DMOnline.exe"
Name: "{autodesktop}\Dark Messiah Online"; Filename: "{app}\DMOnline.exe"

[Registry]
Root: HKCU; Subkey: "Software\Classes\.dmo\OpenWithProgids"; ValueType: string; ValueName: "DMOnline.Invite"; ValueData: ""; Flags: uninsdeletevalue
Root: HKCU; Subkey: "Software\Classes\DMOnline.Invite"; ValueType: string; ValueData: "Dark Messiah Online Einladung"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\DMOnline.Invite\shell\open\command"; ValueType: string; ValueData: """{app}\DMOnline.exe"" ""%1"""

[Run]
Filename: "{app}\DMOnline.exe"; Parameters: "--from-setup ""{src}"""; Description: "Jetzt gemeinsam mit dem Assistenten einrichten"; Flags: postinstall nowait skipifsilent

[Messages]
de.FinishedHeadingLabel=Bereit für deine Einladung
de.FinishedLabel=Klicke auf „Fertigstellen“. Der Assistent führt dich durch die Verbindung und die Spielvorbereitung. Halte die persönliche Einladung deines Mitspielers bereit. Du kannst sie auch später öffnen.
