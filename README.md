# LearnMoreinLessAmount

A responsive course-bundle storefront and private admin dashboard. Python 3.10 or newer. Local development uses SQLite and the Python standard library; optional Supabase PostgreSQL hosting uses Psycopg.

## Start on macOS / VS Code

1. Unzip the project and open the `LearnMoreinLessAmount` folder in VS Code.
2. Open Terminal → New Terminal. Run `python3.10 server.py` (or `python3 server.py` if that is your installed Python).
3. Choose an admin password of at least 10 characters when prompted. The terminal does not display the password as you type. Use the same password on subsequent starts, or set the `ADMIN_PASSWORD` environment variable through your hosting platform's secret settings.
4. Visit http://127.0.0.1:8000/ for the website and http://127.0.0.1:8000/admin for the admin dashboard.
5. Sign in, set the bundle price, paste your Google Form link, save, then edit/publish the draft courses. Add as many course blocks as you need. The sample blocks are unpublished by default; publish only accurate, authorized content. To stop the server, press Ctrl+C. Keep `data.sqlite3` to retain your local changes.

## Database options

Without `DATABASE_URL`, the server uses `data.sqlite3` beside `server.py`; no package installation or database setup is needed. When `DATABASE_URL` is set to a PostgreSQL connection URI, the server uses PostgreSQL instead, requires TLS for non-local database hosts, and initializes the settings and courses tables automatically on startup. An explicit `sslmode=disable` is accepted only for loopback PostgreSQL connections used for local development. PostgreSQL uses the Psycopg 3 binary driver in `requirements.txt`.

Changing from SQLite to PostgreSQL does not copy existing local records. The new database is initialized with default settings and unpublished sample courses; publish or re-enter the intended catalog and settings in the admin dashboard after deployment.

## Deploy on Render with Supabase PostgreSQL

1. Create a Supabase project and set its database password. In the Supabase dashboard, open **Connect** and copy a PostgreSQL **Session pooler** URI. Session pooling works well for this small server and avoids direct-connection IPv6 availability issues on some hosts.
2. In Render, create a **Blueprint** from this repository and review `render.yaml`. The blueprint installs `requirements.txt`, runs `python server.py`, binds to `0.0.0.0`, enables secure cookies, and prompts for `DATABASE_URL` and `ADMIN_PASSWORD`.
3. Set `DATABASE_URL` in the Render service's environment settings using the Supabase URI. Keep it secret; include `sslmode=require` if it is not already present. Do not put the URI in source, `render.yaml`, a committed `.env`, or a support message.
4. Set `ADMIN_PASSWORD` to a new, unique, randomly generated password of at least 10 characters using Render's secret environment setting. **Do not reuse the previous admin password; it has been exposed and must be rotated.** Do not commit the new password. Keep the Render-provided `PORT`; the server reads it automatically.
5. Deploy. The server creates the schema automatically and seeds the sample courses only when settings are first initialized. Open the Render service URL, sign in with the new admin password, and configure the site. Check the `/api/catalog` health endpoint if the service fails to start.

The app remains a single-process Python server; Render's free web service may spin down while idle. Supabase PostgreSQL persists catalog/settings across restarts. Do not enable GitHub Pages for this application: Pages can host static files, but cannot run this Python API.

## Google Forms enrollment and payments

Create a form at https://forms.google.com/ and publish it for the intended students. Suggested questions:

- Full name
- Email address
- Mobile number (if necessary)
- Course/bundle selection
- Confirmation of the published price, included courses, access duration, and refund terms
- Payment transaction/reference number (if paying before submitting)
- Consent to enrollment terms and privacy notice

In the form description, add your verified payment instructions or a link to a reputable payment gateway. Google Forms is used for registration, not for processing the payment itself. Do not collect card numbers, CVV, passwords, UPI PINs or sensitive banking credentials. Verify payments using your payment provider before sending access instructions; a submitted reference is not proof of payment. Limit access to form responses and collect only the information you need.

Copy the published responder link (not the edit link) into Admin → Bundle & enrollment → Google Form URL. Every enroll button uses it; individual course cards can optionally use their own Google Form. The link opens in a new tab. No actual form or payment account is included in this project.

The student feedback panel starts empty and never displays sample reviews. Add a contact email in Admin → Bundle & enrollment to enable its feedback link; this opens the student's email app and sends feedback directly to that address. Feedback is not stored or published by the site.

## Project structure

- `server.py`: standard-library HTTP server and authenticated admin API; SQLite by default, PostgreSQL when `DATABASE_URL` is set.
- `requirements.txt`: Psycopg 3 PostgreSQL driver used for hosted database connections.
- `render.yaml`: Render Blueprint with secret environment values left for secure configuration.
- `tests/test_storage.py`: database selection and connection configuration checks.
- `public/index.html`: student-facing page, responsive navigation and honest feedback callout.
- `public/admin.html`: private admin interface (API requires authentication).
- `public/style.css`: responsive design, animated background, card animations, reduced-motion support.
- `public/app.js`, `public/admin.js`: student interactions, enrollment and feedback links, course management.

## Before public launch

This is a functional prototype, not a hardened production service. Use HTTPS, secure cookies (`SECURE_COOKIE=1` behind HTTPS), managed secrets, brute-force rate limiting, logging and backups. The Render Blueprint enables secure cookies and binds the service publicly; use it only after setting fresh secrets and a valid PostgreSQL URI. Never expose database credentials or admin passwords in source control. Sessions expire after eight hours or on server restart. Add your legal terms, contact details, privacy policy and refund policy; confirm prices and access terms before accepting students. Only distribute course recordings or third-party material you own or have explicit redistribution rights for. Do not imply a third-party provider's endorsement or advertise unverified discounts. This is a storefront, not a video hosting/LMS platform; content delivery and payment verification remain manual unless separately integrated.
