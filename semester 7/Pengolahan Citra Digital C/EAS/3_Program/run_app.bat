@echo off
echo Menjalankan Server Web Lokal PHP X-Ray Processor...
echo Buka browser ke: http://localhost:8000/index.php
php -d extension=gd -S localhost:8000
pause
