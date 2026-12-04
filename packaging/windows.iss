#ifndef AppVersion
  #error AppVersion required
#endif
[Setup]
AppId=MapsExplorer.Desktop
AppName=Maps Explorer
AppVersion={#AppVersion}
VersionInfoVersion={#NumericVersion}
DefaultDirName={localappdata}\Programs\MapsExplorer
PrivilegesRequired=lowest
OutputDir=..\dist\installers
OutputBaseFilename=MapsExplorer-{#AppVersion}-windows-x86_64-setup
Compression=lzma2
SolidCompression=yes
CloseApplications=yes
UninstallDisplayIcon={app}\MapsExplorer.exe
[Files]
Source: "..\dist\MapsExplorer\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{autoprograms}\Maps Explorer"; Filename: "{app}\MapsExplorer.exe"
Name: "{autodesktop}\Maps Explorer"; Filename: "{app}\MapsExplorer.exe"
[Run]
Filename: "{app}\MapsExplorer.exe"; Description: "Launch Maps Explorer"; Flags: nowait postinstall skipifsilent
