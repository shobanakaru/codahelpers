# Coda Study Checker

This tool reads an input CSV with `mrno` and accession number columns, checks Orthanc for the matching study, and writes an Excel file with:

- `uid`
- `mrno`
- `accesionno`
- `status`

## Input CSV

The CSV can use any of these header names:

- `mrno`
- `MRNO`
- `accession_number`
- `accesion_number`
- `accesionno`
- `accessionno`

## Setup

1. Create a virtual environment if you want:
   `python -m venv .venv`
2. Install dependencies:
   `pip install -r requirements.txt`
3. Copy `.env.example` to `.env`
4. Update the Orthanc URL and credentials if needed

## Run API

`uvicorn app.main:app --reload`

Open:

- `http://127.0.0.1:8000/docs`

Use `POST /check-study-csv` with a CSV file upload. The API returns an Excel file.

## Run CLI

`python -m app.cli --input input.csv --output output.xlsx`

## Orthanc lookup

For each CSV row, the tool calls Orthanc `POST /tools/find` at `Study` level using:

- `AccessionNumber = accesionno`

Then it fetches each matching study using `GET /studies/{id}` and validates:

- `PatientID = mrno` when `mrno` is provided in the CSV

If a study is found, the tool uses:

- `StudyInstanceUID` as `uid`
- `PatientID` as `mrno`
- `AccessionNumber` as `accesionno`
- `Image Present` when a validated study exists in Orthanc

If no study is found, the output row will contain:

- empty `uid`
- original `mrno`
- original `accesionno`
- `Image Not Present`
