@echo off
REM Sincronización automática con GitHub para clasificador_medico

REM Cambia al directorio del proyecto
cd /d "D:\clasificador_medico"

echo ==============================
echo 1. Trayendo cambios remotos...
echo ==============================
git pull origin main --allow-unrelated-histories

echo ==============================
echo 2. Preparando archivos locales...
echo ==============================
git add .

echo ==============================
echo 3. Creando commit...
echo ==============================
git commit -m "docs: Documentación de integración CMMS + CHANGELOG v1.5.0 + README actualizado"

echo ==============================
echo 4. Subiendo a GitHub...
echo ==============================
git push origin main

echo ==============================
echo Proceso completado.
pause
