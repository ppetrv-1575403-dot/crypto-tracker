# 🚀 CryptoTracker AI

AI-powered cryptocurrency portfolio tracker with real-time predictions.

## ✨ Features

- 📊 Real-time cryptocurrency tracking
- 🤖 AI-powered price predictions
- 💼 Portfolio management
- 📈 Technical analysis indicators
- 🔒 Secure authentication
- 💰 Monetization ready (AdSense, affiliate links)
- 🚀 Production-ready with Docker

## 🛠 Tech Stack

- **Backend**: FastAPI, SQLAlchemy, PostgreSQL
- **Caching**: Redis
- **AI**: NumPy, Technical Analysis
- **Frontend**: Bootstrap 5, Chart.js
- **Deployment**: Docker, Nginx

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- PostgreSQL
- Redis (optional for development)

### Installation

```bash
# Clone repository
git clone https://github.com/yourusername/crypto-tracker-ai.git
cd crypto-tracker-ai

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp .env.example .env

# Edit .env with your settings
nano .env

# Run the application
make dev