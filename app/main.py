import json
import secrets
import time
from pathlib import Path
from urllib.parse import quote
from contextlib import asynccontextmanager
from fastapi import (
    FastAPI,
    UploadFile,
    File,
    Header,
    HTTPException,
    Depends
)
from fastapi.responses import Response
from app.config import settings
from app.converter import (
    convert_csv_to_json,
    convert_json_to_csv
)
from app.logger import logger
from app.monitoring import (
    record_conversion,
    get_metrics
)


# Authentication
async def verify_api_key(
    api_key: str = Header(default=None, alias="X-API-Key")
):
    if not api_key or not secrets.compare_digest(api_key, settings.API_KEY):
        raise HTTPException(status_code=401, detail="Invalid or missing API key.")


# Application lifecycle
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Service started.")
    yield
    logger.info("Service stopped.")


# FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    description="Independent CSV and JSON conversion service.",
    version="1.0.0",
    lifespan=lifespan
)


# Read uploaded file
async def read_upload_file(file: UploadFile, expected_extension: str) -> bytes:
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is required.")
    extension = Path(file.filename).suffix.lower()
    if extension != expected_extension:
        raise HTTPException(status_code=400, detail=f"Expected {expected_extension} file.")
    max_size = settings.MAX_FILE_SIZE_MB * 1024 * 1024
    content = await file.read(max_size + 1)
    if len(content) > max_size:
        raise HTTPException(status_code=413, detail="File exceeds the maximum allowed size.")
    return content

# Generate output filename based on the original filename
def generate_output_filename(original_filename: str, output_extension: str) -> str:
    safe_filename = original_filename.replace("\\", "/")
    original_name = Path(safe_filename).name
    filename_without_extension = Path(original_name).stem
    return f"{filename_without_extension}{output_extension}"

# Common conversion handler
async def process_conversion(file: UploadFile, direction: str, expected_extension: str, converter, output_extension: str, media_type: str):
    start_time = time.perf_counter()
    try:
        content = await read_upload_file(file, expected_extension)
        logger.info("Conversion started | direction=%s | size_bytes=%d", direction, len(content))
        result = converter(content)
        if direction == "csv_to_json":
            records_count = len(json.loads(result))
        else:
            records_count = len(json.loads(content.decode("utf-8-sig")))
        duration = (time.perf_counter() - start_time) * 1000
        record_conversion(direction, True)
        logger.info(
            "Conversion completed | direction=%s | "
            "records=%d | duration_ms=%.2f",
            direction,
            records_count,
            duration
        )
        output_filename = generate_output_filename(file.filename, output_extension)
        return Response(
            content=result,
            media_type=media_type,
            headers={
                "Content-Disposition":
                    f"attachment; filename*=UTF-8''{quote(output_filename)}"
            }
        )
    except HTTPException as error:
        record_conversion(direction, False)
        logger.warning(
            "Conversion rejected | direction=%s | reason=%s",
            direction,
            error.detail
        )
        raise
    except ValueError as error:
        record_conversion(direction, False)
        logger.warning("Conversion failed | direction=%s | error=%s", direction, str(error))
        raise HTTPException(status_code=400, detail=str(error))
    except Exception:
        record_conversion(direction, False)
        logger.exception("Unexpected conversion error | direction=%s", direction)
        raise HTTPException(status_code=500, detail="Internal server error.")
    finally:
        await file.close()


# Root endpoint
@app.get("/")
async def root():
    return {
        "service": settings.APP_NAME,
        "version": "1.0.0",
        "status": "running",
        "supported_formats": ["CSV", "JSON"]
    }


# CSV to JSON
@app.post("/convert/csv-to-json")
async def csv_to_json(file: UploadFile = File(...), _: None = Depends(verify_api_key)):
    return await process_conversion(
        file=file,
        direction="csv_to_json",
        expected_extension=".csv",
        converter=convert_csv_to_json,
        output_extension=".json",
        media_type="application/json"
    )


# JSON to CSV
@app.post("/convert/json-to-csv")
async def json_to_csv(file: UploadFile = File(...), _: None = Depends(verify_api_key)):
    return await process_conversion(
        file=file,
        direction="json_to_csv",
        expected_extension=".json",
        converter=convert_json_to_csv,
        output_extension=".csv",
        media_type="text/csv; charset=utf-8"
    )


# Health check
@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "service": settings.APP_NAME
    }


# Monitoring
@app.get("/metrics", dependencies=[Depends(verify_api_key)])
async def metrics():
    return get_metrics()
