#define AppName "Bedrock Seed Explorer"
#define AppVersion "1.2.0-beta.1"
#define AppPublisher "Fxbys Vezla"
#define AppExeName "BedrockSeedExplorer.exe"

[Setup]
AppId={{8E7F4239-13A6-4D4D-89CE-E0885EB2F2C2}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL=https://emanuel270.github.io/
AppSupportURL=https://github.com/emanuel270/emanuel270w
AppUpdatesURL=https://github.com/emanuel270/emanuel270w/releases
DefaultDirName={autopf}\Bedrock Seed Explorer
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=admin
ArchitecturesInstallIn64BitMode=x64
OutputDir=dist
OutputBaseFilename=BedrockSeedExplorer-Setup
SetupIconFile=assets\app.ico
UninstallDisplayIcon={app}\{#AppExeName}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Crear un acceso directo en el escritorio"; GroupDescription: "Accesos directos:"

[Files]
Source: "dist\BedrockSeedExplorer.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "licenses\cubiomes-bedrock-LICENSE.txt"; DestDir: "{app}\licenses"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExeName}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExeName}"; Description: "Iniciar {#AppName}"; Flags: postinstall nowait skipifsilent
