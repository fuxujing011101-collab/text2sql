%1 mshta vbscript:CreateObject("Shell.Application").ShellExecute("cmd.exe","/c %~s0 ::","","runas",1)(window.close)&&exit
cd /d "%~dp0"
::@echo off
dir /s /a-d/b *.* >templist.txt
for /f "usebackq delims==" %%i in (templist.txt) do (
copy "%%i"  "%%i".bak
del  "%%i"
copy "%%i.bak"  "%%i"
del  "%%i.bak"
)
pause
