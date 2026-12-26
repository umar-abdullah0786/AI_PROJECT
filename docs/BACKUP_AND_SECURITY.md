# Local development and backup

- Bind backend and Vite to localhost; do not expose XAMPP or phpMyAdmin to the public internet.
- Use a dedicated MySQL database account, a long unique JWT_SECRET, and fictional demo records only.
- The generated credentials are publicly documented demo credentials; they must not be used in a real environment.
- Back up the database and backend/private_storage folder together. Stop backend writes before making a local backup.
- Windows PowerShell from project root, assuming default XAMPP install:
  `New-Item -ItemType Directory -Force backups`
  `& "C:\xampp\mysql\bin\mysqldump.exe" -u medisense -p --single-transaction --result-file="$PWD\backups\medisense.sql" medisense`
  `Copy-Item backend\private_storage backups\private_storage -Recurse` (if present).
- For a restore drill, create a separate disposable MySQL database, restore the dump with phpMyAdmin or the MySQL CLI, copy the associated private storage into a separate location and point a temporary environment to those copies. Run the integration tests. Do not overwrite an existing database to test restoration.
- Production gaps: HTTPS, secure cookie strategy/CSRF if required, deployment secrets, server-side distributed rate limiting, real identity verification, malware scanning, full clinical rule review, penetration testing, backup/restore drills, privacy/legal review, accessibility audit and independent model validation. This project is local academic demonstration only.
