"""
Upload API (Module 1 of the project spec).

POST /api/datasets/upload
GET  /api/datasets
GET  /api/datasets/{id}
"""

from fastapi import APIRouter, File, HTTPException, UploadFile, status
from fastapi.params import Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db
from app.models.entities import Dataset
from app.models.schemas import DatasetOut
from app.services.file_ingestion import (
    FileTooLargeError,
    UnsupportedFileTypeError,
    parse_dataset,
    save_upload,
)

router = APIRouter(prefix="/api/datasets", tags=["datasets"])


@router.post("/upload", response_model=DatasetOut, status_code=status.HTTP_201_CREATED)
async def upload_dataset(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
) -> Dataset:
    file_bytes = await file.read()

    try:
        async with save_upload(file_bytes, file.filename) as dest_path:
            df = parse_dataset(dest_path)
    except UnsupportedFileTypeError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except FileTooLargeError as exc:
        raise HTTPException(status_code=413, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Could not parse file: {exc}")

    dataset = Dataset(
        filename=file.filename,
        file_type=dest_path.suffix.lower(),
        file_path=str(dest_path),
        row_count=len(df),
        column_count=len(df.columns),
    )
    db.add(dataset)
    await db.flush()
    await db.refresh(dataset)

    return dataset


@router.get("", response_model=list[DatasetOut])
async def list_datasets(db: AsyncSession = Depends(get_db)) -> list[Dataset]:
    result = await db.execute(select(Dataset).order_by(Dataset.uploaded_at.desc()))
    return list(result.scalars().all())


@router.get("/{dataset_id}", response_model=DatasetOut)
async def get_dataset(dataset_id: str, db: AsyncSession = Depends(get_db)) -> Dataset:
    result = await db.execute(select(Dataset).where(Dataset.id == dataset_id))
    dataset = result.scalar_one_or_none()
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return dataset
