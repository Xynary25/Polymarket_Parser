[Setup]
AppName=Polymarket Pump Tracker
AppVersion=1.0.0
DefaultDirName={pf}\PolymarketPumpTracker
DefaultGroupName=Polymarket Pump Tracker
OutputDir=installer
OutputBaseFilename=PolymarketPumpTracker_Setup
SetupIconFile=assets\icon.ico
Compression=lzma2
SolidCompression=yes
PrivilegesRequired=admin

[Files]
Source: "dist\PolymarketPumpTracker\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Polymarket Pump Tracker"; Filename: "{app}\PolymarketPumpTracker.exe"; IconFilename: "{app}\assets\icon.ico"
Name: "{group}\Uninstall"; Filename: "{uninstallexe}"

[Run]
Filename: "{app}\PolymarketPumpTracker.exe"; Description: "Запустить Polymarket Pump Tracker"; Flags: postinstall nowait skipifsilent

[UninstallRun]
Filename: "{app}\uninstall_service.bat"; Parameters: "/quiet"; Flags: runhidden

[Tasks]
Name: "desktopicon"; Description: "Создать ярлык на рабочем столе"; GroupDescription: "Дополнительные ярлыки:";
Name: "servicemode"; Description: "Установить как службу Windows (рекомендуется для 24/7 работы)"; GroupDescription: "Режим работы:"

[Code]
function IsServiceInstalled: Boolean;
var
  ResultCode: Integer;
begin
  if Exec('sc', 'query PolymarketPumpTracker', '', SW_HIDE, ewWaitUntilTerminated, ResultCode) then
  begin
    Result := (ResultCode = 0);
  end
  else
  begin
    Result := False;
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
  begin
    if WizardIsTaskSelected('servicemode') then
    begin
      Exec(ExpandConstant('{app}\install_service.bat'), '', '', SW_SHOW, ewWaitUntilTerminated, ResultCode);
    end;
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usUninstall then
  begin
    if IsServiceInstalled then
    begin
      Exec('sc', 'stop PolymarketPumpTracker', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
      Exec('sc', 'delete PolymarketPumpTracker', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
    end;
  end;
end;[Setup]
AppName=Polymarket Pump Tracker
AppVersion=1.0.0
DefaultDirName={pf}\PolymarketPumpTracker
DefaultGroupName=Polymarket Pump Tracker
OutputDir=installer
OutputBaseFilename=PolymarketPumpTracker_Setup
SetupIconFile=assets\icon.ico
Compression=lzma2
SolidCompression=yes
PrivilegesRequired=admin

[Files]
Source: "dist\PolymarketPumpTracker\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Polymarket Pump Tracker"; Filename: "{app}\PolymarketPumpTracker.exe"; IconFilename: "{app}\assets\icon.ico"
Name: "{group}\Uninstall"; Filename: "{uninstallexe}"

[Run]
Filename: "{app}\PolymarketPumpTracker.exe"; Description: "Запустить Polymarket Pump Tracker"; Flags: postinstall nowait skipifsilent

[UninstallRun]
Filename: "{app}\uninstall_service.bat"; Parameters: "/quiet"; Flags: runhidden

[Tasks]
Name: "desktopicon"; Description: "Создать ярлык на рабочем столе"; GroupDescription: "Дополнительные ярлыки:";
Name: "servicemode"; Description: "Установить как службу Windows (рекомендуется для 24/7 работы)"; GroupDescription: "Режим работы:"

[Code]
function IsServiceInstalled: Boolean;
var
  ResultCode: Integer;
begin
  if Exec('sc', 'query PolymarketPumpTracker', '', SW_HIDE, ewWaitUntilTerminated, ResultCode) then
  begin
    Result := (ResultCode = 0);
  end
  else
  begin
    Result := False;
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
  begin
    if WizardIsTaskSelected('servicemode') then
    begin
      Exec(ExpandConstant('{app}\install_service.bat'), '', '', SW_SHOW, ewWaitUntilTerminated, ResultCode);
    end;
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usUninstall then
  begin
    if IsServiceInstalled then
    begin
      Exec('sc', 'stop PolymarketPumpTracker', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
      Exec('sc', 'delete PolymarketPumpTracker', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
    end;
  end;
end;