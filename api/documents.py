import json
import logging

from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import (
    APIRouter,
    File,
    HTTPException,
    Query,
    UploadFile,
)
from fastapi import Path as PathParameter
from fastapi.responses import FileResponse
from pydantic import ValidationError

from core.config import PROJECT_ROOT
from schemas.documents import (
    DocumentListResponse,
    DocumentStepsResponse,
    DocumentSummary,
    DocumentUploadResponse,
    StoredDocumentManifest,
)
from services.ingestion import (
    MAX_REPORT_BYTES,
    parse_execution_report,
)

logger = logging.getLogger("uvicorn.error")

router = APIRouter(
    prefix="/documents",
    tags=["Documents"],
)

DOCUMENT_ROOT = PROJECT_ROOT / "storage" / "documents"

UPLOAD_CHUNK_BYTES = 1024 * 1024  # 1 MB


def load_manifest(
    document_id: UUID,
) -> StoredDocumentManifest:
    """
    Load and validate a stored manifest for a document.
    """

    manifest_path = (
        DOCUMENT_ROOT
        / document_id.hex
        / "manifest.json"
    )

    try:
        manifest_text = manifest_path.read_text(
            encoding="utf-8"
        )

    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        ) from exc

    except (OSError, UnicodeError) as exc:
        logger.error(
            "Unable to read document manifest",
            exc_info=True,
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to read document data.",
        ) from exc

    try:
        manifest = (
            StoredDocumentManifest
            .model_validate_json(
                manifest_text
            )
        )

    except ValidationError as exc:
        logger.error(
            "Stored document manifest failed validation",
            exc_info=True,
        )

        raise HTTPException(
            status_code=500,
            detail="Stored document data is invalid.",
        ) from exc

    if (
        manifest.document_id != document_id
        or manifest.step_count != len(manifest.steps)
    ):
        logger.error(
            "Stored document metadata is inconsistent"
        )

        raise HTTPException(
            status_code=500,
            detail="Stored document data is inconsistent.",
        )

    return manifest


