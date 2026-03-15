# AI-Assisted QR Maintenance System
## Setup & System Instructions

---

## Project Structure

```
project/
├── server.js              ← Node.js backend
├── package.json           ← Dependencies
├── uploads/               ← Uploaded complaint photos (auto-created)
└── public/
    └── report.html        ← Resident complaint page (served after QR scan)
```

---

## Step 1: Install Node.js

Download from https://nodejs.org (choose LTS version — v18 or v20).

---

## Step 2: Start Up Instructions (After Every Restart)

Every time you restart your laptop, you need to follow these two steps to get the system running locally:

1. **Start the local server:**
   Open a terminal in your project folder (`AI-Assisted QR maintenance`) and run:
   ```bash
   node server.js
   ```

2. **Start ngrok (for mobile testing):**
   Open a *second* terminal in the same folder and run:
   ```bash
   ngrok http 3000
   ```
   *(or `.\ngrok.exe http 3000` depending on your setup)*

> **Note:** You no longer need to update the `BASE_URL` in your `.env` file! The application automatically detects the new ngrok URL and embeds it into the QR codes dynamically.

---

## Step 3: Install Project Dependencies

Open a terminal in the project folder and run:

```bash
npm install
```

This installs: Express (web server), Multer (file uploads), QRCode (QR generation), UUID.

---

## Step 4: Generate QR Codes for Each Flat

Open this URL in your browser to download a QR code image for any flat:

```
http://localhost:3000/api/qr/generate?flat=A101&block=A&floor=1
```

Change `flat`, `block`, and `floor` for each unit.

**When scanned, the QR code opens:**
```
http://localhost:3000/report?flat=A101&block=A&floor=1
```

The flat details are automatically filled in on the complaint form.

---

## Step 5: How the Complaint Flow Works

1. Resident scans the QR code on their flat's wall
2. Browser opens `report.html` with flat details pre-filled
3. Resident uploads a photo (camera or gallery), selects problem type and urgency
4. They click Submit → POST request goes to `/api/report`
5. Server saves the complaint, assigns a worker team, returns a reference ID
6. Resident sees confirmation screen with their reference number

---

## API Endpoints

| Method | URL | What it does |
|--------|-----|--------------|
| GET | `/report?flat=&block=&floor=` | Opens the complaint form |
| POST | `/api/report` | Submits a complaint with photo |
| GET | `/api/status/:refId` | Resident checks complaint status |
| GET | `/api/admin/complaints` | Admin views all complaints |
| PATCH | `/api/admin/complaints/:refId` | Update complaint status |
| GET | `/api/qr/generate?flat=&block=&floor=` | Get QR code PNG for a flat |

---

## Environment Variables (for deployment)

Create a `.env` file:

```
PORT=3000
BASE_URL=https://your-deployed-domain.com
```

---

## Connecting the AI Model (Next Step)

In `server.js`, find this comment block:

```javascript
// ── AI Classification (placeholder — wire up your Python model here)
// In production: call your Flask/FastAPI ML endpoint
// e.g.:  const aiResult = await callMLModel(req.file.path);
//        complaint.aiCategory = aiResult.category;
```

Replace with a call to your Python CNN model endpoint:

```javascript
const axios = require('axios');
const aiRes = await axios.post('http://localhost:5000/classify', {
  imagePath: req.file.path
});
complaint.aiCategory = aiRes.data.category;
```

---

## Connecting PostgreSQL (Production)

Replace the `complaints` array in `server.js` with real database queries.
Install the PostgreSQL client:

```bash
npm install pg
```

Tables you'll need:
- `flats` (flat_id, block, floor, qr_code_url)
- `complaints` (reference_id, flat_id, photo_path, category, ai_category, urgency, description, status, assigned_to, created_at)
- `workers` (worker_id, name, type, is_available)

---

## Deploying to the Internet

Use any of these free/low-cost options:
- **Railway.app** — easiest, paste your code and deploy
- **Render.com** — free tier available
- **Vercel** — for frontend; pair with Railway for backend

Once deployed, update `BASE_URL` in your environment variables so QR codes point to the live URL.