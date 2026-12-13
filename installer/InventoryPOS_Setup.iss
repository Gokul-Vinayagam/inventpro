; InventoryPOS_Setup.iss
; Inno Setup 6 Installer Script for InventPro
; ============================================
; Requirements:
;   1. Build ..\dist\InventPro.exe using: python scripts/build_exe.py
;   2. Install Inno Setup 6 from https://jrsoftware.org/isinfo.php
;   3. Compile with ISCC.exe or the Inno Setup IDE:
;      iscc installer\InventoryPOS_Setup.iss
;
; Output: ..\dist\InventoryPOS_Setup.exe

[Setup]
AppId={{8D6B4F9A-7D3A-4E88-9C1B-2E5A9F7E4C10}
AppName=InventPro
AppVersion=2.0.0
AppPublisher=Gokul Vinayagam
AppPublisherURL=https://inventproonline.web.app/
AppSupportURL=https://github.com/Gokul-Vinayagam/inventpro/issues
AppUpdatesURL=https://github.com/Gokul-Vinayagam/inventpro/releases
DefaultDirName={autopf}\InventPro
DefaultGroupName=InventPro
AllowNoIcons=yes
LicenseFile=..\LICENSE
OutputDir=..\dist
OutputBaseFilename=InventoryPOS_Setup
SetupIconFile=..\static\img\icon.ico
Compression=lzma
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
Name: "quicklaunchicon"; Description: "{cm:CreateQuickLaunchIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked; OnlyBelowVersion: 6.1; Check: not IsAdminInstallMode

[Files]
Source: "..\dist\InventPro.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\InventPro"; Filename: "{app}\InventPro.exe"; Comment: "Launch InventPro Inventory & Billing POS"
Name: "{group}\{cm:UninstallProgram,InventPro}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\InventPro"; Filename: "{app}\InventPro.exe"; Comment: "Launch InventPro"; Tasks: desktopicon
Name: "{userappdata}\Microsoft\Internet Explorer\Quick Launch\InventPro"; Filename: "{app}\InventPro.exe"; Tasks: quicklaunchicon

[Run]
Filename: "{app}\InventPro.exe"; Description: "{cm:LaunchProgram,InventPro}"; Flags: nowait postinstall skipifsilent

[Dirs]
Name: "{userappdata}\InventPro"
Name: "{userappdata}\InventPro\backups"

[Code]
procedure InitializeWizard;
begin
  WizardForm.WelcomeLabel2.Caption :=
    'InventPro is a lightweight, offline-first inventory and POS billing application.' + #13#10 + #13#10 +
    'Features:' + #13#10 +
    '  • Product & inventory management with Excel import' + #13#10 +
    '  • POS billing with barcode scanner support' + #13#10 +
    '  • Customer purchase history & credit/lending ledger' + #13#10 +
    '  • Expiry alerts, restock reminders & supplier management' + #13#10 +
    '  • Local analytics dashboard & database backups' + #13#10 + #13#10 +
    'Runs locally at http://127.0.0.1:5000 and opens automatically in your browser.' + #13#10 + #13#10 +
    'Powered by Gokul';
end;
