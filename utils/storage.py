import json
from pathlib import Path
from typing import Any


def ensure_json_file(path: str | Path, default: Any) -> None:
    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    if not file_path.exists():
        atomic_write_json(file_path, default)


def read_json(path: str | Path, default: Any) -> Any:
    file_path = Path(path)
    ensure_json_file(file_path, default)
    try:
        with file_path.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ValueError(
            f"File JSON rusak dan dipertahankan tanpa perubahan: {file_path}"
        ) from exc
    except OSError as exc:
        raise OSError(f"Gagal membaca file JSON: {file_path}") from exc
    if not isinstance(data, type(default)):
        raise ValueError(
            f"Struktur file JSON tidak sesuai dan file dipertahankan: {file_path}"
        )
    return data


def atomic_write_json(path: str | Path, data: Any) -> None:
    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    temp_file = file_path.with_suffix(file_path.suffix + ".tmp")
    with temp_file.open("w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
        file.flush()
    temp_file.replace(file_path)
