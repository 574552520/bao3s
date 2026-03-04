; Viral Video Replicator - Setup Script
; Inno Setup 6.x

#define MyAppName "ViralVideoReplicator"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Developer"
#define MyAppURL "https://github.com/"
#define MyAppExeName "app.exe"

[Setup]
AppId={{5A3E4F12-8D7C-4B5A-9E3B-123456789ABC}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
OutputBaseFilename=ViralVideoReplicator-Setup-v1.0
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
AppMutex=Global\ViralVideoReplicator

[Languages]
Name: "chinesesimp"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
Name: "quicklaunchicon"; Description: "{cm:CreateQuickLaunchIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "app.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "frontend\dist\*"; DestDir: "{app}\frontend\dist"; Flags: ignoreversion recursesubdirs
Source: ".env.example"; DestDir: "{app}"; Flags: ignoreversion
Source: "frontend/README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "storage\templates\*"; DestDir: "{app}\storage\templates"; Flags: ignoreversion recursesubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{commondesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#MyAppName}}"; Flags: postinstall shellexec

[UninstallDelete]
Type: filesandordirs; Name: "{app}\data"
Type: filesandordirs; Name: "{app}\storage"

[Messages]
WelcomeLabel2=欢迎使用 {#MyAppName}！

[Code]
var
  ErrorCode: Integer;
  IsAppRunning: Boolean;

function InitializeSetup(): Boolean;
begin
  Result := True;
  IsAppRunning := False;
end;

function CheckRunning(): Boolean;
begin
  Result := True;
  if IsAppRunning then
  begin
    MsgBox('程序正在运行中，请先关闭程序后再试！', mbError, MB_OK);
    Result := False;
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssInstall then
  begin
    // 安装完成后提示用户配置
  end;
end;

function NeedRestart(): Boolean;
begin
  Result := False;
end;
