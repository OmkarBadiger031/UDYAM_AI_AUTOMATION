# Udyam AI Automation System

**GERMIN8 ADVISORS - AI & Automation Intern Practical Assignment**

## Project Overview

Udyam AI Automation is an educational Python project designed to assist with the preparation and validation of MSME Udyam registration information.

The project uses Python, Google Gemini AI, Pydantic, and Playwright to process business information, identify missing fields, validate data, and support browser-based form interactions.

The system is designed to:

1. Read business information from a local TXT file.
2. Extract structured information using Google Gemini AI.
3. Convert extracted information into structured JSON.
4. Validate information using Pydantic models and business rules.
5. Identify missing or invalid information.
6. Generate NIC code recommendations.
7. Inspect supported fields on the Udyam registration portal.
8. Support browser automation for explicitly mapped fields.
9. Detect validation errors and verify entered information.
10. Stop before final registration submission.

## Key Features

- AI-assisted information extraction.
- Structured JSON generation.
- Pydantic-based data validation.
- Business rule validation.
- Missing information detection.
- NIC code recommendation workflow.
- Playwright browser automation components.
- Portal field inspection.
- Privacy-conscious logging and report generation.
- Automated test coverage.
- Dry-run safety mode.
- Final submission protection.

**Implementation note:** Gemini API integration was successfully tested using synthetic business information. NIC recommendations were generated successfully, and the workflow demonstrated controlled cancellation when recommendations were not confirmed. Confirmed portal field mappings remain empty, and live portal automation has not been independently tested.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Google Gemini AI | AI-assisted information extraction |
| Pydantic | Data validation and structured models |
| Playwright | Browser automation |
| pytest | Automated testing |
| python-dotenv | Environment configuration |

## Project Structure

```text
UDYAM_AI_AUTOMATION/
|
+-- ai/
+-- automation/
+-- docs/
+-- input/
+-- reports/
+-- tests/
+-- utils/
+-- validation/
|
+-- config.py
+-- main.py
+-- requirements.txt
+-- pytest.ini
+-- .env.example
+-- README.md
```

## Installation and Setup

### 1. Clone the repository

```powershell
git clone https://github.com/OmkarBadiger031/UDYAM_AI_AUTOMATION.git
cd UDYAM_AI_AUTOMATION
```

### 2. Create a virtual environment

```powershell
python -m venv venv
```

### 3. Install dependencies

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 4. Configure environment variables

Create a local `.env` file using `.env.example` as a reference.

Add your Gemini API key locally if you intend to run AI-powered functionality.

**Never upload `.env` files or API keys to GitHub.**

## Running Automated Tests

Run the complete test suite:

```powershell
.\venv\Scripts\python.exe -m pytest -q
```

Latest recorded test result:

**147 passed**

Automated tests verify tested application behavior. They do not establish that the live government portal workflow works correctly.

## Safety and Limitations

The project includes safety controls for demonstration and testing.

- Dry-run mode is enabled by default.
- Browser automation is skipped in dry-run mode.
- Earlier processing steps may still read the configured input file.
- If Gemini is configured, earlier processing steps may transmit information to the configured API provider.
- Final registration submission is blocked by project safety configuration.
- OTP and CAPTCHA handling require manual interaction.
- Final registration submission is not automated.
- Confirmed portal field mappings are currently empty.
- Live browser form filling has not been independently verified.

**Important:** Use only fictional business information when testing or demonstrating this project. Do not use real Aadhaar, PAN, GSTIN, bank account, or other sensitive information in sample files.

## Privacy and Security

The project includes best-effort privacy safeguards:

- Sensitive-pattern redaction.
- Restricted report fields.
- Safer logging.
- API key protection through environment configuration.

Pattern-based redaction cannot guarantee that every sensitive value is removed.

Information processed by Gemini may be transmitted to the configured API provider. Review applicable data handling requirements before using any real business information.

SubmitGuard provides an additional browser-side precaution. It is not an absolute security boundary or a guarantee that every possible submission mechanism is blocked.

## Verification Status

| Area | Status |
|---|---|
| Automated test suite | 147 passed |
| Dry-run configuration | Verified enabled |
| Final submission blocking configuration | Verified enabled |
| SubmitGuard | Automated tests passed; not an absolute guarantee |
| Privacy-related tests | Passed |
| Gemini API integration | Successfully tested with synthetic data |
| NIC recommendation workflow | Successfully tested with synthetic data |
| Confirmed portal field mappings | Currently empty |
| Live portal automation | Not tested |
| Independent security audit | Not performed |

## Disclaimer

This is an educational internship project developed for learning and demonstration purposes.

It is not an official Udyam application or government service and is not a substitute for the official registration process.

The project does not guarantee successful registration, government portal compatibility, or complete prevention of every possible browser submission action.