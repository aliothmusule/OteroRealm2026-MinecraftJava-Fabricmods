// Desactiva el "Modo de edicion rapida" (QuickEdit) SOLO en la ventana de consola desde la que se ejecuta.
// Con QuickEdit activo, un clic dentro de la ventana empieza una seleccion y Windows pausa al programa en cuanto
// escribe en pantalla: el servidor se congela hasta pulsar Esc o Enter. No toca el registro ni otras consolas.
// Lo ejecuta iniciar.sh desde bash (consola_sin_quickedit en comun.sh): si se lanzara desde el .bat, cmd.exe
// restauraria el modo de la consola al terminar este programa. Se compila la primera vez con el csc.exe de
// .NET Framework (incluido en Windows 10/11); el .exe no se versiona.
using System;
using System.Runtime.InteropServices;

static class SinQuickEdit
{
    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    static extern IntPtr CreateFile(string nombre, uint acceso, uint compartir, IntPtr seg, uint disp, uint flags, IntPtr plantilla);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool GetConsoleMode(IntPtr h, out uint modo);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool SetConsoleMode(IntPtr h, uint modo);
    [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);

    const uint ENABLE_QUICK_EDIT_MODE = 0x40, ENABLE_EXTENDED_FLAGS = 0x80;

    static int Main()
    {
        // CONIN$ = bufer de entrada de la consola de esta ventana, aunque la entrada estandar este redirigida
        IntPtr h = CreateFile("CONIN$", 0xC0000000, 3, IntPtr.Zero, 3, 0, IntPtr.Zero);
        if (h == IntPtr.Zero || h == new IntPtr(-1)) return 1;
        uint modo;
        bool ok = GetConsoleMode(h, out modo) && SetConsoleMode(h, (modo & ~ENABLE_QUICK_EDIT_MODE) | ENABLE_EXTENDED_FLAGS);
        CloseHandle(h);
        return ok ? 0 : 1;
    }
}
