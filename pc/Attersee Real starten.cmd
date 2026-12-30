@echo off
rem Startet die PC-Fassung. Beim ersten Mal wird sie gebaut (braucht das .NET SDK 11).
cd /d "%~dp0"
set ZIEL=dist\AtterseeReal.exe
if not exist "%ZIEL%" (
  where dotnet >nul 2>nul || (echo Bitte zuerst das .NET SDK 11 installieren: https://dotnet.microsoft.com/download & pause & exit /b 1)
  echo Das Spiel wird einmalig gebaut, das dauert etwa eine Minute ...
  dotnet publish AtterseeReal.csproj -c Release -r win-x64 --self-contained true -o dist -v q -nologo || (pause & exit /b 1)
)
start "" "%ZIEL%" %*
