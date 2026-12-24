; Inno Setup 7 script for CTFd Dabadaba Scrawl (8-page GUI wizard + silent deployment).
; Generated assets expected under packaging\windows\generated\ prior to ISCC compilation.

#ifndef AppVersion
  #define AppVersion "1.0.10-dev.1"
#endif
#ifndef PayloadDir
  #define PayloadDir "..\..\..\dist\ctfd-dabadaba-scrawl"
#endif

[Setup]
AppId = {{8C2A4D3E-6B91-4E8A-9F72-41D8C3F5A901}
AppName = CTFd Dabadaba Scrawl
AppVersion = {#AppVersion}
AppVerName = CTFd Dabadaba Scrawl v{#AppVersion}
AppPublisher = PoloTheFirst
AppPublisherURL = https://github.com/PoloTheFirst/ctfd-dabadaba-scrawl
AppSupportURL = https://github.com/PoloTheFirst/ctfd-dabadaba-scrawl/issues
AppUpdatesURL = https://github.com/PoloTheFirst/ctfd-dabadaba-scrawl/releases
AppMutex = OnlineP2ndCtfdScrawlMutex
DefaultDirName = {autopf}\ctfd-dabadaba-scrawl
DefaultGroupName = CTFd Dabadaba Scrawl
AllowNoIcons = yes
LicenseFile = ..\..\..\LICENSE
InfoAfterFile = ..\generated\RELEASE_NOTES.md
OutputDir = ..\..\..\dist
OutputBaseFilename = ctfd-dabadaba-scrawl-{#AppVersion}-win-x64-setup
SetupIconFile = ..\generated\ctfd-dabadaba-scrawl.ico
UninstallDisplayIcon = {app}\ctfd-dabadaba-scrawl.exe
WizardImageFile = ..\generated\inno-wizard.bmp
WizardSmallImageFile = ..\generated\inno-small.bmp
WizardStyle = modern
Compression = lzma2/max
SolidCompression = yes
PrivilegesRequired = lowest
PrivilegesRequiredOverridesAllowed = dialog
ArchitecturesAllowed = x64compatible
ArchitecturesInstallIn64BitMode = x64compatible
CloseApplications = yes
RestartApplications = no
ChangesEnvironment = yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Types]
Name: "standard"; Description: "Standard desktop installation (recommended)"
Name: "custom"; Description: "Custom installation"; Flags: iscustom

[Components]
Name: "core"; Description: "CTFd Dabadaba Scrawl Application (required)"; Types: standard custom; Flags: fixed

[Tasks]
Name: "startmenu"; Description: "Create a &Start Menu folder"; GroupDescription: "Shortcuts:"
Name: "desktopicon"; Description: "Create a &Desktop shortcut"; GroupDescription: "Shortcuts:"; Flags: unchecked
Name: "addpath"; Description: "Add application folder to user/system &PATH"; GroupDescription: "Integration:"; Flags: unchecked

[Files]
Source: "{#PayloadDir}\*"; DestDir: "{app}"; Components: core; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\generated\RELEASE_NOTES.md"; DestDir: "{app}"; Components: core; Flags: ignoreversion

[Icons]
Name: "{group}\CTFd Dabadaba Scrawl"; Filename: "{app}\ctfd-dabadaba-scrawl.exe"; Tasks: startmenu
Name: "{group}\Uninstall CTFd Dabadaba Scrawl"; Filename: "{uninstallexe}"; Tasks: startmenu
Name: "{autodesktop}\CTFd Dabadaba Scrawl"; Filename: "{app}\ctfd-dabadaba-scrawl.exe"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Environment"; ValueType: expandsz; ValueName: "Path"; ValueData: "{olddata};{app}"; Tasks: addpath; Check: not IsAdminInstallMode and NeedsAddPath(ExpandConstant('{app}'))
Root: HKLM; Subkey: "SYSTEM\CurrentControlSet\Control\Session Manager\Environment"; ValueType: expandsz; ValueName: "Path"; ValueData: "{olddata};{app}"; Tasks: addpath; Check: IsAdminInstallMode and NeedsAddPath(ExpandConstant('{app}'))

[Run]
Filename: "{app}\ctfd-dabadaba-scrawl.exe"; Description: "Launch CTFd Dabadaba Scrawl"; Flags: nowait postinstall skipifsilent unchecked
Filename: "{app}\RELEASE_NOTES.md"; Description: "View Release Notes"; Flags: postinstall shellexec skipifsilent unchecked

[Code]
var
  ArchiveDirPage: TInputDirWizardPage;

procedure InitializeWizard();
var
  InitialDir: String;
begin
  ArchiveDirPage := CreateInputDirPage(
    wpSelectTasks,
    'Default Archive Storage Folder',
    'Where should downloaded CTFd competition archives be stored by default?',
    'Select a writable local directory. This pre-configures the app so the first-run wizard is skipped.',
    False,
    ''
  );
  ArchiveDirPage.Add('Default Archive Output Parent Folder:');
  InitialDir := ExpandConstant('{param:ARCHIVEDIR|}');
  if InitialDir = '' then
    InitialDir := ExpandConstant('{userdocs}\CTFd-Archives');
  ArchiveDirPage.Values[0] := InitialDir;
end;

function UpdateReadyMemo(Space, NewLine, MemoUserInfoInfo, MemoDirInfo, MemoTypeInfo, MemoComponentsInfo, MemoGroupInfo, MemoTasksInfo: String): String;
begin
  Result := '';
  if MemoDirInfo <> '' then
    Result := Result + MemoDirInfo + NewLine + NewLine;
  if MemoTasksInfo <> '' then
    Result := Result + MemoTasksInfo + NewLine + NewLine;
  Result := Result + 'Default Archive Folder:' + NewLine + Space + ArchiveDirPage.Values[0];
end;

procedure WriteSeededConfig();
var
  ConfigDir, ConfigPath, EscapedDir, JsonText: String;
begin
  ConfigDir := ExpandConstant('{userappdata}\ctfd-dabadaba-scrawl');
  ConfigPath := ConfigDir + '\config.json';
  ForceDirectories(ConfigDir);
  ForceDirectories(ArchiveDirPage.Values[0]);
  EscapedDir := ArchiveDirPage.Values[0];
  StringChangeEx(EscapedDir, '\', '\\', True);
  StringChangeEx(EscapedDir, '"', '\"', True);
  JsonText :=
    '{' + #13#10 +
    '  "first_run_completed": true,' + #13#10 +
    '  "default_archive_dir": "' + EscapedDir + '",' + #13#10 +
    '  "reversible_transliteration": true,' + #13#10 +
    '  "theme": "system"' + #13#10 +
    '}' + #13#10;
  SaveStringToFile(ConfigPath, JsonText, False);
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
    WriteSeededConfig();
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  ConfigDir: String;
begin
  if CurUninstallStep = usPostUninstall then
  begin
    ConfigDir := ExpandConstant('{userappdata}\ctfd-dabadaba-scrawl');
    if DirExists(ConfigDir) and not UninstallSilent then
    begin
      if MsgBox('Remove saved CTFd Dabadaba Scrawl preferences in ' + ConfigDir + '?', mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
        DelTree(ConfigDir, True, True, True);
    end;
  end;
end;

function NeedsAddPath(Param: string): boolean;
var
  OrigPath: string;
begin
  if IsAdminInstallMode then
    RegQueryStringValue(HKEY_LOCAL_MACHINE, 'SYSTEM\CurrentControlSet\Control\Session Manager\Environment', 'Path', OrigPath)
  else
    RegQueryStringValue(HKEY_CURRENT_USER, 'Environment', 'Path', OrigPath);
  Result := Pos(';' + LowerCase(Param) + ';', ';' + LowerCase(OrigPath) + ';') = 0;
end;
