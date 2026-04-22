from __future__ import annotations

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import Response

from app.service import check_studies, read_input_csv, results_to_excel_bytes

app = FastAPI(title="Coda Study Checker", version="1.0.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/check-study-csv")
async def check_study_csv(file: UploadFile = File(...)) -> Response:
    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Please upload a CSV file.")

    try:
        file_bytes = await file.read()
        input_rows = read_input_csv(file_bytes)
        results = check_studies(input_rows)
        excel_bytes = results_to_excel_bytes(results)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return Response(
        content=excel_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": 'attachment; filename="study-check-result.xlsx"'
        },
    )
