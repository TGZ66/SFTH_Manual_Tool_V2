@echo off
echo [*] Installing build dependencies...
python -m pip install -r requirements.txt pyinstaller

echo [*] Building main_v2.exe...
python -m PyInstaller --clean main_v2.spec

if exist "dist\main_v2.exe" (
    echo [*] Packaging SF_Manual_Tool_V2.zip for GitHub Releases...
    powershell -NoProfile -Command "Compress-Archive -Path 'dist\main_v2.exe' -DestinationPath 'SF_Manual_Tool_V2.zip' -Force"
    echo [+] Done! Output: dist\main_v2.exe and SF_Manual_Tool_V2.zip
) else (
    echo [!] Build failed.
)
pause
