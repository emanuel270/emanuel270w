#define AppName "BedrockSeed3D"
#define AppVersion "2.3.0"

#ifdef ClassicWizard
#define InstallerWizardStyle "classic"
#define InstallerOutputName "BedrockSeed3D-Classic-Setup"
#else
#define InstallerWizardStyle "modern"
#define InstallerOutputName "BedrockSeed3D-Setup"
#endif

[Setup]
AppId={{B1A85C10-DC31-4F62-A6F1-9CE79EA3A512}
AppName={#AppName}
AppVersion={#AppVersion}
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
PrivilegesRequired=admin
ArchitecturesInstallIn64BitMode=x64
OutputDir=dist
OutputBaseFilename={#InstallerOutputName}
Compression=lzma2
SolidCompression=yes
WizardStyle={#InstallerWizardStyle}
UninstallDisplayName={#AppName}

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional icons:"

[Files]
Source: "dist\BedrockSeed3D.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "THIRD_PARTY_NOTICES.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\BedrockSeed3D.exe"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\BedrockSeed3D.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\BedrockSeed3D.exe"; Description: "Launch {#AppName}"; Flags: postinstall nowait skipifsilent
