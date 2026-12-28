# Healthcare Claims ETL Pipeline

## Project Overview

This project is a Python-based ETL (Extract, Transform, Load) pipeline that processes healthcare insurance claims received from multiple clinics.

It reads clinic claim records from CSV files and insurance policy information from a JSON file. The pipeline then cleans and validates the claims, identifies rejected and duplicate records, calculates the insurer's and patient's payments, and exports the results.

## Business Problem

Healthcare clinics submit CSV files containing medical tests and procedures performed for insured patients. These files may contain:

- Inconsistent patient names and medical test codes.
- Claims submitted for patients without an active insurance policy.
- Invalid or non-positive claim costs.
- Claims that exceed the maximum allowed claim limit.
- Duplicate claims for the same patient, test, and date.

The pipeline automates the processing and validation of these records.

## ETL Pipeline Architecture

```mermaid
flowchart TD
    A[Input Files] --> B[Clinic CSV Files]
    A --> C[Insurance Policies JSON]

    subgraph EXTRACT[1. EXTRACT]
        B --> D[extract_claims]
        C --> E[load_policies]
        D --> F[Combine Claims from All Clinics]
        E --> G[Load Active Policies and Coverage Rates]
    end

    subgraph TRANSFORM[2. TRANSFORM]
        F --> H[transform_claims]
        G --> H
        H --> I[Clean Names and Test Codes]
        I --> J[Validate Policy and Claim Cost]
        J --> K[Check Maximum Claim Limit]
        K --> L[Detect Duplicate Claims]
        L --> M[Calculate Insurer and Patient Payments]
        M --> N{Claim Status}
        N -->|Approved| O[Approved Claims]
        N -->|Rejected| P[Rejected Claims with Reasons]
    end

    subgraph LOAD[3. LOAD]
        O --> Q[load_outputs]
        P --> Q
        Q --> R[approved_claims.csv]
        Q --> S[rejected_claims.csv]
        Q --> T[clinic_summary.json]
    end
```

## ETL Process

### 1. Extract

- Read insurance policies and coverage rates from `insurance_policies.json`.
- Read claim records from all clinic CSV files.
- Extract the clinic name from each CSV filename.
- Combine the claims into one collection for processing.

### 2. Transform

- Standardize patient names by removing extra whitespace and applying title case.
- Standardize test codes by removing surrounding whitespace and converting them to uppercase.
- Convert claim costs to numeric values and reject invalid or non-positive costs.
- Check whether each patient has an active insurance policy.
- Reject claims that exceed the maximum claim limit.
- Detect duplicates using the combination of `patient_id`, `test_code`, and `date`.
- Calculate the insurer's and patient's shares based on the patient's coverage tier.
- Separate approved claims from rejected claims and record rejection reasons.

### 3. Load

The pipeline generates three output files:

| Output file | Description |
|---|---|
| `approved_claims.csv` | Approved claims, including insurer and patient payment amounts. |
| `rejected_claims.csv` | Rejected claim IDs, clinic names, and rejection reasons. |
| `clinic_summary.json` | Summary statistics and insurer payouts grouped by clinic. |

## Technologies Used

- Python
- CSV module
- JSON module
- pathlib
- Regular expressions (`re`) where used for filename processing
- Python sets and dictionaries for duplicate detection and aggregation

The project uses Python's standard library and does not require external Python packages.

## Project Structure

```text
healthcare_etl_project/
├── data/
│   └── row/
│       ├── insurance_policies.json
│       ├── clinic_cairo-v1.csv
│       └── clinic_fayoum-v1.csv
├── output/
│   ├── approved_claims.csv
│   ├── rejected_claims.csv
│   └── clinic_summary.json
├── healthcare_etl.py
└── README.md
```

## How to Run

1. Make sure Python 3.10 or later is installed.
2. Place the insurance policy JSON file and clinic CSV files in the input directory.
3. Update the input and output paths in the script if your project is stored in a different location.
4. Run the Python script:

```bash
python healthcare_etl.py
```

The generated output files will be saved in the output directory specified in the script.

## Payment Calculation

For each approved claim, the pipeline calculates:

```python
insurer_pays = round(cost * coverage_rate, 2)
patient_pays = round(cost - insurer_pays, 2)
```

## Duplicate Detection Rule

A claim is considered a duplicate when the same combination of the following fields has already been processed:

```python
(patient_id, test_code, date)
```

The first valid claim is approved, while a later claim with the same combination is rejected as a duplicate.
