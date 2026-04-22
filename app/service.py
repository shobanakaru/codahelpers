from __future__ import annotations

from io import BytesIO
from typing import Iterable

import pandas as pd
import requests

from app.config import Settings, get_settings
from app.models import StudyInputRow, StudyResultRow

MRNO_COLUMNS = ("mrno", "MRNO")
ACCESSION_COLUMNS = (
    "accesionno",
    "accessionno",
    "accesion_number",
    "accession_number",
    "AccessionNo",
    "AccessionNumber",
)


def _first_matching_column(df: pd.DataFrame, candidates: Iterable[str]) -> str | None:
    for candidate in candidates:
        if candidate in df.columns:
            return candidate
    lowered = {str(column).strip().lower(): column for column in df.columns}
    for candidate in candidates:
        match = lowered.get(candidate.strip().lower())
        if match is not None:
            return str(match)
    return None


def read_input_csv(file_bytes: bytes) -> list[StudyInputRow]:
    df = pd.read_csv(BytesIO(file_bytes), dtype=str).fillna("")
    mrno_column = _first_matching_column(df, MRNO_COLUMNS)
    accession_column = _first_matching_column(df, ACCESSION_COLUMNS)

    if mrno_column is None or accession_column is None:
        raise ValueError(
            "Input CSV must contain MRNO and accession number columns. "
            "Supported accession headers: accession_number, accesion_number, accessionno, accesionno."
        )

    rows: list[StudyInputRow] = []
    for _, row in df.iterrows():
        mrno = str(row[mrno_column]).strip()
        accesionno = str(row[accession_column]).strip()
        if not mrno and not accesionno:
            continue
        rows.append(StudyInputRow(mrno=mrno, accesionno=accesionno))
    return rows


def _orthanc_auth(settings: Settings) -> tuple[str, str] | None:
    if settings.orthanc_username:
        return (settings.orthanc_username, settings.orthanc_password)
    return None


def _normalize(value: str) -> str:
    return str(value or "").strip()


def _fetch_study_details(
    session: requests.Session,
    settings: Settings,
    orthanc_study_id: str,
) -> dict:
    response = session.get(
        f"{settings.orthanc_base_url}/studies/{orthanc_study_id}",
        auth=_orthanc_auth(settings),
        timeout=settings.orthanc_timeout_seconds,
    )
    response.raise_for_status()
    return response.json()


def _is_matching_patient(study_details: dict, mrno: str) -> bool:
    if not _normalize(mrno):
        return True

    main_tags = study_details.get("MainDicomTags", {}) or {}
    patient_id = _normalize(main_tags.get("PatientID", ""))
    return patient_id == _normalize(mrno)


def _fetch_result_for_row(
    session: requests.Session,
    settings: Settings,
    row: StudyInputRow,
) -> StudyResultRow:
    response = session.post(
        f"{settings.orthanc_base_url}/tools/find",
        json={
            "Level": "Study",
            "Query": {
                "AccessionNumber": row.accesionno,
            },
        },
        auth=_orthanc_auth(settings),
        timeout=settings.orthanc_timeout_seconds,
    )
    response.raise_for_status()
    study_ids = response.json()

    if not study_ids:
        return StudyResultRow(
            uid="",
            mrno=row.mrno,
            accesionno=row.accesionno,
            status="Image Not Present",
        )

    matched_study: dict | None = None
    for study_id in study_ids:
        study_details = _fetch_study_details(session, settings, str(study_id))
        if _is_matching_patient(study_details, row.mrno):
            matched_study = study_details
            break

    if matched_study is None:
        return StudyResultRow(
            uid="",
            mrno=row.mrno,
            accesionno=row.accesionno,
            status="Image Not Present",
        )

    main_tags = matched_study.get("MainDicomTags", {}) or {}
    patient_id = _normalize(main_tags.get("PatientID", row.mrno)) or row.mrno
    accession_number = _normalize(main_tags.get("AccessionNumber", row.accesionno)) or row.accesionno
    study_uid = _normalize(main_tags.get("StudyInstanceUID", ""))
    if not study_uid:
        patient_main = matched_study.get("PatientMainDicomTags", {}) or {}
        study_uid = _normalize(patient_main.get("StudyInstanceUID", ""))
    if not study_uid:
        study_uid = _normalize(matched_study.get("ID", ""))

    return StudyResultRow(
        uid=study_uid,
        mrno=patient_id,
        accesionno=accession_number,
        status="Image Present",
    )


def check_studies(
    input_rows: list[StudyInputRow],
    settings: Settings | None = None,
) -> list[StudyResultRow]:
    settings = settings or get_settings()
    if not settings.orthanc_base_url:
        raise ValueError("ORTHANC_BASE_URL is missing. Add it to your .env file.")

    with requests.Session() as session:
        return [
            _fetch_result_for_row(session, settings, row)
            for row in input_rows
        ]


def results_to_excel_bytes(results: list[StudyResultRow]) -> bytes:
    df = pd.DataFrame(
        [
            {
                "uid": row.uid,
                "mrno": row.mrno,
                "accesionno": row.accesionno,
                "status": row.status,
            }
            for row in results
        ]
    )
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="study_check")
    output.seek(0)
    return output.getvalue()
