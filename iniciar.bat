@echo off
title Taap
cd /d "%~dp0"
rem Abre la app en su propia ventana (Edge en modo aplicacion). Para la version .exe usa construir_exe.bat
python desktop.py
