@echo off
call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul || exit /b 1
cd /d D:\src\eZeus
if not exist ..\obj mkdir ..\obj
set L=D:\src\ezlibs
cl /nologo /c /std:c++17 /O2 /EHsc /MD /DNOISE_STATIC=1 /MP /bigobj /w /DNDEBUG /DWIN32 /D_USE_MATH_DEFINES /DNOMINMAX /FIcmath /I. /I..\ezinc /Fo..\obj\ @..\sources.rsp > ..\build_cl.log 2>&1
if errorlevel 1 (echo CL_FAILED & exit /b 1)
cl /nologo /c /O2 /EHsc /MD /DNOISE_STATIC=1 /w /I..\libnoise\src /I..\libnoise\src\noise /Fo..\obj\ ..\libnoise\src\noisegen.cpp ..\libnoise\src\module\perlin.cpp ..\libnoise\src\module\modulebase.cpp >> ..\build_cl.log 2>&1
if errorlevel 1 (echo NOISE_FAILED & exit /b 1)
link /nologo /OUT:..\eZeus-fireball.exe /SUBSYSTEM:CONSOLE ..\obj\*.obj %L%\SDL2-2.30.5\lib\x64\SDL2.lib %L%\SDL2_ttf-2.22.0\lib\x64\SDL2_ttf.lib %L%\SDL2_mixer-2.8.0\lib\x64\SDL2_mixer.lib %L%\SDL2_image-2.8.2\lib\x64\SDL2_image.lib shell32.lib user32.lib > ..\build_link.log 2>&1
if errorlevel 1 (echo LINK_FAILED & exit /b 1)
echo BUILD_OK
