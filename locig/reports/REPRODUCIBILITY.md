# Windows CPU reproduction

Use Windows Python 3.10, a research root containing the private V1/V2 result layout, and locig as its child. From the research root run the commands below. The separate public checkout contains aggregate reports and code. Access to the local correspondence archives is required for numerical reproduction.

~~~powershell
.\locig\setup_environment.ps1
.\.venv_locig\Scripts\python.exe -m pytest -q locig/tests
.\.venv_locig\Scripts\python.exe locig/audit.py
.\.venv_locig\Scripts\python.exe locig/validate_archive.py
.\locig\run_autonomous.ps1
.\locig\monitor_status.ps1
~~~

The monitor reads phase, checkpoint, image count, speed, ETA, CPU, memory and free disk. stop_pipeline.ps1 requests a stop after the current frame. resume_pipeline.ps1 resumes from atomic checkpoints. A process lock rejects concurrent runs. The frozen digest identifies prediction code and configuration; the split manifest is hashed separately. For full analysis after completed geometry run finalize_research.py with the same interpreter. Keep the PC awake for active processing. The separate editor-exit verification is documented in PROCESS_LIFETIME.md. Publication requires the explicit allowlist and the authorized repository.
