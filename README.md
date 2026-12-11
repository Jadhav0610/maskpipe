## Key Features

- **PII Detection:** Identifies sensitive information such as email addresses, phone numbers, PAN, Aadhaar, GSTIN, IFSC and UPI IDs.
- **Pattern-Based Detection:** Uses regular expressions to identify structured personal information.
- **Data Validation:** Applies format and checksum validation to improve detection reliability.
- **Context-Aware Detection:** Uses surrounding keywords and context to improve detection confidence.
- **NER-Based Detection:** Supports person and address detection using named entity recognition.
- **PII Redaction:** Replaces sensitive information according to configurable policy profiles.
- **Secure Hashing:** Generates consistent, salt-dependent fingerprints for detected values.
- **Audit Logging:** Maintains audit records without storing original sensitive values.
- **REST API:** Provides FastAPI endpoints for health checks, scanning and redaction.