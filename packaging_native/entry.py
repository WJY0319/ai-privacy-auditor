"""Entry point for the portable distribution."""
import sys

if sys.argv[1:] == ["--pdf-worker"]:
    from auditor.pdf import worker
    worker()
else:
    from auditor.launch import main
    if sys.platform == "win32":
        # Avoid passing the frozen runtime's DLL search directory to Chrome.
        import ctypes
        if not ctypes.windll.kernel32.SetDllDirectoryW(None):
            raise ctypes.WinError()
    main()
