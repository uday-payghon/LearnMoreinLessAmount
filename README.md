# LearnMoreinLessAmount

A responsive course-bundle storefront and private admin dashboard. No npm, pip, API keys, or virtual environment required. Python 3.10 or newer; SQLite persists your course blocks and settings in `data.sqlite3`.

## Start on macOS / VS Code

1. Unzip the project and open the `LearnMoreinLessAmount` folder in VS Code.
2. Open Terminal → New Terminal. Run `python3.10 server.py` (or `python3 server.py` if that is your installed Python).
3. Choose an admin password of at least 10 characters when prompted. The terminal does not display the password as you type. Use the same password on subsequent starts, or set the `ADMIN_PASSWORD` environment variable through your hosting platform's secret settings.
4. Visit http://127.0.0.1:8000/ for the website and http://127.0.0.1:8000/admin for the admin dashboard.
5. Sign in, set the bundle price, paste your Google Form link, save, then edit/publish the draft courses. Add as many course blocks as you need. The sample blocks are unpublished by default; publish only accurate, authorized content. To stop the server, press Ctrl+C. Keep `data.sqlite3` to retain your changes.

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

- `server.py`: standard-library HTTP server, authenticated admin API and SQLite database.
- `public/index.html`: student-facing page, responsive navigation and honest feedback callout.
- `public/admin.html`: private admin interface (API requires authentication).
- `public/style.css`: responsive design, animated background, card animations, reduced-motion support.
- `public/app.js`, `public/admin.js`: student interactions, enrollment and feedback links, course management.

## Before public launch

This is a functional local prototype, not a hardened production service. Use a production-grade application server/framework or hosting architecture, HTTPS, secure cookies (`SECURE_COOKIE=1` behind HTTPS), managed secrets, brute-force rate limiting, logging and backups. A reverse proxy can be used; configure host/port via `HOST` and `PORT` only in a properly secured environment. Do not expose this local server directly to the internet. Sessions expire after eight hours or on server restart. Add your legal terms, contact details, privacy policy and refund policy; confirm prices and access terms before accepting students. Only distribute course recordings or third-party material you own or have explicit redistribution rights for. Do not imply a third-party provider's endorsement or advertise unverified discounts. This is a storefront, not a video hosting/LMS platform; content delivery and payment verification remain manual unless separately integrated.
