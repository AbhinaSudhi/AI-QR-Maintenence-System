const express = require('express');
const multer = require('multer');
const QRCode = require('qrcode');
const { v4: uuidv4 } = require('uuid');
const path = require('path');
const fs = require('fs');

require('dotenv').config();

const app = express();
const port = process.env.PORT || 3000;

// Ensure uploads directory exists
const uploadsDir = path.join(__dirname, 'uploads');
if (!fs.existsSync(uploadsDir)) {
    fs.mkdirSync(uploadsDir);
}

// Multer storage for photo uploads
const upload = multer({ dest: 'uploads/' });

// In-memory data store
let complaints = [];

// Middleware
app.use(express.static('public'));
app.use(express.json());
app.use(express.urlencoded({ extended: true }));

// Serve complaint page
app.get('/report', (req, res) => {
    res.sendFile(path.join(__dirname, 'public/report.html'));
});

// Submit a new complaint
app.post('/api/report', upload.single('photo'), (req, res) => {
    try {
        const { flatId, block, floor, category, urgency, description } = req.body;
        const photoPath = req.file ? req.file.path : null;

        const complaint = {
            referenceId: uuidv4().substring(0, 8).toUpperCase(),
            flatId: flatId || 'Unknown',
            block: block || '',
            floor: floor || '',
            category,
            urgency,
            description: description || '',
            photoPath,
            status: 'Pending',
            createdAt: new Date().toISOString(),
            aiCategory: null
        };

        // ── AI Classification (placeholder — wire up your Python model here)
        // In production: call your Flask/FastAPI ML endpoint
        // e.g.:  const aiResult = await callMLModel(req.file.path);
        //        complaint.aiCategory = aiResult.category;

        complaints.push(complaint);
        res.json({ success: true, referenceId: complaint.referenceId });
    } catch (error) {
        console.error("Error submitting report:", error);
        res.status(500).json({ success: false, error: 'Internal Server Error' });
    }
});

// Check complaint status
app.get('/api/status/:refId', (req, res) => {
    const complaint = complaints.find(c => c.referenceId === req.params.refId);
    if (complaint) {
        res.json({ success: true, complaint });
    } else {
        res.status(404).json({ success: false, error: 'Complaint not found' });
    }
});

// Admin view all complaints
app.get('/api/admin/complaints', (req, res) => {
    res.json({ success: true, complaints });
});

// Admin update complaint status
app.patch('/api/admin/complaints/:refId', (req, res) => {
    const { status } = req.body;
    const complaint = complaints.find(c => c.referenceId === req.params.refId);
    if (complaint && status) {
        complaint.status = status;
        res.json({ success: true, complaint });
    } else {
        res.status(404).json({ success: false, error: 'Complaint not found or invalid data' });
    }
});

// Generate QR Code Page
app.get('/api/qr/generate', async (req, res) => {
    const { flat, block, floor } = req.query;
    // Dynamically get the host (ngrok URL) from the request to ensure the QR code works on mobile
    const host = req.headers['x-forwarded-host'] || req.get('host');
    const protocol = req.headers['x-forwarded-proto'] || req.protocol;
    const baseUrl = process.env.BASE_URL || `${protocol}://${host}`;
    const targetUrl = `${baseUrl}/report?flat=${encodeURIComponent(flat || '')}&block=${encodeURIComponent(block || '')}&floor=${encodeURIComponent(floor || '')}`;

    try {
        // Generate QR code as Data URI
        const qrDataUrl = await QRCode.toDataURL(targetUrl, {
            width: 300,
            margin: 2,
            color: {
                dark: '#000000',
                light: '#ffffff'
            }
        });

        const html = `
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>QR Code for ${flat || 'Report'}</title>
            <style>
                body {
                    margin: 0;
                    padding: 0;
                    min-height: 100vh;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    font-family: 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
                    background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
                }
                .card {
                    background: white;
                    padding: 2.5rem;
                    border-radius: 16px;
                    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.1);
                    text-align: center;
                    max-width: 400px;
                    width: 90%;
                    transition: transform 0.3s ease;
                }
                .card:hover {
                    transform: translateY(-5px);
                }
                .title {
                    color: #2c3e50;
                    font-size: 1.5rem;
                    margin: 0 0 0.5rem 0;
                    font-weight: 600;
                }
                .subtitle {
                    color: #7f8c8d;
                    margin: 0 0 2rem 0;
                    font-size: 0.95rem;
                }
                .qr-container {
                    background: white;
                    padding: 1rem;
                    border-radius: 12px;
                    border: 2px dashed #e2e8f0;
                    margin-bottom: 2rem;
                    display: inline-block;
                }
                .qr-image {
                    max-width: 100%;
                    height: auto;
                    display: block;
                }
                .btn {
                    display: inline-block;
                    background: #3498db;
                    color: white;
                    text-decoration: none;
                    padding: 0.8rem 1.5rem;
                    border-radius: 8px;
                    font-weight: 500;
                    transition: all 0.2s ease;
                    box-shadow: 0 4px 6px rgba(52, 152, 219, 0.2);
                }
                .btn:hover {
                    background: #2980b9;
                    box-shadow: 0 6px 12px rgba(52, 152, 219, 0.3);
                    transform: translateY(-2px);
                }
            </style>
        </head>
        <body>
            <div class="card">
                <h1 class="title">Maintenance Report QR</h1>
                <p class="subtitle">Unit: ${flat || 'N/A'} | Block: ${block || 'N/A'} | Floor: ${floor || 'N/A'}</p>
                <div class="qr-container">
                    <img src="${qrDataUrl}" alt="QR Code" class="qr-image" />
                </div>
                <div>
                    <a href="${qrDataUrl}" download="qr-flat-${flat || 'unknown'}.png" class="btn">
                        Download QR Code
                    </a>
                </div>
            </div>
        </body>
        </html>
        `;
        res.send(html);
    } catch (err) {
        console.error("QR Code Error:", err);
        res.status(500).json({ error: 'Failed to generate QR code' });
    }
});

app.listen(port, '0.0.0.0', () => {
    console.log(`✅  Server running at http://localhost:${port}`);
    console.log(`📋  Complaint page: http://localhost:${port}/report?flat=A101&block=A&floor=1`);
    console.log(`🔲  Generate QR:    http://localhost:${port}/api/qr/generate?flat=A101&block=A&floor=1`);
});