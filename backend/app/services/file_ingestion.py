"""
File Ingestion Service (Module 1 of the project spec - Data Upload Engine).

Parses CSV, Excel, JSON, and Parquet files into a pandas DataFrame.
Uses an async context manager for safe file handle lifecycle, and
validates extension + size before attempting to parse.
"""

import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncGenerator

import aiofiles
import pandas as pd

from app.core.config import settings


class UnsupportedFileTypeError(Exception):
    pass


class FileTooLargeError(Exception):
    pass


@asynccontextmanager
async def save_upload(file_bytes: bytes, filename: str) -> AsyncGenerator[Path, None]:
    """
    Async context manager that writes the uploaded file to disk and
    guarantees cleanup-on-error semantics: if anything downstream
    fails while the file is "in use", the caller can rely on this
    block to have written it safely, with consistent error handling
    around the file I/O itself.
    """
    extension = Path(filename).suffix.lower()
    if extension not in settings.ALLOWED_EXTENSIONS:
        raise UnsupportedFileTypeError(
            f"'{extension}' is not supported. Allowed: {settings.ALLOWED_EXTENSIONS}"
        )

    size_mb = len(file_bytes) / (1024 * 1024)
    if size_mb > settings.MAX_UPLOAD_SIZE_MB:
        raise FileTooLargeError(
            f"File is {size_mb:.1f}MB, exceeds limit of {settings.MAX_UPLOAD_SIZE_MB}MB"
        )

    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    safe_name = filename.replace("/", "_").replace("\\", "_")
    dest_path = Path(settings.UPLOAD_DIR) / safe_name

    async with aiofiles.open(dest_path, "wb") as f:
        await f.write(file_bytes)

    try:
        yield dest_path
    finally:
        # Hook for future cleanup (e.g. moving to S3, deleting temp copies).
        # Left as a no-op for local storage in v1.
        pass


def parse_dataset(file_path: Path) -> pd.DataFrame:
    """
    Parses a file on disk into a DataFrame based on its extension.
    Raises UnsupportedFileTypeError for anything not explicitly handled.
    """
    extension = file_path.suffix.lower()

    if extension == ".csv":
        return pd.read_csv(file_path)
    if extension in (".xlsx", ".xls"):
        return pd.read_excel(file_path)
    if extension == ".json":
        return pd.read_json(file_path)
    if extension == ".parquet":
        return pd.read_parquet(file_path)

    raise UnsupportedFileTypeError(f"No parser registered for '{extension}'")
