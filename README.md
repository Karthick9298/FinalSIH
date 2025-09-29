# 🚂 Railway Traffic Control System (Vijayawada CTC Region)

A complete prototype railway traffic control system focused on the Centralized Traffic Control (CTC) region around Vijayawada Junction and surrounding stations. Features AI-powered optimization, real-time monitoring, and a modern web dashboard.

![Railway Control System](https://img.shields.io/badge/Status-Production%20Ready-green)
![Python](https://img.shields.io/badge/Python-3.11-blue)
![React](https://img.shields.io/badge/React-18+-blue)
![WebSocket](https://img.shields.io/badge/WebSocket-Real--time-orange)
![AI](https://img.shields.io/badge/AI-OR--Tools-purple)

---

## 🗺️ CTC Region Coverage

This system simulates railway traffic control for the **Vijayawada CTC Region** in Andhra Pradesh, including:

- **Primary Hub**: Vijayawada Junction (BZA) - The main control center
- **Key Stations**: Visakhapatnam, Rajahmundry, Guntur, Tenali, Nellore, and 15 other stations
- **Network Coverage**: Comprehensive rail network spanning coastal Andhra Pradesh
- **Scale**: 20 stations, 25 blocks, 20 trains across multiple routes
- **Train Types**: Express, Passenger, and Freight services typical of this region

---

## 🌟 Features

### Backend (Python)

* **Real-time Train Simulation**: Generate 3+ hours of realistic railway traffic data
* **AI Conflict Detection**: Detect proximity, station timing, and block conflicts
* **OR-Tools Optimization**: Intelligent conflict resolution using Google's OR-Tools CP-SAT solver
* **WebSocket API**: Real-time bidirectional communication with frontend
* **Event Streaming**: Live streaming of train events with configurable replay speed
* **Emergency Override**: Manual emergency control capabilities

### Frontend (React + TypeScript)

* **Interactive Map**: Real-time train tracking with React-Leaflet
* **Timeline Visualization**: Train movements over time using vis-timeline
* **AI Recommendations**: Color-coded suggestions with accept/reject functionality
* **System Dashboard**: Live metrics, performance indicators, and system health
* **Modern UI**: Professional, colorful design with Tailwind CSS
* **Responsive Design**: Works on desktop, tablet, and mobile devices

### AI & Optimization

* **Conflict Types**: Proximity, station timing, and block occupation detection
* **Priority-Based Resolution**: Express > Passenger > Freight train prioritization
* **Multiple Strategies**: Speed reduction, delays, rerouting, and platform assignments
* **Real-time Processing**: Sub-second conflict detection and recommendation generation

---

## 🏗️ Architecture

```
sih_prototype/
├── backend/                    # Python backend services
│   ├── src/
│   │   ├── data_generator.py   # Train simulation engine
│   │   ├── conflict_detector.py # AI conflict detection
│   │   ├── optimizer_engine.py # OR-Tools optimization
│   │   └── ai_controller.py    # AI coordination system
│   ├── replay_server.py        # WebSocket server
│   ├── main.py                 # CLI entry point
│   └── data/
│       ├── inputs/             # CSV input data
│       └── outputs/            # Generated simulation data
└── frontend/                   # React frontend
    ├── src/
    │   ├── components/         # React components
    │   ├── store.ts            # Zustand state management
    │   └── utils/              # Utility functions
    └── package.json
```

---

## 🚀 Quick Start

### Prerequisites

* **Python 3.11** (recommended for heavy packages like numpy/pandas/ortools)
* **Node.js 16+**
* **npm or yarn**

---

### Backend Setup

1. **Navigate to backend directory**:

   ```bash
   cd sih_prototype/backend
   ```

2. **Upgrade pip, setuptools, wheel**:

   ```bash
   pip install --upgrade pip setuptools wheel
   ```

3. **Install heavy packages with wheels**:

   ```bash
   pip install numpy==1.25.2 --only-binary :all:
   pip install pandas==2.3.2 --only-binary :all:
   pip install ortools==9.8.3296 --only-binary :all:
   ```

4. **Install remaining dependencies**:

   ```bash
   pip install fastapi==0.104.1 uvicorn==0.24.0 websockets==12.0 asyncio==3.4.3 python-dateutil==2.8.2 aiofiles==23.2.1 pydantic==2.5.1 python-multipart==0.0.6
   ```

5. **Generate simulation data and start server**:

   ```bash
   python main.py run --duration 3 --port 8000
   ```

---

### Frontend Setup

1. **Navigate to frontend directory**:

   ```bash
   cd sih_prototype/frontend
   ```

2. **Install dependencies**:

   ```bash
   npm install
   ```

3. **Start development server**:

   ```bash
   npm run dev
   ```

4. **Open browser**: `http://localhost:5173`

---

## 🎮 Usage

### Backend CLI Commands

```bash
# Generate simulation data only
python main.py generate --duration 3

# Start WebSocket server only
python main.py serve --port 8000

# Generate data and start server (recommended)
python main.py run --duration 3 --port 8000
```

---

## 🧑‍💻 Development Notes

* **Python 3.11** ensures **prebuilt wheels** for numpy, pandas, and ortools → faster installation, no build errors.
* Recommended to **install heavy packages first**, then lightweight packages.
* Ensure **stable network** or manually download wheels for large packages if timeouts occur.

---

## 📈 Performance

* **Event Generation**: 1000+ events/min
* **Conflict Detection**: < 100ms per analysis cycle
* **WebSocket Throughput**: 100+ messages/sec
* **Memory Usage**: < 256MB for 3-hour simulation

---

## 🤖 AI Features

* **Conflict Detection**: Proximity, station timing, block occupation
* **Optimization Strategies**: Speed adjustments, arrival delays, platform assignments, route changes, emergency stops
* **Performance Metrics**: Conflict resolution rate, average resolution time, recommendation acceptance

---

## 🔧 Configuration

* **WebSocket Port**: Default 8000
* **Simulation Duration**: 1–24 hours
* **Event Replay Speed**: 0.1–5s
* **AI Analysis Interval**: 30s

---

## 👥 Team & Support

* **SIH 2024 Project Team**: Backend, AI/ML, Frontend UI/UX, Integration
* **Support**: GitHub Issues, Documentation, Email

---

<div align="center">

**🚂 Built for Smart India Hackathon 2024 🇮🇳**
*Revolutionizing Railway Traffic Management with AI & Modern Web Technologies*

</div>

---


