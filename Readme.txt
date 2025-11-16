
# README-run.md
## Learning Pipeline MVP – Startup & Usage Guide

This guide explains how to run and use the Learning Pipeline MVP using the `startup.bat` launcher. The script starts the backend and both UIs automatically.

## 1. Project Structure

Ensure your project looks like:

Learning_Pipeline_1/
│── app/
│    ├── main.py
│    ├── db.py
│── streamlit_app.py
│── admin_dashboard.py
│── startup.bat
│── requirements.txt
│── learning_mvp.db

## 2. What the Script Does

- Activates virtual environment  
- Initializes DB  
- Starts backend (FastAPI)  
- Starts learner UI (Streamlit)  
- Starts admin UI (Streamlit)  
- Displays a menu:
  1. Student  
  2. Admin  
  3. Exit  

## 3. Running the System

Double-click:
    startup.bat

## 4. URLs

Backend: http://localhost:8000/docs  
Learner UI: http://localhost:8501  
Admin Dashboard: http://localhost:8502  

## 5. Troubleshooting

### Missing dependencies  
Install everything using:
    pip install -r requirements.txt

### Virtual environment missing  
Create it using:
    python -m venv venv

### Backend not responding  
Try:
    uvicorn app.main:app --reload --port 8000

## 6. Stop All Services

Use option 3 in the menu or:
    taskkill /F /IM python.exe
    taskkill /F /IM streamlit.exe
    taskkill /F /IM uvicorn.exe
