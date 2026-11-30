# POSTORA – Email Authentication Update

This update adds:
- 6-digit email verification code on registration (5-minute expiry)
- OTP is stored as a password hash, has a 5-attempt limit and 60-second resend cooldown
- Login is blocked until the email is verified
- Forgot-password email link (5-minute expiry, one-time use)
- Passwords are stored using Werkzeug password hashing

## 1. Keep your existing `.env`
Do not replace your local `.env`. It is intentionally not included in this ZIP.
Use `.env.example` as a reference and make sure your local `.env` has these keys:

```env
SECRET_KEY=your_long_random_secret
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_HOST=localhost
DB_PORT=3306
DB_NAME=postora_db
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your_gmail@gmail.com
SMTP_PASSWORD=your_16_character_google_app_password
MAIL_FROM=your_gmail@gmail.com
```

For Gmail, use a Google App Password, not your normal Gmail password. Never share `.env` or commit it to Git.

## 2. Replace project files
Extract this ZIP and copy its contents over your current POSTORA folder. Keep your existing `.env` file and your `venv` folder. This ZIP does not contain either.

## 3. Install requirements
Open PowerShell in the POSTORA folder, activate your venv, then run:

```powershell
python -m pip install -r requirements.txt
```

## 4. Back up database, then run the additive migration
Before changing schema, export/backup `postora_db` from MySQL Workbench.
Then run:

```powershell
python create_db.py
```

The script creates missing tables and adds only the new authentication columns to `users`. It does not drop tables or delete existing records.

## 5. Start the app

```powershell
python app.py
```

Open `http://127.0.0.1:5000`.

## 6. Test the flow
1. Register with an email inbox you can access.
2. Enter the 6-digit code received by email within 5 minutes.
3. Login after verification.
4. Use **Forgot Password?** on the login page and open the reset link from your email.
5. Set a new password and login again.

If email delivery fails, check SMTP values, Gmail App Password, and whether 2-Step Verification is enabled on the Google account. The server terminal logs the underlying SMTP error; do not paste secrets when sharing errors.

## Notes
- Existing accounts are migrated as verified so existing users are not locked out.
- New registrations are created as unverified.
- Use HTTPS and disable Flask debug mode before deploying publicly.
- This app currently sends mail synchronously; for production traffic, use a mail queue and add rate limiting at the application/proxy layer.
