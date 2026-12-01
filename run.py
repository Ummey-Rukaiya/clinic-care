"""Start the app:  python run.py   then open http://127.0.0.1:5000"""
from app import create_app

if __name__ == "__main__":
    create_app("clinic.db").run(debug=True)
