# 🧠 NeuroStream - Real-time Brain-Computer Interface

A real-time EEG-based Brain-Computer Interface (BCI) system with interactive 3D brain visualization and motor imagery classification using machine learning.

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![React](https://img.shields.io/badge/React-18.0+-61DAFB.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

## 🌟 Features

- **🧠 Real-time 3D Brain Visualization**: Interactive 3D brain model with hemisphere-specific activity mapping
- **🤖 Machine Learning Classification**: Motor imagery classification for different commands (left hand, right hand, feet, tongue)
- **📊 Live EEG Signal Processing**: Real-time signal processing with frequency band analysis (Delta, Theta, Alpha, Beta, Gamma)
- **⚡ WebSocket Streaming**: Low-latency real-time data transmission between backend and frontend
- **🎨 Modern UI**: Clean, responsive React interface with real-time charts and controls
- **📈 Performance Metrics**: Live accuracy monitoring and signal quality indicators

## 🛠️ Tech Stack

### Backend
- **Python 3.8+**
- **Flask** - Web server and API
- **Flask-SocketIO** - WebSocket communication
- **NumPy** - Signal processing
- **Scikit-learn** - Machine learning model
- **Motor Imagery Classification** - Custom feature extraction

### Frontend
- **React 18** - UI framework
- **Three.js** - 3D brain visualization
- **Recharts** - Real-time signal plotting
- **WebSocket** - Real-time communication
- **Modern CSS** - Responsive design

## 🚀 Quick Start

### Prerequisites
- Python 3.8 or higher
- Node.js 16+ and npm
- Git

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/yourusername/NeuroStream.git
cd NeuroStream
```

2. **Run the setup script**
```bash
chmod +x start.sh
./start.sh
```

The script will automatically:
- Set up Python virtual environment
- Install backend dependencies
- Install frontend dependencies
- Start both backend and frontend servers

3. **Access the application**
- Frontend: [http://localhost:5173](http://localhost:5173)
- Backend API: [http://localhost:5000](http://localhost:5000)

### Manual Setup

If you prefer manual setup:

**Backend:**
```bash
python3 -m venv venv
source venv/bin/activate
pip install flask flask-cors flask-socketio numpy scikit-learn python-socketio
python main.py
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

## 📂 Project Structure

```
NeuroStream/
├── main.py                 # Flask backend server
├── bci_model.py           # ML model for motor imagery classification
├── eeg_simulator.py       # EEG signal simulator
├── start.sh               # Automated setup and launch script
├── frontend/
│   ├── src/
│   │   ├── App.jsx        # Main React component
│   │   ├── BrainVisualization.jsx  # 3D brain rendering
│   │   └── ...
│   └── package.json
└── README.md
```

## 🎯 How It Works

1. **Signal Generation**: `eeg_simulator.py` generates realistic multi-channel EEG signals
2. **Feature Extraction**: Motor imagery features are extracted using frequency band analysis
3. **Classification**: Machine learning model classifies the mental command
4. **Visualization**: Results are visualized in real-time on a 3D brain model
5. **Feedback Loop**: WebSocket ensures low-latency updates to the UI

## 🧪 Motor Imagery Commands

The system can classify the following motor imagery tasks:
- 👈 **Left Hand** - Activates left motor cortex
- 👉 **Right Hand** - Activates right motor cortex
- 🦶 **Feet** - Activates central regions
- 👅 **Tongue** - Activates frontal-central regions

## 📊 Signal Processing

- **Sampling Rate**: 250 Hz
- **Frequency Bands**:
  - Delta (1-4 Hz)
  - Theta (4-8 Hz)
  - Alpha (8-13 Hz)
  - Beta (13-30 Hz)
  - Gamma (30-50 Hz)

## 🔮 Future Enhancements

- [ ] Support for real EEG hardware (OpenBCI, Emotiv, etc.)
- [ ] Enhanced ML models (Deep Learning, CNN)
- [ ] Multi-user sessions
- [ ] Historical data analysis
- [ ] Mobile application
- [ ] Cloud deployment

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 👨‍💻 Author

Jay Cui

## 🙏 Acknowledgments

- Inspired by modern BCI research and neuroscience
- Built with passion for AI and human-computer interaction

---

⭐ If you find this project interesting, please consider giving it a star!
