"""Entry point for the portable distribution."""
import sys

if sys.argv[1:] == ["--pdf-worker"]:
    from auditor.pdf import worker
    worker()
else:
    from auditor.launch import main
    main()
