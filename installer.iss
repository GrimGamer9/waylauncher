#ifndef AppVersion
  #define AppVersion "0.1.0"
#endif

[Setup]
AppId={{70ce2a16-6527-41a4-a2c2-f60c2a1b2ddc
AppName=WayLauncher
AppVersion={#AppVersion}
AppPublisher=GrimGamer9
DefaultDirName={autopf}\WayLauncher
PrivilegesRequired=lowest
OutputDir=BUILDAPP\Installer
OutputBaseFilename=WayLauncher-Setup
Compression=lzma2
SolidCompression=yes
CloseApplications=yes
UninstallDisplayIcon={app}\WayLauncher.exe
SetupIconFile=launcher\assets\wlapp.ico

[Tasks]
Name: "startmenuicon"; Description: "Create a Start menu shortcut"; GroupDescription: "Shortcuts:"
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"; Flags: unchecked

[Files]
Source: "BUILDAPP\dist\WayLauncher\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Messages]
SelectDirBrowseLabel=To continue, click Next. WayLauncher is portable and keeps all of its data in its own folder, so it works from wherever you put it (just not in Program Files).

[Icons]
Name: "{autoprograms}\WayLauncher"; Filename: "{app}\WayLauncher.exe"; Tasks: startmenuicon
Name: "{autodesktop}\WayLauncher"; Filename: "{app}\WayLauncher.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\WayLauncher.exe"; Description: "Launch WayLauncher"; Flags: nowait postinstall

[Code]
procedure InitializeWizard;
begin
  CreateOutputMsgPage(wpSelectDir,
    'Before you install',
    'How WayLauncher stores your data',
    'Your worlds and installs live in the "mcdata" folder next to the exe. Back it up before deleting the folder, or you will lose them.' + #13#10#13#10 +
    'Moving the folder later is fine for your data, but it breaks the Desktop and Start Menu shortcuts, as well as the uninstall entry in Windows Settings.' + #13#10 + 'Make sure you are accustom to the delete button before moving your install.');
end;
function IsUnder(Dir, Base: String): Boolean;
begin
  Result := (Base <> '') and (Pos(Lowercase(Base), Dir) = 1);
end;

function NextButtonClick(CurPageID: Integer): Boolean;
var
  Dir: String;
begin
  Result := True;
  if CurPageID = wpSelectDir then
  begin
    Dir := Lowercase(WizardDirValue);
    if IsUnder(Dir, GetEnv('ProgramFiles')) or
       IsUnder(Dir, GetEnv('ProgramFiles(x86)')) or
       IsUnder(Dir, GetEnv('ProgramW6432')) then
    begin
      MsgBox('WayLauncher saves its data next to the program, so it can''t live in Program Files. Please pick another folder.', mbError, MB_OK);
      Result := False;
    end;
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  DataDir: String;
begin
  if CurUninstallStep = usPostUninstall then
  begin
    DataDir := ExpandConstant('{app}\mcdata');
    if DirExists(DataDir) and (not UninstallSilent) then
    begin
      if MsgBox('Also delete your WayLauncher data (worlds, installs and your account)?' + #13#10#13#10 + 'This cannot be undone.', mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
      begin
        DelTree(DataDir, True, True, True);
        RemoveDir(ExpandConstant('{app}'));
      end;
    end;
  end;
end;