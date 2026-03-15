# AI-Assisted QR Maintenance System (Django)

An AI-powered maintenance reporting system where residents scan a QR code, fill out a form, and submit a maintenance complaint — stored directly in MySQL via Django.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.13, Django 6 |
| Database | MySQL 8.0 |
| API | Django REST Framework |
| Frontend | HTML, CSS, Vanilla JavaScript |
| QR Generator | Python `qrcode` library |
| Public Tunnel | ngrok |

---

## Project Structure

```
AI-Assisted QR maintenance/
├── api/                  # Django app
│   ├── models.py         # Complaint database model
│   ├── views.py          # API endpoints (QR, submit, status)
│   └── migrations/       # Database migrations
├── qr_project/           # Django project config
│   ├── settings.py       # Database, apps, static file config
│   └── urls.py           # URL routing
├── templates/
│   └── report.html       # Resident-facing complaint form
├── media/                # Uploaded complaint photos (auto-created)
├── manage.py
├── requirements.txt
└── ngrok.exe             # For public URL tunneling
```

---

## Setup Instructions (First Time)

### 1. Install Python dependencies
```bash
pip install -r requirements.txt
```

### 2. Set up MySQL Database
Open MySQL Workbench or MySQL Shell and run:
```sql
CREATE DATABASE IF NOT EXISTS qrmaintenance;
```

### 3. Configure your MySQL password
Open `qr_project/settings.py` and update the `DATABASES` block:
```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'qrmaintenance',
        'USER': 'root',
        'PASSWORD': 'your_mysql_password_here',
        'HOST': 'localhost',
        'PORT': '3306',
    }
}
```

### 4. Apply database migrations
```bash
python manage.py makemigrations
python manage.py migrate
```

### 5. Create an Admin user (optional, for Django Admin dashboard)
```bash
python manage.py createsuperuser
```

---

## Running the Application

### Every time you start your computer:

**Step 1 — Start the Django server:**
```bash
python manage.py runserver 3000
```

**Step 2 — Start ngrok (in a separate terminal):**
```bash
.\ngrok.exe http 3000
```

**Step 3 — Generate the QR Code:**

Copy your ngrok URL from the terminal (e.g. `https://xxxx.ngrok-free.dev`) and open:
```
https://xxxx.ngrok-free.dev/api/qr/generate?flat=A101&block=A&floor=1
```
Print or display this QR code for residents to scan.

---

## API Endpoints

| Method | URL | Description |
|---|---|---|
| `GET` | `/api/qr/generate?flat=A101&block=A&floor=1` | Generate QR code HTML page |
| `POST` | `/api/report` | Submit a maintenance complaint |
| `GET` | `/api/status/<referenceId>` | Check complaint status |
| `GET` | `/admin/` | Django Admin dashboard |
| `GET` | `/report?flat=A101&block=A&floor=1` | Resident complaint form |

---

## Viewing Data in MySQL Workbench

1. Open MySQL Workbench and connect to `localhost` with your root user.
2. In the left sidebar under **Schemas** → expand `qrmaintenance` → expand **Tables**.
3. Right-click on **`api_complaint`** → **Select Rows - Limit 1000**.
4. All submitted complaints appear here with their reference ID, urgency, status, and photo path.