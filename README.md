# VoiceAgentMonitor

A Python-based Voice Agent that monitors your screen for specific permission prompts and interacts with them via voice commands ("Yes", "No", "Approve", "Deny"). It features wake word detection ("Hey assistant"), motion detection for efficiency, and background monitoring.

## Features

- **Voice Interaction**: Speaks and listens using `pyttsx3` and `speech_recognition`.
- **Screen Monitoring**: Detects "Antigravity" window and scans for permission keywords using OCR (Tesseract).
- **Automated Actions**: Clicks "Approve" or "Deny" buttons based on voice confirmation.
- **Background Mode**: Runs as a daemon thread, optimized with motion detection to reduce CPU usage.
- **Global Controls**:
  - **Hotkey**: F12 to toggle monitoring.
  - **Wake Word**: "Hey assistant" to wake up the agent.
  - **Voice Commands**: "Start monitor", "Stop", "Exit".
- **Configurable**: Settings in `config.json` (keywords, offsets, thresholds).
- **Standalone Executable**: Build script included to create a `.exe`.

## Prerequisites

1.  **Python 3.x**
2.  **Tesseract-OCR**: Must be installed and added to your System PATH.
    - [Download Tesseract](https://github.com/UB-Mannheim/tesseract/wiki)

## Installation

1.  Clone the repository:
    ```bash
    git clone https://github.com/YOUR_USERNAME/VoiceAgentMonitor.git
    cd VoiceAgentMonitor
    ```

2.  Create and activate a virtual environment:
    ```bash
    python -m venv venv
    # Windows
    .\venv\Scripts\activate
    # Linux/Mac
    source venv/bin/activate
    ```

3.  Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```

## Usage

1.  Run the application:
    ```bash
    python main.py
    ```

2.  **Controls**:
    - **Start/Stop Monitoring**: Press **F12**.
    - **Voice Flow**:
        - Say "**Hey assistant**" -> Agent responds "Yes?".
        - Say "**Start monitor**" to enable background scanning.
        - Say "**Stop**" to pause.
        - Say "**Exit**" to close.

3.  **Permission Handling**:
    - When a permission prompt (keywords: "permission", "agent needs", "approve") is detected in the "Antigravity" window:
    - Agent asks: "Agent permission? Yes or no."
    - Say "**Yes**" or "**Approve**" -> Agent clicks the approve button.
    - Say "**No**" or "**Deny**" -> Agent clicks the deny button.

## Configuration

Edit `config.json` to change:
- `keywords`: List of words to trigger detection.
- `offsets`: Click coordinates relative to the detected keyword/window.
- `wake_word`: Phrase to wake the agent.
- `monitoring_interval`: Seconds between checks.
- `motion_threshold`: pixel change detection sensitivity.

## Build Executable

To create a standalone `.exe`:
```bash
pip install pyinstaller
python build_exe.py
```
The output will be in the `dist` folder.
