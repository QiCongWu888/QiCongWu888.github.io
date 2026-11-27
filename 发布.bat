@echo off
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
cd /d "D:\2-代码项目\myblog"

echo [1/3] building site...
python build.py
if errorlevel 1 goto fail

echo [2/3] committing...
git add -A
git commit -m "post: %date% %time%" >nul 2>&1

echo [3/3] pushing to GitHub...
git push origin main
if errorlevel 1 goto fail

echo.
echo DONE. Open https://qicongwu888.github.io/ in about 1 minute.
pause
exit /b 0

:fail
echo.
echo FAILED. Read the messages above.
pause
exit /b 1
