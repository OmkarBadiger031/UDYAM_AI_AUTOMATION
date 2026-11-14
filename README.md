# Udyam AI Automation System

**GERMIN8 ADVISORS - AI & Automation Intern Practical Assignment**

## Project Overview

An AI-assisted MSME Udyam Registration automation project developed using Python, Google Gemini AI, Pydantic, and Playwright.

The system is designed to:

1. Read business information from a local TXT file.
2. Extract structured information using Google Gemini AI.
3. Convert extracted information into structured JSON.
4. Validate information using Pydantic models and validation rules.
5. Identify missing or incorrect information.
6. Suggest relevant NIC codes.
7. Inspect supported fields on the Udyam registration portal.
8. Support browser automation for supported form interactions.
9. Detect validation errors and verify entered information.
10. Stop before final registration submission.

## Key Features

- AI-powered information extraction.
- Structured data validation.
- NIC code recommendations.
- Missing information detection.
- Playwright browser automation.
- Form field inspection.
- Privacy-conscious logging and report generation.
- Automated test coverage.
- Dry-run safety mode.
- Final submission protection.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Google Gemini AI | Information extraction |
| Pydantic | Data validation and structured models |
| Playwright | Browser automation |
| pytest | Automated testing |
| python-dotenv | Environment configuration |

## Project Structure

```text
UDYAM_AI_AUTOMATION/
â”‚
â”œâ”€â”€ ai/
â”œâ”€â”€ automation/
â”œâ”€â”€ reports/
â”œâ”€â”€ tests/
â”œâ”€â”€ utils/
â”œâ”€â”€ validation/
â”œâ”€â”€ input/
â”œâ”€â”€ output/
â”œâ”€â”€ logs/
â”‚
â”œâ”€â”€ config.py
â”œâ”€â”€ main.py
â”œâ”€â”€ requirements.txt
â”œâ”€â”€ pytest.ini
â”œâ”€â”€ .env.example
â””â”€â”€ README.md
```

## Installation and Setup

### 1. Clone the repository

```powershell
git clone <your-github-repository-url>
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

Configure your Gemini API key locally.

**Never upload `.env` or API keys to GitHub.**

## Running Automated Tests

Run the complete test suite:

```powershell
.\venv\Scripts\python.exe -m pytest -q
```

Latest recorded test result:

**147 passed**

Automated test results verify tested application behavior but do not establish that the live government portal workflow works correctly.

## Safety and Limitations

- Dry-run mode is enabled by default.
- Browser automation is skipped in dry-run mode.
- Earlier processing steps may still read the configured input file and send information to the configured Gemini API.
- Final registration submission is blocked by project safety configuration.
- OTP and CAPTCHA handling require manual interaction.
- Final registration submission is not automated.
- Use synthetic business information for testing.

## Privacy and Security

The project includes best-effort privacy safeguards:

- Sensitive-pattern redaction.
- Restricted report fields.
- Safer logging.
- API key protection through environment configuration.

Pattern-based redaction cannot guarantee that every sensitive value is removed. Information processed by Gemini may be transmitted to the configured API provider.

Review data handling requirements before using real business information.

## Verification Status

| Area | Status |
|---|---|
| Automated tests | 147 passed |
| Dry-run safety checks | Passed |
| SubmitGuard tests | Passed |
| Privacy-related tests | Passed |
| Live portal end-to-end workflow | Not independently verified |
| Independent security audit | Not performed |

## Disclaimer

This is an educational internship project developed for learning and demonstration purposes.

It is not an official Udyam application or government service and is not a substitute for the official registration process.
