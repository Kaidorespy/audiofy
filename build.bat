@echo off
cd /d "%~dp0"

echo building audiofy...

pyinstaller --noconfirm --onedir --windowed ^
    --name "audiofy" ^
    --hidden-import windnd ^
    audiofy.pyw

echo.
echo done! check the dist\audiofy folder
pause
