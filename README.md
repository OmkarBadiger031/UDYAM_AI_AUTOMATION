# Udyam AI Automation System

GERMIN8 ADVISORS - AI & Automation Intern Practical Assignment

## Project Overview

A complete, runnable AI-powered MSME Udyam Registration Automation System that:

1. Reads business information from a local TXT file
2. Understands unstructured information using Google Gemini AI
3. Converts information into structured JSON (Pydantic models)
4. Identifies missing and incorrect information
5. Validates business rules
6. Suggests NIC codes
7. Opens the actual official Udyam Registration Portal
8. Automatically fills applicable registration fields using Playwright
9. Handles dropdowns, checkboxes, radio buttons and conditional fields
10. Detects and resolves supported validation errors
11. Allows manual OTP and CAPTCHA verification
12. Verifies entered information
13. Reaches the final review stage
14. **Stops before the final Submit button** (safety guard)

## Technology Stack

- Python 3.11+
- Google Gemini API (google-genai SDK)
- Playwright for Python (Chromium)
- Pydantic v2
- Pytest
- python-dotenv
- Python logging
- JSON / TXT

No React, Django, MySQL, or Node.js.

## Project Structure

```
UDYAM_AI_AUTOMATION/
├── main.py                    # Entry point - 23-step workflow
├── config.py                  # Configuration from environment
├── requirements.txt           # Python dependencies
├── README.md                  # This file
├── .env.example               # Environment variable template
├── .gitignore                 # Git exclusions
│
├── input/                     # Input files
│   ├── business_data.txt      # Sample business data (fictional)
│   └── input_template.txt     # Fill-in template
│
├── output/                    # Generated reports
│   ├── extracted_data.json
│   ├── validation_report.json
│   ├── nic_recommendations.json
│   └── execution_report.json
│
├── ai/                        # AI integration
│   ├── gemini_client.py       # Gemini API client with retries
│   ├── extractor.py           # Information extraction
│   ├── nic_mapper.py          # NIC code classification
│   └── prompts.py             # AI prompts
│
├── validation/                # Data validation
│   ├── models.py              # Pydantic models
│   ├── validator.py           # Field validation
│   └── business_rules.py      # Government business rules
│
├── automation/                # Browser automation
│   ├── browser.py             # Browser lifecycle
│   ├── portal_inspector.py    # Page element inspection
│   ├── form_filler.py         # Form field filling
│   ├── dropdown_handler.py    # Dropdowns & conditional fields
│   ├── error_handler.py       # Error detection & handling
│   └── review_verifier.py     # Final review verification
│
├── utils/                     # Utilities
│   ├── file_reader.py         # TXT reading with encoding handling
│   ├── logger.py              # Privacy-safe logging
│   ├── privacy.py             # PII redaction
│   └── helpers.py             # JSON/helpers
│
├── reports/                   # Report generation
│   └── report_generator.py
│
├── tests/                     # Pytest tests
│   ├── test_file_reader.py
│   ├── test_extractor.py
│   ├── test_validator.py
│   ├── test_nic_mapper.py
│   ├── test_business_rules.py
│   └── test_error_handler.py
│
├── docs/                      # Research documentation
│   ├── portal_research.md
│   ├── field_mapping.md
│   └── nic_research.md
│
├── screenshots/               # Runtime screenshots
├── logs/                      # Runtime logs
```

## Installation (Windows PowerShell)

### 1. Open PowerShell in the project folder

```powershell
cd "$env:USERPROFILE\OneDrive\Desktop\UDYAM_AI_AUTOMATION"
```

### 2. Create virtual environment

```powershell
python -m venv venv
```

### 3. Activate virtual environment

```powershell
.\venv\Scripts\Activate.ps1
```

If activation fails due to execution policy:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
.\venv\Scripts\Activate.ps1
```

Or use the venv Python directly:

```powershell
.\venv\Scripts\python.exe -m pip install --upgrade pip
```

### 4. Install dependencies

```powershell
pip install -r requirements.txt
```

### 5. Install Playwright Chromium

```powershell
playwright install chromium
```

### 6. Configure Gemini API

Copy `.env.example` to `.env` and add your API key:

```powershell
copy .env.example .env
```

Edit `.env` and set:
```
GEMINI_API_KEY=your_actual_api_key
GEMINI_MODEL=gemini-2.0-flash-exp
```

Never share your `.env` file. It is gitignored.

## Execution

```powershell
python main.py
```

### Workflow (23 steps)

1. Load configuration
2. Read business_data.txt
3. Extract non-sensitive information
4. Process with Gemini AI
5. Generate structured JSON
6. Validate information
7. Identify missing/invalid fields
8. Generate NIC recommendations
9. Request NIC confirmation
10. Generate validation report
11. Pause if mandatory missing
12. Launch Playwright
13. Open Udyam portal
14. Navigate workflow
15. Fill fields
16. Manual OTP/CAPTCHA pause
17. Resume after verification
18. Handle dropdowns
19. Detect errors
20. Verify information
21. Reach final review
22. Stop before submit
23. Generate execution report

## Manual Verification

The system pauses at STEP 16 for:
- Aadhaar OTP verification (enter OTP manually in browser)
- CAPTCHA (if presented)
- Bank IFSC and account number entry (sensitive - not auto-filled)
- NIC code confirmation (if uncertain)

Press ENTER in the terminal to resume after completing manual steps.

## Testing

```powershell
pytest tests/ -v
```

Tests cover:
- TXT reading (empty, missing, unstructured files)
- PAN/IFSC/PIN/date validation
- Employee and financial validation
- NIC classification
- Error handling

Mock pages are used for isolated offline tests. Actual portal automation is tested separately against the live government portal.

## Privacy

- API key stored only in `.env` (never committed)
- Aadhaar, PAN, bank account, IFSC, OTP never logged
- Sensitive values masked in all reports
- No OTP storage
- No sensitive data uploaded to Gemini (redacted before transmission)
- `.gitignore` excludes `.env`, logs, screenshots, output JSON

## Known Limitations

- The system stops at final review; it does NOT complete registration
- Actual portal selectors depend on the live website structure (discovered at runtime)
- Bank IFSC and account number require manual entry (sensitive data)
- OTP and CAPTCHA require manual intervention
- Gemini AI features require a valid API key
- NIC code suggestions require manual confirmation when uncertain

## Safety Guarantees

- Final Submit button is NEVER clicked
- Registration is NEVER completed
- No government security measures are bypassed
- No OTP/CAPTCHA automation
- No fabricated business information used in live registration

## License

Internal project for GERMIN8 ADVISORS internship assignment.
