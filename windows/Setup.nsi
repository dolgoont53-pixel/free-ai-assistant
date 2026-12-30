Unicode True
RequestExecutionLevel user
ManifestDPIAware True
SetCompressor zlib
!include "MUI2.nsh"
!include "FileFunc.nsh"
!include "x64.nsh"
!include "WinVer.nsh"
 !define EDITION "Local"
 !define NAME "Local Assistant"
 !define MESSAGE "Includes local chat, file tools and offline dictation. Search and web commands contact the sites you choose."

!define KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\LocalAssistant-${EDITION}"
!define EXE "LocalAssistant.exe"
Name "${NAME}"
OutFile "Local-Assistant-${EDITION}-Setup.exe"
InstallDir "$LOCALAPPDATA\Programs\Local Assistant\${EDITION}"
VIProductVersion "1.2.0.0"
VIAddVersionKey /LANG=1033 "ProductName" "${NAME}"
VIAddVersionKey /LANG=1033 "FileDescription" "${NAME} Setup for Windows x64"
VIAddVersionKey /LANG=1033 "FileVersion" "1.2.0"
VIAddVersionKey /LANG=1033 "ProductVersion" "1.2.0"
VIAddVersionKey /LANG=1033 "LegalCopyright" "Third-party licenses included in the application folder."
!define MUI_ICON "assistant.ico"
!define MUI_UNICON "assistant.ico"
!define MUI_WELCOMEFINISHPAGE_BITMAP "welcome.bmp"
!define MUI_WELCOMEFINISHPAGE_BITMAP_STRETCH "FitControl"
!define MUI_WELCOMEPAGE_TITLE "Install ${NAME}"
!define MUI_WELCOMEPAGE_TEXT "${MESSAGE}$\r$\n$\r$\nChoose the desktop app or Browser Lite from the Start menu. Lite uses smaller models and shorter replies. Both include Python.$\r$\n$\r$\nFor local AI chat, open Ollama and choose a model in the app. Existing models are reused. No models are downloaded during setup."
!define MUI_FINISHPAGE_RUN "$INSTDIR\${EXE}"
!define MUI_FINISHPAGE_RUN_TEXT "Open ${NAME}"
!define MUI_FINISHPAGE_SHOWREADME
!define MUI_FINISHPAGE_SHOWREADME_TEXT "Add a desktop shortcut"
!define MUI_FINISHPAGE_SHOWREADME_FUNCTION DesktopShortcut
!define MUI_FINISHPAGE_SHOWREADME_NOTCHECKED
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"
Var portable
!macro CheckClosed
 System::Call 'kernel32::OpenMutexW(i 0x100000, i 0, w "Local\LocalAssistant.609eb2e0.${EDITION}") p.r0'
 ${If} $0 != 0
   System::Call 'kernel32::CloseHandle(p r0)'
   MessageBox MB_ICONINFORMATION|MB_OK "Close ${NAME} and try again." /SD IDOK
   Abort
 ${EndIf}
!macroend
Function .onInit
 ${IfNot} ${RunningX64}
 ${OrIfNot} ${AtLeastWin10}
   MessageBox MB_OK|MB_ICONSTOP "This app requires 64-bit Windows 10 or 11." /SD IDOK
   Abort
 ${EndIf}
 StrCpy $portable "0"
 ${GetParameters} $0
 ClearErrors
 ${GetOptions} $0 "/PORTABLE" $1
 ${IfNot} ${Errors}
   StrCpy $portable "1"
 ${EndIf}
 !insertmacro CheckClosed
FunctionEnd
Function un.onInit
 !insertmacro CheckClosed
FunctionEnd
Function DesktopShortcut
 CreateShortcut "$DESKTOP\${NAME}.lnk" "$INSTDIR\${EXE}"
FunctionEnd
Section
 SetShellVarContext current
 SetOutPath "$INSTDIR"
 File /r "stage\${EDITION}\*.*"
 ${If} $portable != "1"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateShortcut "$SMPROGRAMS\${NAME}.lnk" "$INSTDIR\${EXE}"
  CreateShortcut "$SMPROGRAMS\${NAME} - Browser Lite.lnk" "$INSTDIR\${EXE}" "--browser-lite"
  WriteRegStr HKCU "${KEY}" "DisplayName" "${NAME}"
  WriteRegStr HKCU "${KEY}" "DisplayVersion" "1.2.0"
  WriteRegStr HKCU "${KEY}" "DisplayIcon" "$INSTDIR\${EXE}"
  WriteRegStr HKCU "${KEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${KEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegDWORD HKCU "${KEY}" "NoModify" 1
  WriteRegDWORD HKCU "${KEY}" "NoRepair" 1
  ${GetSize} "$INSTDIR" "/S=0K" $0 $1 $2
  WriteRegDWORD HKCU "${KEY}" "EstimatedSize" "$0"
 ${EndIf}
SectionEnd
Section "Uninstall"
 SetShellVarContext current
 Delete "$SMPROGRAMS\${NAME}.lnk"
 Delete "$SMPROGRAMS\${NAME} - Browser Lite.lnk"
 Delete "$DESKTOP\${NAME}.lnk"
 !include "uninstall-${EDITION}.nsh"
 Delete "$INSTDIR\Uninstall.exe"
 RMDir "$INSTDIR"
 DeleteRegKey HKCU "${KEY}"
SectionEnd
