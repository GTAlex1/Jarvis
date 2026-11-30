# Textos de licencia de componentes nativos

Se conservan textos de los proyectos de origen. Las referencias a una licencia o rama de upstream son evidencia de los términos publicados, con el alcance y las incertidumbres de la [auditoría](../docs/licencias.md).

| Texto | Origen |
| --- | --- |
| [CPython 3.12.10](CPython-3.12.10.txt) | `LICENSE.txt` de la [distribución oficial embebible para Windows x64](https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip). Incluye bzip2 y libffi. |
| [libmpdec 2.5.1](libmpdec-2.5.1.txt) | `LICENSE.txt` del [paquete oficial mpdecimal 2.5.1](https://www.bytereef.org/software/mpdecimal/releases/mpdecimal-2.5.1.tar.gz), correspondiente a la [copia vendorizada por Python](https://github.com/python/cpython/tree/v3.12.10/Modules/_decimal/libmpdec). |
| [Expat 2.7.1](Expat-2.7.1.txt) | [Texto oficial](https://github.com/libexpat/libexpat/blob/R_2_7_1/expat/COPYING). |
| [XZ 5.2.5](XZ-5.2.5.txt) | [Términos por componente de XZ Utils](https://github.com/tukaani-project/xz/blob/v5.2.5/COPYING). |
| [Tcl 8.6.15](Tcl-8.6.15.txt) | [Texto del tag de Tcl](https://github.com/tcltk/tcl/blob/core-8-6-15/license.terms). |
| [Tk 8.6.15](Tk-8.6.15.txt) | `_tk_data/license.terms` del ejecutable RC5. [Fuente de Tk](https://github.com/tcltk/tk/blob/core-8-6-15/license.terms). |
| [OpenSSL 3.0.16](OpenSSL-3.0.16.txt) | [Texto oficial](https://github.com/openssl/openssl/blob/openssl-3.0.16/LICENSE.txt). |
| [zlib 1.3.1](zlib-1.3.1.txt) | [Texto oficial](https://github.com/madler/zlib/blob/v1.3.1/LICENSE). |
| [PortAudio 19.7.0](PortAudio-19.7.0.txt) | [Texto del tag declarado en la receta](https://github.com/PortAudio/portaudio/blob/v19.7.0/LICENSE.txt). |
| [Kaldi](Kaldi.txt) y [OpenFst](OpenFst.txt) | Avisos de las ramas utilizadas como origen por la receta de Vosk ([Kaldi](https://github.com/alphacep/kaldi/blob/vosk-android/COPYING) y [OpenFst](https://github.com/alphacep/openfst/blob/master/COPYING)). La receta usa ramas móviles. |
| [OpenBLAS 0.3.20](OpenBLAS-0.3.20.txt), [CLAPACK 3.2.1](CLAPACK-3.2.1.txt) y [libf2c](CLAPACK-libf2c.txt) | [OpenBLAS](https://github.com/OpenMathLib/OpenBLAS/blob/v0.3.20/LICENSE) y [CLAPACK](https://github.com/alphacep/clapack/tree/v3.2.1), declarados por la receta de Vosk. |
| [GPL 3.0](GCC-GPL-3.0.txt) y [excepción GCC 3.1](GCC-Runtime-Exception-3.1.txt) | [GCC](https://www.gnu.org/licenses/gcc-exception-3.1.html). Los textos se tomaron de GCC 10.2.0. El origen de las DLL de Vosk se contrastó con GCC 10.2.1 de Debian 11 y está documentado en la auditoría. |
| [MinGW-w64 winpthreads](MinGW-w64-winpthreads.txt) | [Aviso aguas arriba de winpthreads](https://github.com/mingw-w64/mingw-w64/blob/v8.0.0/mingw-w64-libraries/winpthreads/COPYING). El binario se cotejó con el paquete 8.0.0-1 de Debian. |
| [PyInstaller 6.16.0](PyInstaller-6.16.0.txt) | [Texto oficial con la excepción del bootloader](https://github.com/pyinstaller/pyinstaller/blob/v6.16.0/COPYING.txt). |
| [CFFI 2.1.1, libffi x86/x64](CFFI-2.1.1-libffi-x86-x64.txt) | Cabeceras de licencia de `src/c/libffi_x86_x64/` en el [paquete fuente de CFFI](https://pypi.org/project/cffi/2.1.1/#files). El código de construcción de CFFI usa esta copia en Windows x64. |
| NumPy 2.2.6, [Lapack-lite](NumPy-2.2.6-lapack-lite.txt), [Dragon4](NumPy-2.2.6-dragon4.txt) y [libdivide](NumPy-2.2.6-libdivide.txt) | Textos en el tag oficial de NumPy para [Lapack-lite](https://github.com/numpy/numpy/blob/v2.2.6/numpy/linalg/lapack_lite/LICENSE.txt), [Dragon4](https://github.com/numpy/numpy/blob/v2.2.6/numpy/_core/src/multiarray/dragon4.c) y [libdivide](https://github.com/numpy/numpy/blob/v2.2.6/numpy/_core/include/numpy/libdivide/LICENSE.txt). |
