# Valorant Scout

A Flask-based Valorant scouting report generator that analyzes team performance data.

## 🎮 Features

- Team performance analysis
- Match history scouting
- PDF report generation
- Clean, modern UI with Tailwind CSS

## 📋 Requirements

- Python 3.11+
- GRID Esports API key

## 🚀 Setup Instructions

### 1. Clone the Repository

```bash
git clone <repository-url>
cd valorant-scout
```

### 2. Create Virtual Environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env and add your GRID API key
# GRID_API_KEY=your_api_key_here
```

### 5. Run the Application

```bash
python main.py
```

The application will be available at `http://localhost:5000`

## 📁 Project Structure

```
valorant-scout/
├── backend/              # Flask services and analysis modules
├── frontend/
│   ├── static/          # CSS, JavaScript files
│   └── templates/       # Jinja2 HTML templates
├── main.py              # Flask application entry point
├── requirements.txt     # Python dependencies
├── .env.example         # Environment variables template
└── README.md           # This file
```

## 🔑 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Main page with scouting form |
| `/api/scout` | POST | Generate scouting report |
| `/health` | GET | Health check endpoint |

## 👨‍💻 About Me

This project is an open-source initiative to provide advanced analytics for Valorant teams.

## 📝 License

This project is licensed under the [MIT License](LICENSE) - see the [LICENSE](LICENSE) file for details.
