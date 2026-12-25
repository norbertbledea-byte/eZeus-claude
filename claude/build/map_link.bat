@echo off
call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul 2>&1
cd /d D:\src\eZeus
set L=D:\src\ezlibs
link /nologo /OUT:..\eZeus-map.exe /MAP:..\eZeus-map.map /SUBSYSTEM:CONSOLE ..\obj\*.obj %L%\SDL2-2.30.5\lib\x64\SDL2.lib %L%\SDL2_ttf-2.22.0\lib\x64\SDL2_ttf.lib %L%\SDL2_mixer-2.8.0\lib\x64\SDL2_mixer.lib %L%\SDL2_image-2.8.2\lib\x64\SDL2_image.lib shell32.lib user32.lib || (echo LINK_FAILED & exit /b 1)
echo LINK_OK
