# 🔒 Intruder Detection System — Setup Guide

## 📁 Project Structure
```
intruder-detection/
├── backend/                  ← FastAPI REST API
│   ├── main.py               ← App entry point
│   ├── auth.py               ← Login & JWT
│   ├── database.py           ← MySQL connection & table creation
│   ├── routers/
│   │   ├── members.py        ← Register/list/delete members
│   │   └── alerts.py         ← View & manage alerts
│   ├── utils/
│   │   ├── face_utils.py     ← FaceNet embedding & matching
│   │   └── email_alert.py    ← Email notifications
│   ├── photos/               ← Stored member & snapshot photos
│   └── requirements.txt
├── ai_engine/
│   ├── yolo_detector.py      ← YOLOv8 person detection
│   ├── face_embedder.py      ← Face embedding extraction
│   └── recognition_engine.py ← Main camera loop (run separately)
├── frontend/                 ← React app
│   └── src/
│       ├── pages/            ← Login, Dashboard, Members, Register, Alerts
│       ├── components/       ← Navbar, PrivateRoute
│       └── api/api.js        ← All API calls
└── .env                      ← Configuration (DB, email, JWT secret)
```

## ⚙️ Step 1 — Configure .env
Edit `.env` and fill in your MySQL credentials, JWT secret, and Gmail details.

## 🗄️ Step 2 — Setup MySQL
```sql
CREATE DATABASE intruder_detection;
```
Tables are created automatically on first backend run.

## 🐍 Step 3 — Backend Setup
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload
```
API runs at: http://localhost:8000
API Docs at: http://localhost:8000/docs

## ⚛️ Step 4 — Frontend Setup
```bash
cd frontend
npx create-react-app . --template minimal   # first time only
npm install react-router-dom
npm start
```
App runs at: http://localhost:3000

## 🤖 Step 5 — Start AI Engine
```bash
python ai_engine/recognition_engine.py
```

## 👤 Step 6 — Create First Admin
POST http://localhost:8000/auth/register
Body: { "username": "admin", "password": "yourpassword" }
(Use the /docs page or Postman)
