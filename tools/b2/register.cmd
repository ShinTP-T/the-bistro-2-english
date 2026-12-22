@echo off
rem The Bistro 2 - English Edition: register this folder as the game's data folder (current user only).
rem The original installer wrote these settings; the game reads them at start-up and on loading a save.
setlocal
set "D=%~dp0"
set "D=%D:~0,-1%"
set "K=HKCU\Software\psd\The Bistro 2"
reg add "%K%\Directory" /f /v BGM /d "%D%\SOUNDS\BGM" >nul
reg add "%K%\Directory" /f /v CLEAN /d "%D%\CLEAN" >nul
reg add "%K%\Directory" /f /v COOK /d "%D%\PERSON\%%s\COOK" >nul
reg add "%K%\Directory" /f /v ENTRANCE /d "%D%\ITEM\%%s\ENTRANCE" >nul
reg add "%K%\Directory" /f /v EQUITEM /d "%D%\ITEM\%%s\EQUITEM" >nul
reg add "%K%\Directory" /f /v EVENT /d "%D%\EVENT\%%s" >nul
reg add "%K%\Directory" /f /v FLOOR /d "%D%\ITEM\%%s\FLOOR" >nul
reg add "%K%\Directory" /f /v IMAGE /d "%D%\IMAGE;%D%\world" >nul
reg add "%K%\Directory" /f /v MOVIE /d "%D%\MOVIE" >nul
reg add "%K%\Directory" /f /v ORNER /d "%D%\PERSON\Orner" >nul
reg add "%K%\Directory" /f /v SAMPLE /d "%D%\sample" >nul
reg add "%K%\Directory" /f /v SE /d "%D%\SOUNDS\SE" >nul
reg add "%K%\Directory" /f /v SPOT /d "%D%\spot" >nul
reg add "%K%\Directory" /f /v TABLEITEM /d "%D%\ITEM\%%s\TABITEM" >nul
reg add "%K%\Directory" /f /v UNIFORM /d "%D%\UNIFORM" >nul
reg add "%K%\Directory" /f /v VISITOR /d "%D%\PERSON\%%s\VISITOR" >nul
reg add "%K%\Directory" /f /v WAITER /d "%D%\PERSON\%%s\WAITER" >nul
reg add "%K%\Directory" /f /v WALL1 /d "%D%\ITEM\%%s\WALL1" >nul
reg add "%K%\Directory" /f /v WALL2 /d "%D%\ITEM\%%s\WALL2" >nul
reg add "%K%\Directory" /f /v MENU /d "%D%\menu\%%s" >nul
rem opening-hours table; without it the month-end close can crash
reg add "%K%\time" /f /v date /t REG_DWORD /d 7 >nul
reg add "%K%\time" /f /v time1 /d "070000 112959 30" >nul
reg add "%K%\time" /f /v time2 /d "113000 135959 180" >nul
reg add "%K%\time" /f /v time3 /d "140000 182959 40" >nul
reg add "%K%\time" /f /v time4 /d "183000 215959 120" >nul
reg add "%K%\time" /f /v time5 /d "220000 235959 10" >nul
reg add "%K%\time" /f /v time6 /d "000000 065959 1" >nul
echo The Bistro 2 is set up for this folder. Start bistro2.exe to play.
pause
