"""Application entry point for the Medical Image Analysis System."""


def main():
    """Load the GUI and report an actionable message for missing packages."""
    try:
        from gui.app import main as run_application
    except ModuleNotFoundError as error:
        if error.name not in {"pygame", "numpy", "PIL"}:
            raise
        raise SystemExit(
            f"The '{error.name}' package is unavailable in this Python environment.\n"
            "Run the application with the project environment:\n"
            r"  .\.venv\Scripts\python.exe main.py"
            "\nInstall dependencies into that environment with:\n"
            r"  .\.venv\Scripts\python.exe -m pip install -r requirements.txt"
        ) from None

    run_application()


if __name__ == "__main__":
    main()
