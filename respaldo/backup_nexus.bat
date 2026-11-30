@echo off
REM =====================================================================
REM Nexus - respaldo diario en Windows con XAMPP (Plan de Respaldo, 4.2)
REM Crea C:\nexus\respaldos\nexus_AAAAMMDD_HHMM.zip y borra los de mas de 30 dias.
REM Programarlo en el Programador de tareas: diariamente a las 2:30 a. m.
REM =====================================================================
setlocal
set MYSQL_BIN=C:\xampp\mysql\bin
set DB_NAME=nexus_proyecto
set DB_USER=root
REM Si root tiene contrasena, escribala despues de -p sin espacio: set DB_PASS=-pMiClave
set DB_PASS=
REM Para tener copia fuera del equipo, cambie esta carpeta por una de Google Drive u OneDrive
set DESTINO=C:\nexus\respaldos

for /f %%i in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd_HHmm"') do set FECHA=%%i
if not exist "%DESTINO%" mkdir "%DESTINO%"
set SQL=%DESTINO%\nexus_%FECHA%.sql

"%MYSQL_BIN%\mysqldump.exe" -u %DB_USER% %DB_PASS% --single-transaction --default-character-set=utf8mb4 %DB_NAME% > "%SQL%"
if errorlevel 1 goto error
for %%A in ("%SQL%") do if %%~zA LSS 1024 goto error

powershell -NoProfile -Command "Compress-Archive -Path '%SQL%' -DestinationPath '%DESTINO%\nexus_%FECHA%.zip' -Force"
if errorlevel 1 goto error
del "%SQL%"

REM Borrar copias de mas de 30 dias
forfiles /p "%DESTINO%" /m nexus_*.zip /d -30 /c "cmd /c del @path" 2>nul

echo Respaldo OK: %DESTINO%\nexus_%FECHA%.zip
exit /b 0

:error
echo ERROR: no se pudo crear el respaldo. Revise que MySQL este encendido en XAMPP.
if exist "%SQL%" del "%SQL%"
exit /b 1
