# Test cases

## Automated tests
`python -m unittest test_crypto -v` runs 12 tests on the encryption engine. Result: **12 of 12 pass**.

## Test cases from the project brief
| # | Test case | Expected result | Covered by automated test | Manual result |
|---|---|---|---|---|
| 1 | Encrypt a TXT file | Encryption successful | `test_round_trip_text` | |
| 2 | Encrypt a PDF file | Encryption successful | `test_round_trip_binary` | |
| 3 | Encrypt an image | Encryption successful | `test_round_trip_binary` | |
| 4 | Decrypt with correct password | Original file restored | `test_round_trip_text` | |
| 5 | Decrypt with incorrect password | Error displayed | `test_wrong_password_fails` | |
| 6 | Decrypt modified ciphertext | Authentication failure | `test_tampered_ciphertext_fails`, `test_tampered_header_fails` | |
| 7 | Select an unsupported file | Appropriate error displayed | `test_not_our_file`, `test_truncated_file` | |
| 8 | Select an empty file | Handled correctly | `test_empty_file_round_trip` | |
| 9 | Enter an empty password | Validation error | `test_empty_password_rejected` | |
| 10 | Encrypt the same file twice | Different encrypted outputs | `test_unique_salt_and_nonce` | |
| 11 | Try a very large file | Application handles it safely | `test_large_file_round_trip` (8 MB); the web app refuses files over 50 MB with a clear message | |

## Extra checks
- Confirm-password mismatch shows an error.
- A password shorter than the minimum in Settings is rejected.
- `/download/<id>` for a missing id, or another user's file, returns 404.
