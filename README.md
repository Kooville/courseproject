# TodoList course project

This Django application demonstrates 5 flaws from the OWASP Top 10 2021 list.

## Setup and run

Run the commands below from the repository root, the directory containing
`requirements.txt` and the `courseproject/` directory.

### Linux and macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cd courseproject
python manage.py migrate
python manage.py runserver
```

## Demonstrated flaws and fixes

1. **Broken Access Control (A01):** deleting a task does not check that it
   belongs to the logged-in user. The fix is shown in commented code.
2. **Cryptographic Failures (A02):** registration stores plaintext passwords
   and login compares plaintext passwords. The `make_password` and
   `check_password` fixes are shown in commented code.
3. **Injection (A03):** task search concatenates user input into a SQL query.
   The parameterized query fix is shown in commented code.
4. **Identification and Authentication Failures (A07):** login allows
   unlimited attempts. The session-based five-attempt lockout fix is shown in
   commented code.
5. **CSRF:** completing a task disables Django CSRF validation. Removing
   `@csrf_exempt` is the fix.