@router.post(
    "",
    response_model=DocumentUploadResponse,
    status_code=201,
)
def upload_document(
    file: Annotated[
        UploadFile,
        File(),
    ],
) -> DocumentUploadResponse:

    try:
        filename = file.filename or ""

        if (
            not filename
            or len(filename) > 255
            or Path(filename).suffix.lower()
            not in {".html", ".htm"}
        ):
            raise HTTPException(
                status_code=415,
                detail=(
                    "Upload an HTML report with a "
                    ".html or .htm extension."
                ),
            )

        document_id = uuid4()

        DOCUMENT_ROOT.mkdir(
            parents=True,
            exist_ok=True,
        )

        final_directory = (
            DOCUMENT_ROOT
            / document_id.hex
        )

        with TemporaryDirectory(
            prefix=".upload-",
            dir=DOCUMENT_ROOT,
        ) as temporary_directory:

            staging = Path(
                temporary_directory
            )

            report_path = (
                staging / "original.html"
            )

            total_bytes = 0

            with report_path.open(
                "wb"
            ) as destination:

                while True:
                    chunk = file.file.read(
                        UPLOAD_CHUNK_BYTES
                    )

                    if not chunk:
                        break

                    total_bytes += len(
                        chunk
                    )

                    if (
                        total_bytes
                        > MAX_REPORT_BYTES
                    ):
                        raise HTTPException(
                            status_code=413,
                            detail=(
                                "Report exceeds the "
                                "30 MB upload limit."
                            ),
                        )

                    destination.write(chunk)

            if total_bytes == 0:
                raise HTTPException(
                    status_code=400,
                    detail="The uploaded file is empty.",
                )

            try:
                (
                    steps,
                    screenshots,
                ) = parse_execution_report(
                    report_path
                )

            except ValueError as exc:
                logger.warning(
                    "Uploaded report failed "
                    "extraction validation"
                )

                raise HTTPException(
                    status_code=422,
                    detail=str(exc),
                ) from exc

            for (
                relative_path,
                image_bytes,
            ) in screenshots.items():

                screenshot_path = (
                    staging
                    / relative_path
                )

                screenshot_path.parent.mkdir(
                    parents=True,
                    exist_ok=True,
                )

                screenshot_path.write_bytes(
                    image_bytes
                )

            warning_count = sum(
                len(
                    step[
                        "screenshot_format_warnings"
                    ]
                )
                for step in steps
            )

            rows_with_screenshots = sum(
                bool(step["screenshots"])
                for step in steps
            )

            manifest = {
                "document_id": str(
                    document_id
                ),
                "source_filename": filename,
                "status": "extracted",
                "step_count": len(
                    steps
                ),
                "screenshot_count": len(
                    screenshots
                ),
                "format_warning_count": (
                    warning_count
                ),
                "steps": steps,
            }

            (
                staging / "manifest.json"
            ).write_text(
                json.dumps(
                    manifest,
                    indent=2,
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            if final_directory.exists():
                raise HTTPException(
                    status_code=409,
                    detail=(
                        "Document already exists."
                    ),
                )

            staging.rename(
                final_directory
            )

            return DocumentUploadResponse(
                document_id=document_id,
                filename=filename,
                status="extracted",
                execution_rows=len(
                    steps
                ),
                screenshots=len(
                    screenshots
                ),
                rows_with_screenshots=(
                    rows_with_screenshots
                ),
                format_warnings=(
                    warning_count
                ),
            )

    except OSError as exc:
        logger.exception(
            "Document storage operation failed"
        )

        raise HTTPException(
            status_code=500,
            detail=(
                "Unable to store or process "
                "the uploaded report."
            ),
        ) from exc

    finally:
        try:
            file.file.close()
        except Exception:
            logger.warning(
                "Failed to close uploaded file",
                exc_info=True,
            )

@router.get("", response_model=DocumentListResponse)
def list_documents(
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> DocumentListResponse:
    document_ids = []

    try:
        if DOCUMENT_ROOT.exists():
            for directory in DOCUMENT_ROOT.iterdir():
                if not directory.is_dir() or directory.is_symlink():
                    continue

                # Exclude temporary upload folders and unrelated directories.
                if len(directory.name) != 32:
                    continue

                try:
                    document_id = UUID(hex=directory.name)
                except ValueError:
                    continue

                if directory.name != document_id.hex:
                    continue

                document_ids.append(document_id)

    except OSError as exc:
        logger.exception("Unable to list document storage")
        raise HTTPException(
            status_code=500,
            detail="Unable to list saved documents.",
        ) from exc

    # Stable ID ordering; upload dates are not stored yet.
    document_ids.sort(key=lambda item: item.hex)

    total = len(document_ids)
    selected_ids = document_ids[offset : offset + limit]

    documents = []

    for document_id in selected_ids:
        try:
            documents.append(get_document(document_id))
        except HTTPException as exc:
            if exc.status_code == 404:
                logger.error("Saved document directory has no manifest")
                raise HTTPException(
                    status_code=500,
                    detail="A saved document is incomplete.",
                ) from exc
            raise

    return DocumentListResponse(
        total=total,
        offset=offset,
        limit=limit,
        has_more=offset + len(documents) < total,
        documents=documents,
    )
    
@router.get(
    "/{document_id}",
    response_model=DocumentSummary,
)
def get_document(
    document_id: UUID,
) -> DocumentSummary:

    manifest = load_manifest(
        document_id
    )

    return DocumentSummary(
        document_id=manifest.document_id,
        source_filename=(
            manifest.source_filename
        ),
        status=manifest.status,
        step_count=manifest.step_count,
        screenshot_count=(
            manifest.screenshot_count
        ),
        format_warning_count=(
            manifest.format_warning_count
        ),
    )


@router.get(
    "/{document_id}/steps",
    response_model=DocumentStepsResponse,
)
def get_document_steps(
    document_id: UUID,
    offset: Annotated[
        int,
        Query(ge=0),
    ] = 0,
    limit: Annotated[
        int,
        Query(ge=1, le=100),
    ] = 20,
    q: Annotated[
        str,
        Query(max_length=200),
    ] = "",
) -> DocumentStepsResponse:

    manifest = load_manifest(
        document_id
    )

    query = q.strip().casefold()

    matching_steps = [
        step
        for step in manifest.steps
        if (
            not query
            or query
            in step.details.casefold()
            or query
            in step.timestamp.casefold()
            or query
            in step.status_text.casefold()
        )
    ]

    total = len(matching_steps)

    page = matching_steps[
        offset : offset + limit
    ]

    return DocumentStepsResponse(
        document_id=document_id,
        total=total,
        offset=offset,
        limit=limit,
        has_more=(
            offset + len(page)
            < total
        ),
        steps=page,
    )


@router.get(
    "/{document_id}/steps/{step_number}/screenshots/{screenshot_number}",
    response_class=FileResponse,
)
def get_step_screenshot(
    document_id: UUID,
    step_number: Annotated[
        int,
        PathParameter(ge=1),
    ],
    screenshot_number: Annotated[
        int,
        PathParameter(ge=1),
    ],
) -> FileResponse:

    manifest = load_manifest(
        document_id
    )

    document_directory = (
        DOCUMENT_ROOT
        / document_id.hex
    )

    step = next(
        (
            item
            for item in manifest.steps
            if item.step_number
            == step_number
        ),
        None,
    )

    if step is None:
        raise HTTPException(
            status_code=404,
            detail="Execution row not found.",
        )

    if (
        screenshot_number
        > len(step.screenshots)
    ):
        raise HTTPException(
            status_code=404,
            detail=(
                "Screenshot not found "
                "for this execution row."
            ),
        )

    relative_path = (
        step.screenshots[
            screenshot_number - 1
        ]
    )

    try:
        screenshot_directory = (
            document_directory
            / "screenshots"
        ).resolve()

        image_path = (
            document_directory
            / relative_path
        ).resolve()

        image_path.relative_to(
            screenshot_directory
        )

        image_stat = image_path.stat()

    except ValueError:
        logger.error(
            "Stored screenshot path escapes "
            "screenshots directory"
        )

        raise HTTPException(
            status_code=500,
            detail=(
                "Stored screenshot reference "
                "is invalid."
            ),
        )

    except FileNotFoundError as exc:
        logger.error(
            "Referenced screenshot file "
            "is missing"
        )

        raise HTTPException(
            status_code=500,
            detail=(
                "The referenced screenshot "
                "file is missing."
            ),
        ) from exc

    except OSError as exc:
        logger.error(
            "Unable to access screenshot storage"
        )

        raise HTTPException(
            status_code=500,
            detail=(
                "Unable to access the screenshot."
            ),
        ) from exc

    media_types = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".gif": "image/gif",
        ".webp": "image/webp",
    }

    media_type = media_types.get(
        image_path.suffix.lower()
    )

    if (
        not image_path.is_file()
        or media_type is None
    ):
        logger.error(
            "Stored screenshot is not a "
            "supported image file"
        )

        raise HTTPException(
            status_code=500,
            detail=(
                "Stored screenshot file "
                "is invalid."
            ),
        )

    return FileResponse(
        path=image_path,
        media_type=media_type,
        filename=image_path.name,
        content_disposition_type="inline",
        stat_result=image_stat,
        headers={
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )