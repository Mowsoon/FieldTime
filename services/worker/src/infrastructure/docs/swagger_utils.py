from pathlib import Path
from typing import Callable, Any

DOCS_DIR = Path(__file__).parent / "yaml"


def swagger_from_file(filename: str) -> Callable[[Any], Any]:
    def decorator(func: Callable[[Any], Any]) -> Callable[[Any], Any]:
        found_files = list(DOCS_DIR.rglob(filename))

        if found_files:
            try:
                with open(found_files[0], "r", encoding="utf-8") as f:
                    func.__doc__ = f.read()
            except Exception as e:
                func.__doc__ = f"---\nsummary: Error reading {filename} ({str(e)})"
        else:
            func.__doc__ = f"---\nsummary: Documentation missing for {filename}"

        return func

    return decorator
