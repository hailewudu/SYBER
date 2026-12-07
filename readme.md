
# SYBER – Local AI Assistant

**Your AI assistant. Your models. Your way.**

SYBER is a customizable desktop AI chatbot built with Python, PySide6, and Ollama. It provides a modern graphical interface for interacting with locally hosted Large Language Models (LLMs).

Its behaviour, personality, role, and area of expertise can be customized by modifying its embedded system prompt, allowing SYBER to serve different purposes and workflows.

SYBER runs locally through Ollama, giving users control over their AI models and interactions without requiring cloud-based AI services.

---

## Features

- **Local AI Integration:** Connects to Ollama running on your machine.
- **Model Management:** Automatically discovers and lists locally installed Ollama models.
- **AI Chat:** Real-time streaming responses from selected models.
- **Customizable AI Behaviour:** Modify the embedded system prompt to define the assistant's identity, role, personality, instructions, and expertise.
- **Markdown Rendering:** Supports formatted text, headings, tables, and syntax-highlighted code.
- **Conversation History:** Stores conversations locally using SQLite.
- **Animated Avatar:** Supports custom GIF animations for different assistant states.
- **Audio Effects:** Optional sound effects for chat events.
- **Response Timing:** Displays AI response time.
- **Modern Interface:** Frameless desktop design with a movable and resizable window.
- **Portable Executable:** Supports packaging as a standalone Windows `.exe` using PyInstaller.

---

## Technology Stack


| Technology | Purpose |
|---|---|
| Python | Core application |
| PySide6 | Desktop GUI |
| Ollama | Local LLM runtime |
| SQLite | Conversation storage |
| Requests | Ollama API communication |
| Markdown | Response formatting |
| Pygments | Code syntax highlighting |
| Bleach | HTML sanitization |
| PyInstaller | Windows executable packaging |

---

## Project Structure

```text
SYBER/
│
├── main.py
├── requirements.txt
├── README.md
├── VERSION.txt
├── .gitignore
│
└── assets/
    ├── avatar/
    │   ├── idle.gif
    │   ├── thinking.gif
    │   ├── active.gif
    │   ├── waiting.gif
    │   └── error.gif
    │
    └── audio/
        ├── send.wav
        ├── receive.wav
        └── error.wav
```

---

## Requirements

Before running SYBER, ensure you have:

- Windows 10 or Windows 11
- Python 3.10 or newer
- [Ollama](https://ollama.com/) installed
- At least one Ollama model downloaded

---

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/SYBER.git
cd SYBER
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

### 3. Activate the environment

Windows CMD:

```cmd
.venv\Scripts\activate
```

PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 5. Start Ollama

Make sure Ollama is installed and running.

Download a model if you do not already have one. For example:

```bash
ollama pull llama3.2
```

You can check your installed models using:

```bash
ollama list
```

### 6. Run SYBER

```bash
python main.py
```

SYBER should automatically connect to the local Ollama API at:

```text
http://localhost:11434
```

---

## Building the Windows Executable

SYBER can be packaged into a single Windows executable using PyInstaller.

Install PyInstaller:

```bash
pip install pyinstaller
```

Build the application:

```bash
python -m PyInstaller --noconfirm --clean --onefile --windowed --name SYBER --add-data "assets;assets" --add-data "VERSION.txt;." --collect-all PySide6 --collect-all pygments --hidden-import markdown.extensions.fenced_code --hidden-import markdown.extensions.tables --hidden-import markdown.extensions.codehilite --hidden-import PySide6.QtMultimedia main.py
```

The executable will be generated inside:

```text
dist/SYBER.exe
```

Copy the version information beside the executable:

```cmd
copy VERSION.txt dist\SYBER_VERSION.txt
```

The portable distribution will contain:

```text
dist/
├── SYBER.exe
└── SYBER_VERSION.txt
```

**Note:** The executable bundles the SYBER application and its required resources. Ollama and the AI models must still be installed separately on the target computer.

---

## Data and Privacy

SYBER is designed to communicate with locally hosted Ollama models.

- AI requests are sent to the local Ollama API.
- Conversation history is stored locally using SQLite.
- No cloud AI provider is required by the application's default architecture.
- Users are responsible for securing their local system, models, and stored conversations.

---

## Intended Use

SYBER is designed as an AI productivity assistant for:

- Cybersecurity learning and research
- Network security and administration
- Authorized penetration testing
- Vulnerability assessment
- Linux and Windows troubleshooting
- Digital forensics
- Security operations and incident response
- Python and security automation
- Capture The Flag (CTF) environments

Use SYBER responsibly and only perform security testing on systems you own or are explicitly authorized to assess.

---

## Version

**Current Version:** 1.0.0  
**Release Type:** Initial Release  
**Platform:** Windows x64

See [VERSION.txt](VERSION.txt) for version information.

---

## Author

Developed as a local AI cybersecurity assistant project.

---

## License

This project is currently provided for educational and development purposes.

A formal open-source license can be added when the project licensing terms are decided.
