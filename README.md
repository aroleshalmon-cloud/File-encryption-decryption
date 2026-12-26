<img width="1425" height="683" alt="Screenshot 2026-12-10 at 8 56 55 AM" src="https://github.com/user-attachments/assets/1707596c-e7ed-48f5-865d-f91e3a88d4f5" />
<img width="1425" height="683" alt="decrypt" src="https://github.com/user-attachments/assets/a2e4c4cb-2e3b-45c0-959f-e0426fb411cb" />
<img width="1425" height="683" alt="error" src="https://github.com/user-attachments/assets/100a51f3-7adc-4405-94c7-b3997b6cc34b" />
<img width="1425" height="683" alt="encrypt-success" src="https://github.com/user-attachments/assets/a038b17c-c230-465d-8489-fe615cd13653" />
<img width="1425" height="683" alt="encrypt" src="https://github.com/user-attachments/assets/50ff874c-aead-42dc-a522-7afadc35988c" />
<img width="1425" height="683" alt="dashboard" src="https://github.com/user-attachments/assets/87cca0b3-9762-44b7-91da-a8b0c5266ed7" />
# File Vault: File Encryption and Decryption Tool

## Project introduction
File Vault is a Flask web application that encrypts and decrypts files with a password. It uses AES-256-GCM for encryption and PBKDF2-HMAC-SHA256 to turn the password into a key, so no key is ever stored. Every operation is logged in a SQLite database, and a dashboard shows totals and recent activity.

## Problem statement
Confidential files such as documents, reports and images are easy to read if a laptop is lost, a drive is shared, or a file is emailed. Many beginners use encryption without understanding keys, salts or authentication. This project provides a simple tool that encrypts files safely and shows how the underlying cryptography works.

## Features
- Encrypt and decrypt any file type (text, PDF, images and more)
- Password-based key derivation with a random salt for every file
- Authenticated encryption: a wrong password or a modified file is detected and rejected
- Dashboard with total files encrypted, total files decrypted and recent activity
- Separate encryption and decryption pages, optional confirm-password field
- Operation history with download links for each output file
- Settings page for the minimum password length
- Input validation: filenames, file size (50 MB limit), empty password, unsupported files
- Downloads are limited to the user who created the file

## Technology stack
Python 3, Flask, Flask-SQLAlchemy, SQLite, HTML/CSS with Bootstrap 5, the `cryptography` library, Git and GitHub.

## Installation instructions
1. Download the project: on the repository page click **Code → Download ZIP**, then unzip it.
2. Open a terminal inside the unzipped folder and run:
```bash
python3 -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```
3. Open http://127.0.0.1:5000 in a browser.

Flask prints a "development server" warning when it starts. That is normal for a local project.

To run the automated tests: `python -m unittest test_crypto -v` (12 tests, all passing).

## Project structure
```
file-encryption-tool/
|-- app.py              Flask routes, validation, file handling, logging
|-- crypto_engine.py    AES-256-GCM encryption and PBKDF2 key derivation
|-- models.py           users, file_operations, application_settings tables
|-- templates/          base, index (dashboard), encrypt, decrypt, history, settings
|-- static/style.css    custom styling on top of Bootstrap
|-- test_crypto.py      unit tests for the cryptography engine
|-- TEST_CASES.md       test table with expected results
|-- requirements.txt
```

### Routes
| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Dashboard |
| GET | `/encrypt` | Encryption page |
| POST | `/encrypt` | Encrypt selected file |
| GET | `/decrypt` | Decryption page |
| POST | `/decrypt` | Decrypt selected file |
| GET | `/history` | Activity history |
| GET | `/download/<id>` | Download an output file (owner only) |
| GET/POST | `/settings` | Minimum password length |

### Database
- `users`: id, username, email, created_at
- `file_operations`: id, user_id, operation_type, original_filename, output_filename, stored_filename, file_size, status, error_message, created_at
- `application_settings`: id, user_id, setting_name, setting_value

## Screenshots
![Dashboard](screenshots/dashboard.png)
![Encrypt page](screenshots/encrypt.png)
![Encryption successful](screenshots/encrypt-success.png)
![Wrong password error](screenshots/error.png)
![Decrypt page](screenshots/decrypt.png)
![History](screenshots/history.png)

## How to use
1. Open the **Encrypt** page, choose a file, enter a password (and optionally confirm it), and click *Encrypt file*.
2. Download the `.enc` file that appears.
3. Open the **Decrypt** page, choose the `.enc` file, enter the same password, and click *Decrypt file*.
4. Download the restored file. Check **History** for every past operation.

## How the encryption works
1. A random 16-byte salt and a random 12-byte nonce are created for every file.
2. PBKDF2-HMAC-SHA256 (600,000 iterations) turns the password and salt into a 256-bit key.
3. AES-256-GCM encrypts the data and adds an authentication tag.
4. The `.enc` file stores: magic bytes, iteration count, salt, nonce, ciphertext and tag.
5. Decryption repeats the steps. If the password is wrong or even one byte changed, the tag check fails and nothing is written.

## Security considerations
- Passwords and keys are never stored or logged; the database holds only file metadata.
- Wrong password and tampered file give the same message, so attackers learn nothing extra.
- A new salt and nonce for every file means the same file encrypted twice gives different output.
- Filenames pass through `secure_filename`, and stored copies get a random prefix to avoid overwriting or path tricks.
- Uploads are capped at 50 MB because files are processed in memory.
- Set a fixed `SECRET_KEY` environment variable before any real deployment.

## Future enhancements
RSA key exchange, cloud storage integration, multi-user registration and login, encrypted file sharing, QR-based key sharing, file integrity verification reports, a password generator, an Android app, and chunked authenticated encryption for very large files.
