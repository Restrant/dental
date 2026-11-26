# Dental Clinic Management System

A multi-tenant clinic management web app built with Django. Each clinic owner registers an account and manages their own patients, doctors, appointments, treatments, invoices and stock.

## Features
- **Clinic accounts**: every user owns one clinic and all data is scoped per clinic.
- **Free and Pro plans**: Free is limited to 50 patients, Pro removes the limit.
- **Patients**: add, edit, delete, list with pagination, and a profile page.
- **Dental chart**: per-tooth status and notes, with treatment history.
- **Treatment plans**: create per patient and mark completed.
- **Doctors**: add, edit, delete and list.
- **Appointments**: Scheduled, Completed or Cancelled.
- **Treatments**: diagnosis, cost, visit date and optional X-ray upload.
- **Invoices**: mark as paid and download a PDF with a QR code.
- **Prescriptions** and **expenses** tracking.
- **Inventory** with low-stock detection.
- **Dashboard** with clinic statistics, and a staff-only admin dashboard.
- **Chatbot**: keyword-based assistant for questions about patients, doctors, appointments and revenue.

## Tech stack
Python, Django, SQLite, HTML templates, ReportLab, qrcode, Pillow, WhiteNoise, Gunicorn.

## Getting started
```bash
git clone https://github.com/bod1214/dental.git
cd dental
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```
Open http://127.0.0.1:8000/

Note: this setup is for development (SQLite, DEBUG on). Set your own secret key and turn DEBUG off before deploying.

## Author
Abdelrhman Mohamed, [@bod1214](https://github.com/bod1214)
