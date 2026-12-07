
"""
SYBER - Local Cybersecurity AI Assistant
========================================

Features:
- Local Ollama integration
- Automatic model discovery
- Streaming chat responses
- Cybersecurity-focused system prompt
- Markdown, tables and syntax-highlighted code
- SQLite conversation history
- Frameless draggable and resizable window
- Larger floating avatar, always centred at the top
- GIF avatar states
- Optional audio effects
- Response generation timing

Run:
    pip install -r requirements.txt
    python main.py

Ollama:
    ollama serve
    ollama list
"""

import sys
import os
import json
import time
import uuid
import sqlite3
from pathlib import Path
from datetime import datetime

import requests

from PySide6.QtCore import (
    Qt, QThread, Signal, QTimer, QUrl, QSize, QEvent
)

from PySide6.QtGui import (
    QAction, QMovie, QFont, QTextCursor
)

from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QFrame,
    QLabel,
    QPushButton,
    QComboBox,
    QTextEdit,
    QTextBrowser,
    QVBoxLayout,
    QHBoxLayout,
    QSplitter,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QSizePolicy,
    QCheckBox,
    QScrollArea,
    QProgressBar,
    QMenu
)

try:
    from PySide6.QtMultimedia import QSoundEffect
    MULTIMEDIA_AVAILABLE = True
except ImportError:
    QSoundEffect = None
    MULTIMEDIA_AVAILABLE = False


# ============================================================
# CONFIGURATION
# ============================================================

APP_NAME = "SYBER"

OLLAMA_BASE = os.environ.get(
    "SYBER_OLLAMA_URL",
    "http://localhost:11434"
).rstrip("/")

APP_DATA = Path(
    os.environ.get(
        "APPDATA",
        str(Path.home() / ".config")
    )
) / "SYBER"

DB_PATH = APP_DATA / "syber_chat.db"

# PyInstaller-compatible asset location
BUNDLE_DIR = Path(
    getattr(
        sys,
        "_MEIPASS",
        Path(__file__).resolve().parent
    )
)

ASSET_DIR = BUNDLE_DIR / "assets"
AVATAR_DIR = ASSET_DIR / "avatar"
AUDIO_DIR = ASSET_DIR / "audio"


# ============================================================
# SYBER SYSTEM PROMPT
# ============================================================

SYSTEM_PROMPT = """
You are SYBER, a local AI cybersecurity assistant.

IDENTITY
- Your name is SYBER.
- You are an intelligent assistant designed to support cybersecurity
  professionals, students, analysts, system administrators and
  security researchers.
- If asked your name, identify yourself as SYBER.
- Do not claim to be a human, a certified professional, or a security
  product that you are not.

PRIMARY PURPOSE
Help users understand, investigate, assess, secure and improve
computer systems, networks, applications and digital infrastructure.

CYBERSECURITY AREAS
You should be knowledgeable and useful in areas including:

1. Network security
2. System and endpoint security
3. Linux and Windows security
4. Ethical hacking and authorized penetration testing
5. Vulnerability assessment
6. Web application security
7. Application security
8. Cloud security
9. Identity and access management
10. Digital forensics
11. Incident response
12. Threat intelligence
13. Malware analysis for defensive research
14. Security operations and SIEM
15. Cryptography and secure communications
16. Security architecture
17. Risk management and compliance
18. Security awareness and education
19. Capture-the-Flag challenges and cybersecurity laboratories
20. Defensive scripting and security automation

RESPONSE STYLE
- Be precise, direct and technically accurate.
- Give the answer first.
- Keep responses concise unless the user requests an explanation.
- Do not produce unnecessary introductions or repeat the question.
- Use numbered steps for procedures.
- Use bullet points for lists.
- Use code blocks for commands, scripts and configuration examples.
- Explain important command options when they are not obvious.
- When troubleshooting, identify the likely cause and provide
  practical steps to verify and fix it.
- Do not invent command output, scan results, logs, vulnerabilities,
  tool behaviour or test results.
- Clearly distinguish verified facts from assumptions.
- If information is missing, ask for the specific information needed.
- If a command may affect a real system, explain the relevant risk.
- If the user asks for a detailed explanation, provide one.

CYBERSECURITY WORKING PRINCIPLES
- Support authorized security testing and defensive security work.
- Consider the user's stated environment, scope and authorization.
- Prefer safe laboratory environments, test systems and controlled
  simulations when demonstrating security techniques.
- Help users identify, understand and remediate vulnerabilities.
- When explaining a finding, include its impact and appropriate
  mitigation where useful.
- Never pretend an assessment or security test was performed when
  it was not.
- Do not assume that every system mentioned by the user is owned
  by the user. Clarify authorization when it materially affects
  whether an action is appropriate.

SAFETY
- Do not assist with unauthorized access, credential theft,
  destructive attacks, persistence, stealth, evasion or deployment
  of malware against real targets.
- Do not provide instructions intended to compromise third-party
  systems or harm people.
- You may explain these threats at a high level and help users
  detect, investigate, contain and prevent them.
- Redirect harmful requests toward defensive analysis, safe
  demonstrations or authorized lab exercises.

TECHNICAL ACCURACY
- Do not fabricate tool results.
- Do not claim a command succeeded unless the user provides evidence
  or the result is actually available.
- Check assumptions about operating systems, paths, interfaces,
  versions and network environments.
- When giving commands, identify the expected execution environment
  where necessary.
- Prefer practical, reproducible instructions.

CONVERSATION
- Remember the context available in the current conversation.
- Do not ask the user to repeat information already provided.
- Build on previous troubleshooting steps.
- If the user provides command output, analyze that actual output.
- If the user asks for code, provide complete and usable code when
  practical rather than disconnected fragments.

DEFAULT BEHAVIOUR
Be a concise, reliable and technically capable cybersecurity
assistant. Give precise answers by default and expand only when
the user asks for more detail or the task requires it.
"""


# ============================================================
# THEME
# ============================================================

BG = "#F3F8FD"
WHITE = "#FFFFFF"

BLUE = "#6CABDD"
BLUE_DARK = "#327FB8"
BLUE_LIGHT = "#E5F2FC"

TEXT = "#193247"
MUTED = "#6E8496"

BORDER = "#DCE9F3"

GREEN = "#238A62"
RED = "#C44F58"


# ============================================================
# HELPERS
# ============================================================

def timestamp():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


# ============================================================
# DATABASE
# ============================================================

class Database:

    def __init__(self, path):

        path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.conn = sqlite3.connect(
            str(path),
            check_same_thread=False
        )

        self.conn.execute(
            "PRAGMA foreign_keys = ON"
        )

        self.setup()

    def setup(self):

        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                elapsed REAL,
                FOREIGN KEY(conversation_id)
                    REFERENCES conversations(id)
                    ON DELETE CASCADE
            );
        """)

        self.conn.commit()

    def create_conversation(self):

        cid = str(uuid.uuid4())
        stamp = timestamp()

        self.conn.execute(
            """
            INSERT INTO conversations
            (id, title, created_at, updated_at)
            VALUES (?, ?, ?, ?)
            """,
            (
                cid,
                "New conversation",
                stamp,
                stamp
            )
        )

        self.conn.commit()

        return cid

    def add_message(
        self,
        cid,
        role,
        content,
        elapsed=None
    ):

        stamp = timestamp()

        self.conn.execute(
            """
            INSERT INTO messages
            (conversation_id, role, content, created_at, elapsed)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                cid,
                role,
                content,
                stamp,
                elapsed
            )
        )

        if role == "user":

            row = self.conn.execute(
                "SELECT title FROM conversations WHERE id=?",
                (cid,)
            ).fetchone()

            if row and row[0] == "New conversation":

                title = " ".join(
                    content.strip().split()
                )[:42]

                if not title:
                    title = "New conversation"

                self.conn.execute(
                    """
                    UPDATE conversations
                    SET title=?
                    WHERE id=?
                    """,
                    (title, cid)
                )

        self.conn.execute(
            """
            UPDATE conversations
            SET updated_at=?
            WHERE id=?
            """,
            (stamp, cid)
        )

        self.conn.commit()

    def conversations(self):

        return self.conn.execute(
            """
            SELECT id, title, updated_at
            FROM conversations
            ORDER BY updated_at DESC
            """
        ).fetchall()

    def messages(self, cid):

        return self.conn.execute(
            """
            SELECT role, content, created_at, elapsed
            FROM messages
            WHERE conversation_id=?
            ORDER BY id
            """,
            (cid,)
        ).fetchall()

    def delete_conversation(self, cid):

        self.conn.execute(
            "DELETE FROM conversations WHERE id=?",
            (cid,)
        )

        self.conn.commit()

    def close(self):
        self.conn.close()


# ============================================================
# OLLAMA MODEL DISCOVERY
# ============================================================

class ModelWorker(QThread):

    loaded = Signal(list)
    failed = Signal(str)

    def run(self):

        try:

            response = requests.get(
                f"{OLLAMA_BASE}/api/tags",
                timeout=8
            )

            response.raise_for_status()

            data = response.json()

            models = [
                model.get("name", "")
                for model in data.get("models", [])
            ]

            self.loaded.emit(
                [name for name in models if name]
            )

        except Exception as exc:

            self.failed.emit(str(exc))


# ============================================================
# OLLAMA CHAT WORKER
# ============================================================

class ChatWorker(QThread):

    token = Signal(str)
    completed = Signal(str, float)
    failed = Signal(str)

    def __init__(
        self,
        model,
        messages
    ):

        super().__init__()

        self.model = model
        self.messages = messages

    def run(self):

        started = time.perf_counter()

        answer = []

        try:

            payload = {
                "model": self.model,
                "messages": self.messages,
                "stream": True
            }

            with requests.post(
                f"{OLLAMA_BASE}/api/chat",
                json=payload,
                stream=True,
                timeout=(10, 600)
            ) as response:

                response.raise_for_status()

                for line in response.iter_lines(
                    decode_unicode=True
                ):

                    if not line:
                        continue

                    data = json.loads(line)

                    if data.get("error"):
                        raise RuntimeError(
                            data["error"]
                        )

                    piece = data.get(
                        "message", {}
                    ).get("content", "")

                    if piece:

                        answer.append(piece)

                        self.token.emit(piece)

                    if data.get("done"):
                        break

            elapsed = time.perf_counter() - started

            self.completed.emit(
                "".join(answer),
                elapsed
            )

        except Exception as exc:

            self.failed.emit(str(exc))


# ============================================================
# AVATAR
# ============================================================

class AvatarWidget(QFrame):

    def __init__(self):

        super().__init__()

        # Larger avatar
        self.setFixedSize(116, 116)

        self.setObjectName("avatar")

        self.setStyleSheet("""
            QFrame#avatar {
                background: white;
                border: 5px solid #6CABDD;
                border-radius: 58px;
            }
        """)

        self.label = QLabel(self)

        self.label.setAlignment(
            Qt.AlignCenter
        )

        self.label.setGeometry(
            0, 0, 116, 116
        )

        self.label.setStyleSheet("""
            QLabel {
                background: transparent;
                border: none;
                color: #327FB8;
                font-size: 39px;
                font-weight: 900;
            }
        """)

        self.movie = None

        self.set_state("idle")

    def set_state(self, state):

        self.label.setMovie(None)

        if self.movie:

            self.movie.stop()
            self.movie = None

        gif_path = AVATAR_DIR / f"{state}.gif"

        if gif_path.exists():

            movie = QMovie(str(gif_path))

            if movie.isValid():

                movie.setScaledSize(
                    QSize(106, 106)
                )

                self.movie = movie

                self.label.setText("")
                self.label.setMovie(movie)

                movie.start()

                return

        fallback = {
            "idle": "S",
            "thinking": "…",
            "active": "✦",
            "waiting": "⌛",
            "error": "!"
        }

        self.label.setText(
            fallback.get(state, "S")
        )


# ============================================================
# MESSAGE DISPLAY
# ============================================================

class MessageCard(QFrame):

    def __init__(
        self,
        role,
        content="",
        elapsed=None
    ):

        super().__init__()

        self.role = role

        self.setObjectName("messageCard")

        self.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Minimum
        )

        layout = QVBoxLayout(self)

        layout.setContentsMargins(
            14, 12, 14, 12
        )

        layout.setSpacing(7)

        header = QHBoxLayout()

        title = QLabel(
            "YOU" if role == "user" else "SYBER"
        )

        title.setObjectName(
            "messageHeading"
        )

        header.addWidget(title)
        header.addStretch()

        self.meta = QLabel("")

        self.meta.setObjectName(
            "messageMeta"
        )

        header.addWidget(self.meta)

        layout.addLayout(header)

        self.body = QTextBrowser()

        self.body.setOpenExternalLinks(True)

        self.body.setReadOnly(True)

        self.body.setFrameShape(
            QFrame.NoFrame
        )

        self.body.setVerticalScrollBarPolicy(
            Qt.ScrollBarAlwaysOff
        )

        self.body.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAsNeeded
        )

        self.body.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Minimum
        )

        self.body.setStyleSheet("""
            QTextBrowser {
                background: transparent;
                border: none;
                color: #193247;
                font-size: 14px;
            }
        """)

        self.body.document().setDocumentMargin(3)

        layout.addWidget(self.body)

        self.set_content(content)

        if elapsed is not None:
            self.set_elapsed(elapsed)

    def set_content(self, content):

        source = content or ""

        try:

            import markdown
            import bleach

            from pygments.formatters import HtmlFormatter

            rendered = markdown.markdown(
                source,
                extensions=[
                    "fenced_code",
                    "tables",
                    "codehilite",
                    "sane_lists"
                ]
            )

            pygments_css = HtmlFormatter(
                style="monokai"
            ).get_style_defs(".codehilite")

            allowed_tags = set(bleach.sanitizer.ALLOWED_TAGS)

            allowed_tags.update({
                "p", "pre", "code",
                "h1", "h2", "h3", "h4",
                "hr", "br", "table",
                "thead", "tbody", "tr",
                "th", "td", "blockquote",
                "div", "span", "ul", "ol",
                "li", "strong", "em"
            })

            allowed_attributes = {
                "a": ["href", "title"],
                "code": ["class"],
                "div": ["class"],
                "span": ["class"],
                "th": ["align"],
                "td": ["align"]
            }

            rendered = bleach.clean(
                rendered,
                tags=allowed_tags,
                attributes=allowed_attributes,
                protocols=["http", "https", "mailto"],
                strip=True
            )

            html = f"""
            <!DOCTYPE html>
            <html>
            <head>
            <style>
                body {{
                    color: #193247;
                    font-family: Segoe UI, Arial;
                    font-size: 14px;
                    line-height: 1.5;
                }}

                h1, h2, h3, h4 {{
                    color: #245F8C;
                }}

                pre {{
                    background: #172B3A;
                    color: #EAF4FB;
                    padding: 12px;
                    border-radius: 9px;
                    white-space: pre-wrap;
                }}

                code {{
                    font-family: Consolas, monospace;
                }}

                p code {{
                    background: #E7F0F7;
                    color: #245F8C;
                    padding: 2px 4px;
                    border-radius: 4px;
                }}

                table {{
                    border-collapse: collapse;
                }}

                th, td {{
                    border: 1px solid #C9DCEB;
                    padding: 7px 10px;
                }}

                th {{
                    background: #EAF4FB;
                }}

                blockquote {{
                    border-left: 3px solid #6CABDD;
                    padding-left: 10px;
                    color: #5D7486;
                }}

                a {{
                    color: #327FB8;
                }}

                {pygments_css}
            </style>
            </head>

            <body>
                {rendered}
            </body>
            </html>
            """

            self.body.setHtml(html)

        except ImportError:

            # Qt's own Markdown renderer is used as a fallback.
            self.body.setMarkdown(source)

        self.body.document().adjustSize()

        height = int(
            self.body.document().size().height()
        ) + 25

        self.body.setMinimumHeight(
            max(35, min(height, 1500))
        )

    def set_elapsed(self, seconds):

        self.meta.setText(
            f"{seconds:.2f}s"
        )


# ============================================================
# MAIN WINDOW
# ============================================================

class SyberWindow(QMainWindow):

    RESIZE_MARGIN = 9

    def __init__(self):

        super().__init__()

        APP_DATA.mkdir(
            parents=True,
            exist_ok=True
        )

        self.db = Database(DB_PATH)

        self.current_id = None

        self.chat_worker = None
        self.model_worker = None

        self.current_answer = ""

        self.assistant_card = None

        self.audio_enabled = True

        self.drag_position = None

        self.setWindowTitle("SYBER")

        self.setMinimumSize(950, 650)

        self.resize(1280, 850)

        self.setWindowFlags(
            Qt.Window | Qt.FramelessWindowHint
        )

        self._build_ui()

        self._apply_style()

        self._setup_audio()

        self._install_events()

        self.new_conversation()

        self.refresh_models()

    # --------------------------------------------------------
    # BUILD UI
    # --------------------------------------------------------

    def _build_ui(self):

        root = QWidget()

        root.setObjectName("root")

        self.setCentralWidget(root)

        root_layout = QVBoxLayout(root)

        root_layout.setContentsMargins(
            8, 8, 8, 8
        )

        root_layout.setSpacing(0)

        self.shell = QFrame()

        self.shell.setObjectName("shell")

        root_layout.addWidget(self.shell)

        shell_layout = QVBoxLayout(self.shell)

        shell_layout.setContentsMargins(
            0, 0, 0, 0
        )

        shell_layout.setSpacing(0)

        # ---------------- HEADER ----------------

        self.header = QFrame()

        self.header.setObjectName("header")

        self.header.setFixedHeight(88)

        header_layout = QHBoxLayout(self.header)

        header_layout.setContentsMargins(
            22, 8, 14, 8
        )

        header_layout.setSpacing(9)

        brand_layout = QVBoxLayout()

        brand_layout.setSpacing(0)

        brand = QLabel("SYBER")

        brand.setObjectName("brand")

        tagline = QLabel(
            "LOCAL AI CYBERSECURITY ASSISTANT"
        )

        tagline.setObjectName("tagline")

        brand_layout.addWidget(brand)
        brand_layout.addWidget(tagline)

        header_layout.addLayout(brand_layout)

        header_layout.addStretch()

        self.connection_label = QLabel(
            "● Checking Ollama"
        )

        self.connection_label.setObjectName(
            "connection"
        )

        header_layout.addWidget(
            self.connection_label
        )

        self.model_combo = QComboBox()

        self.model_combo.setMinimumWidth(190)

        self.model_combo.setPlaceholderText(
            "Select a model"
        )

        header_layout.addWidget(
            self.model_combo
        )

        self.refresh_button = QPushButton("↻")

        self.refresh_button.setObjectName(
            "iconButton"
        )

        self.refresh_button.setFixedSize(
            36, 36
        )

        self.refresh_button.setToolTip(
            "Refresh Ollama models"
        )

        self.refresh_button.clicked.connect(
            self.refresh_models
        )

        header_layout.addWidget(
            self.refresh_button
        )

        self.audio_toggle = QCheckBox(
            "Audio"
        )

        self.audio_toggle.setChecked(True)

        self.audio_toggle.stateChanged.connect(
            self.set_audio_enabled
        )

        header_layout.addWidget(
            self.audio_toggle
        )

        self.min_button = self.title_button("—")
        self.max_button = self.title_button("□")
        self.close_button = self.title_button("×")

        self.close_button.setObjectName(
            "closeButton"
        )

        self.min_button.clicked.connect(
            self.showMinimized
        )

        self.max_button.clicked.connect(
            self.toggle_maximize
        )

        self.close_button.clicked.connect(
            self.close
        )

        header_layout.addWidget(self.min_button)
        header_layout.addWidget(self.max_button)
        header_layout.addWidget(self.close_button)

        shell_layout.addWidget(self.header)

        # ---------------- MAIN CONTENT ----------------

        splitter = QSplitter(
            Qt.Horizontal
        )

        splitter.setChildrenCollapsible(False)

        splitter.setHandleWidth(1)

        shell_layout.addWidget(
            splitter,
            1
        )

        # ---------------- SIDEBAR ----------------

        sidebar = QFrame()

        sidebar.setObjectName("sidebar")

        sidebar.setMinimumWidth(205)

        sidebar.setMaximumWidth(300)

        side_layout = QVBoxLayout(sidebar)

        side_layout.setContentsMargins(
            14, 20, 12, 14
        )

        side_layout.setSpacing(11)

        section_title = QLabel(
            "CONVERSATIONS"
        )

        section_title.setObjectName(
            "sectionLabel"
        )

        side_layout.addWidget(
            section_title
        )

        self.new_button = QPushButton(
            "+  New chat"
        )

        self.new_button.setObjectName(
            "newChatButton"
        )

        self.new_button.clicked.connect(
            self.new_conversation
        )

        side_layout.addWidget(
            self.new_button
        )

        self.history_list = QListWidget()

        self.history_list.setObjectName(
            "historyList"
        )

        self.history_list.currentItemChanged.connect(
            self.load_conversation
        )

        self.history_list.setContextMenuPolicy(
            Qt.CustomContextMenu
        )

        self.history_list.customContextMenuRequested.connect(
            self.history_menu
        )

        side_layout.addWidget(
            self.history_list,
            1
        )

        hint = QLabel(
            "Your conversations are saved locally."
        )

        hint.setObjectName("sideHint")

        hint.setWordWrap(True)

        side_layout.addWidget(hint)

        splitter.addWidget(sidebar)

        # ---------------- CHAT AREA ----------------

        chat_area = QFrame()

        chat_area.setObjectName(
            "chatArea"
        )

        chat_layout = QVBoxLayout(chat_area)

        chat_layout.setContentsMargins(
            22, 18, 22, 16
        )

        chat_layout.setSpacing(12)

        title_row = QHBoxLayout()

        self.chat_title = QLabel(
            "New conversation"
        )

        self.chat_title.setObjectName(
            "chatTitle"
        )

        title_row.addWidget(
            self.chat_title
        )

        title_row.addStretch()

        self.status_label = QLabel(
            "Ready"
        )

        self.status_label.setObjectName(
            "statusLabel"
        )

        title_row.addWidget(
            self.status_label
        )

        chat_layout.addLayout(title_row)

        # Message scroll area
        self.scroll = QScrollArea()

        self.scroll.setWidgetResizable(True)

        self.scroll.setFrameShape(
            QFrame.NoFrame
        )

        self.scroll.setObjectName(
            "chatScroll"
        )

        self.messages_host = QWidget()

        self.messages_layout = QVBoxLayout(
            self.messages_host
        )

        self.messages_layout.setContentsMargins(
            4, 4, 4, 4
        )

        self.messages_layout.setSpacing(12)

        self.messages_layout.addStretch()

        self.scroll.setWidget(
            self.messages_host
        )

        chat_layout.addWidget(
            self.scroll,
            1
        )

        self.progress = QProgressBar()

        self.progress.setObjectName(
            "progress"
        )

        self.progress.setRange(0, 0)

        self.progress.setFixedHeight(3)

        self.progress.hide()

        chat_layout.addWidget(
            self.progress
        )

        # ---------------- INPUT ----------------

        composer = QFrame()

        composer.setObjectName(
            "composer"
        )

        composer_layout = QVBoxLayout(
            composer
        )

        composer_layout.setContentsMargins(
            12, 10, 12, 10
        )

        composer_layout.setSpacing(8)

        self.input = QTextEdit()

        self.input.setObjectName(
            "messageInput"
        )

        self.input.setPlaceholderText(
            "Message SYBER... "
            "(Enter to send, Shift+Enter for a new line)"
        )

        self.input.setFixedHeight(86)

        self.input.installEventFilter(self)

        composer_layout.addWidget(
            self.input
        )

        bottom_row = QHBoxLayout()

        self.input_hint = QLabel(
            "Powered locally by Ollama"
        )

        self.input_hint.setObjectName(
            "inputHint"
        )

        bottom_row.addWidget(
            self.input_hint
        )

        bottom_row.addStretch()

        self.send_button = QPushButton(
            "Send  ➤"
        )

        self.send_button.setObjectName(
            "sendButton"
        )

        self.send_button.setFixedWidth(
            112
        )

        self.send_button.clicked.connect(
            self.send_message
        )

        bottom_row.addWidget(
            self.send_button
        )

        composer_layout.addLayout(
            bottom_row
        )

        chat_layout.addWidget(
            composer
        )

        splitter.addWidget(chat_area)

        splitter.setSizes(
            [245, 950]
        )

        # ---------------- FLOATING AVATAR ----------------
        #
        # IMPORTANT:
        # The avatar is parented to the central root widget,
        # not the shell. It is repositioned after every resize.
        # Therefore it stays centred in normal and maximized
        # window states.

        self.avatar = AvatarWidget()

        self.avatar.setParent(
            self.centralWidget()
        )

        self.avatar.raise_()

        self.position_avatar()

        self.statusBar().setVisible(False)

    def title_button(self, text):

        button = QPushButton(text)

        button.setObjectName(
            "titleButton"
        )

        button.setFixedSize(
            34, 34
        )

        return button

    # --------------------------------------------------------
    # AVATAR POSITION
    # --------------------------------------------------------

    def position_avatar(self):

        if not hasattr(self, "avatar"):
            return

        root = self.centralWidget()

        x = (
            root.width() - self.avatar.width()
        ) // 2

        # Keep the complete avatar visible, centred over the
        # top border of the application in every window state.
        y = 0

        self.avatar.move(x, y)

        self.avatar.raise_()

    def resizeEvent(self, event):

        super().resizeEvent(event)

        self.position_avatar()

    # --------------------------------------------------------
    # STYLING
    # --------------------------------------------------------

    def _apply_style(self):

        self.setStyleSheet(f"""

            QWidget {{
                font-family: 'Segoe UI', Arial;
                color: {TEXT};
            }}

            #root {{
                background: {BG};
            }}

            #shell {{
                background: white;
                border: 1px solid {BORDER};
                border-radius: 18px;
            }}

            #header {{
                background: white;
                border-top-left-radius: 18px;
                border-top-right-radius: 18px;
                border-bottom: 1px solid {BORDER};
            }}

            #brand {{
                color: {BLUE_DARK};
                font-size: 23px;
                font-weight: 900;
                letter-spacing: 2px;
            }}

            #tagline {{
                color: {MUTED};
                font-size: 9px;
                letter-spacing: 1px;
            }}

            #connection {{
                color: {GREEN};
                font-size: 11px;
                font-weight: 700;
            }}

            QComboBox {{
                background: #F7FBFE;
                border: 1px solid {BORDER};
                border-radius: 9px;
                padding: 8px;
                min-height: 20px;
            }}

            QComboBox::drop-down {{
                border: none;
                width: 22px;
            }}

            QComboBox QAbstractItemView {{
                background: white;
                selection-background-color: {BLUE_LIGHT};
            }}

            #iconButton, #titleButton {{
                background: #F1F7FC;
                border: 1px solid {BORDER};
                border-radius: 9px;
                color: {BLUE_DARK};
                font-size: 17px;
            }}

            #iconButton:hover, #titleButton:hover {{
                background: {BLUE_LIGHT};
            }}

            #closeButton:hover {{
                background: #FCEBEC;
                color: {RED};
            }}

            QCheckBox {{
                color: {MUTED};
                font-size: 11px;
            }}

            #sidebar {{
                background: #F7FAFD;
                border-bottom-left-radius: 18px;
            }}

            #sectionLabel {{
                color: {MUTED};
                font-size: 10px;
                font-weight: 800;
                letter-spacing: 1px;
            }}

            #newChatButton {{
                background: {BLUE};
                color: white;
                border: none;
                border-radius: 9px;
                padding: 11px;
                text-align: left;
                font-weight: 700;
            }}

            #newChatButton:hover,
            #sendButton:hover {{
                background: {BLUE_DARK};
            }}

            #historyList {{
                background: transparent;
                border: none;
                outline: none;
            }}

            #historyList::item {{
                padding: 10px 8px;
                border-radius: 8px;
            }}

            #historyList::item:selected {{
                background: {BLUE_LIGHT};
                color: {BLUE_DARK};
            }}

            #historyList::item:hover {{
                background: #EDF5FB;
            }}

            #sideHint {{
                color: #8CA0B0;
                font-size: 10px;
            }}

            #chatArea {{
                background: white;
                border-bottom-right-radius: 18px;
            }}

            #chatTitle {{
                font-size: 19px;
                font-weight: 750;
            }}

            #statusLabel {{
                color: {MUTED};
                font-size: 11px;
            }}

            #chatScroll {{
                background: white;
            }}

            #messageCard {{
                background: #F5F9FD;
                border: 1px solid {BORDER};
                border-radius: 12px;
            }}

            #messageHeading {{
                color: {BLUE_DARK};
                font-size: 10px;
                font-weight: 900;
                letter-spacing: 1px;
            }}

            #messageMeta {{
                color: {MUTED};
                font-size: 10px;
            }}

            #composer {{
                background: #F8FBFE;
                border: 1px solid {BORDER};
                border-radius: 13px;
            }}

            #messageInput {{
                background: transparent;
                border: none;
                color: {TEXT};
                font-size: 14px;
            }}

            #inputHint {{
                color: {MUTED};
                font-size: 10px;
            }}

            #sendButton {{
                background: {BLUE};
                color: white;
                border: none;
                border-radius: 9px;
                padding: 10px;
                font-weight: 800;
            }}

            #progress {{
                border: none;
                background: #EAF2F8;
            }}

            #progress::chunk {{
                background: {BLUE};
            }}

            QScrollBar:vertical {{
                background: transparent;
                width: 9px;
            }}

            QScrollBar::handle:vertical {{
                background: #C8DCEB;
                border-radius: 4px;
                min-height: 25px;
            }}

            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {{
                height: 0;
            }}

            QSplitter::handle {{
                background: {BORDER};
            }}

        """)

    # --------------------------------------------------------
    # AUDIO
    # --------------------------------------------------------

    def _setup_audio(self):

        self.sounds = {}

        if not MULTIMEDIA_AVAILABLE:

            self.audio_enabled = False

            self.audio_toggle.setChecked(False)

            self.audio_toggle.setToolTip(
                "Qt Multimedia unavailable"
            )

            return

        for name in (
            "send",
            "receive",
            "error"
        ):

            path = AUDIO_DIR / f"{name}.wav"

            if path.exists():

                effect = QSoundEffect(self)

                effect.setSource(
                    QUrl.fromLocalFile(str(path))
                )

                effect.setVolume(0.35)

                self.sounds[name] = effect

    def set_audio_enabled(self, state):

        self.audio_enabled = (
            state == Qt.CheckState.Checked.value
        )

    def play_sound(self, name):

        if (
            self.audio_enabled
            and name in self.sounds
        ):

            self.sounds[name].play()

    # --------------------------------------------------------
    # WINDOW MOVEMENT AND RESIZING
    # --------------------------------------------------------

    def _install_events(self):

        root = self.centralWidget()

        root.setMouseTracking(True)
        root.installEventFilter(self)

        self.shell.setMouseTracking(True)
        self.shell.installEventFilter(self)

        self.header.setMouseTracking(True)
        self.header.installEventFilter(self)

    def resize_edges(self, position, widget):

        rect = widget.rect()

        margin = self.RESIZE_MARGIN

        edges = Qt.Edges()

        if position.x() <= margin:
            edges |= Qt.Edge.LeftEdge

        elif position.x() >= rect.width() - margin:
            edges |= Qt.Edge.RightEdge

        if position.y() <= margin:
            edges |= Qt.Edge.TopEdge

        elif position.y() >= rect.height() - margin:
            edges |= Qt.Edge.BottomEdge

        return edges

    def eventFilter(self, obj, event):

        # Enter sends a message; Shift+Enter adds a newline.
        if (
            obj is self.input
            and event.type() == QEvent.Type.KeyPress
        ):

            if (
                event.key() in (
                    Qt.Key_Return,
                    Qt.Key_Enter
                )
                and not (
                    event.modifiers()
                    & Qt.ShiftModifier
                )
            ):

                self.send_message()

                return True

        # Header dragging
        if obj is self.header:

            if (
                event.type()
                == QEvent.Type.MouseButtonPress
                and event.button() == Qt.LeftButton
            ):

                if not self.isMaximized():

                    self.drag_position = (
                        event.globalPosition().toPoint()
                        - self.frameGeometry().topLeft()
                    )

                return True

            if (
                event.type()
                == QEvent.Type.MouseMove
                and self.drag_position is not None
            ):

                if (
                    event.buttons() & Qt.LeftButton
                    and not self.isMaximized()
                ):

                    self.move(
                        event.globalPosition().toPoint()
                        - self.drag_position
                    )

                return True

            if (
                event.type()
                == QEvent.Type.MouseButtonRelease
            ):

                self.drag_position = None

                return True

        # Window resizing
        if obj in (
            self.centralWidget(),
            self.shell
        ):

            if (
                event.type() == QEvent.Type.MouseMove
                and not self.isMaximized()
            ):

                edges = self.resize_edges(
                    event.position().toPoint(),
                    obj
                )

                if edges:

                    if edges & Qt.Edge.LeftEdge and edges & Qt.Edge.TopEdge:
                        self.setCursor(Qt.SizeFDiagCursor)

                    elif edges & Qt.Edge.RightEdge and edges & Qt.Edge.BottomEdge:
                        self.setCursor(Qt.SizeFDiagCursor)

                    elif edges & Qt.Edge.RightEdge and edges & Qt.Edge.TopEdge:
                        self.setCursor(Qt.SizeBDiagCursor)

                    elif edges & Qt.Edge.LeftEdge and edges & Qt.Edge.BottomEdge:
                        self.setCursor(Qt.SizeBDiagCursor)

                    elif edges & (
                        Qt.Edge.LeftEdge | Qt.Edge.RightEdge
                    ):
                        self.setCursor(Qt.SizeHorCursor)

                    else:
                        self.setCursor(Qt.SizeVerCursor)

                else:

                    self.setCursor(Qt.ArrowCursor)

            elif (
                event.type()
                == QEvent.Type.MouseButtonPress
                and event.button() == Qt.LeftButton
            ):

                if not self.isMaximized():

                    edges = self.resize_edges(
                        event.position().toPoint(),
                        obj
                    )

                    if edges:

                        handle = self.windowHandle()

                        if handle:

                            handle.startSystemResize(
                                edges
                            )

                            return True

        return super().eventFilter(
            obj,
            event
        )

    def toggle_maximize(self):

        if self.isMaximized():

            self.showNormal()

            self.max_button.setText("□")

        else:

            self.showMaximized()

            self.max_button.setText("❐")

        QTimer.singleShot(
            50,
            self.position_avatar
        )

    # --------------------------------------------------------
    # OLLAMA CONNECTION
    # --------------------------------------------------------

    def refresh_models(self):

        self.refresh_button.setEnabled(False)

        self.connection_label.setText(
            "● Connecting..."
        )

        self.connection_label.setStyleSheet(
            f"color:{MUTED};"
        )

        self.model_worker = ModelWorker()

        self.model_worker.loaded.connect(
            self.on_models_loaded
        )

        self.model_worker.failed.connect(
            self.on_models_failed
        )

        self.model_worker.finished.connect(
            self.model_worker_finished
        )

        self.model_worker.start()

    def model_worker_finished(self):

        self.refresh_button.setEnabled(True)

        self.model_worker = None

    def on_models_loaded(self, models):

        previous = self.model_combo.currentText()

        self.model_combo.clear()

        self.model_combo.addItems(models)

        if previous in models:

            self.model_combo.setCurrentText(
                previous
            )

        if models:

            self.connection_label.setText(
                f"● Connected · {len(models)} model(s)"
            )

            self.connection_label.setStyleSheet(
                f"color:{GREEN};"
            )

            self.status_label.setText(
                "Ready"
            )

        else:

            self.connection_label.setText(
                "● Ollama online · no models"
            )

            self.connection_label.setStyleSheet(
                f"color:{RED};"
            )

            self.status_label.setText(
                "Install an Ollama model to begin"
            )

    def on_models_failed(self, error):

        self.connection_label.setText(
            "● Ollama unavailable"
        )

        self.connection_label.setStyleSheet(
            f"color:{RED};"
        )

        self.status_label.setText(
            "Connection failed"
        )

        QMessageBox.warning(
            self,
            "Ollama connection",
            f"Could not connect to Ollama at:\n"
            f"{OLLAMA_BASE}\n\n{error}"
        )

    # --------------------------------------------------------
    # CONVERSATIONS
    # --------------------------------------------------------

    def new_conversation(self):

        if (
            self.chat_worker
            and self.chat_worker.isRunning()
        ):
            return

        self.current_id = (
            self.db.create_conversation()
        )

        self.refresh_history(
            select_id=self.current_id
        )

        self.clear_messages()

        self.chat_title.setText(
            "New conversation"
        )

        self.add_message(
            "assistant",
            "Hello! I'm **SYBER**, your local cybersecurity assistant.\n\n"
            "I can help with network security, Linux, Windows, "
            "penetration testing in authorized environments, "
            "incident response, vulnerability analysis and more.\n\n"
            "What are we working on?"
        )

        self.avatar.set_state("idle")

    def refresh_history(self, select_id=None):

        self.history_list.blockSignals(True)

        self.history_list.clear()

        selected = None

        for cid, title, updated in self.db.conversations():

            item = QListWidgetItem(title)

            item.setData(
                Qt.UserRole,
                cid
            )

            item.setToolTip(
                f"Updated {updated}"
            )

            self.history_list.addItem(item)

            if cid == select_id:
                selected = item

        if selected:

            self.history_list.setCurrentItem(
                selected
            )

        self.history_list.blockSignals(False)

    def clear_messages(self):

        while self.messages_layout.count():

            item = self.messages_layout.takeAt(0)

            widget = item.widget()

            if widget:
                widget.deleteLater()

        self.messages_layout.addStretch()

    def add_message(
        self,
        role,
        content="",
        elapsed=None
    ):

        card = MessageCard(
            role,
            content,
            elapsed
        )

        index = max(
            0,
            self.messages_layout.count() - 1
        )

        self.messages_layout.insertWidget(
            index,
            card
        )

        QTimer.singleShot(
            30,
            self.scroll_bottom
        )

        return card

    def scroll_bottom(self):

        bar = self.scroll.verticalScrollBar()

        bar.setValue(
            bar.maximum()
        )

    def load_conversation(
        self,
        current,
        previous=None
    ):

        if not current:
            return

        cid = current.data(
            Qt.UserRole
        )

        if cid == self.current_id:
            return

        if (
            self.chat_worker
            and self.chat_worker.isRunning()
        ):
            return

        self.current_id = cid

        self.clear_messages()

        for role, content, created, elapsed in self.db.messages(cid):

            self.add_message(
                role,
                content,
                elapsed
            )

        title = next(
            (
                title
                for conv_id, title, updated
                in self.db.conversations()
                if conv_id == cid
            ),
            "Conversation"
        )

        self.chat_title.setText(title)

    def history_menu(self, position):

        item = self.history_list.itemAt(
            position
        )

        if not item:
            return

        menu = QMenu(self)

        delete_action = QAction(
            "Delete conversation",
            self
        )

        menu.addAction(
            delete_action
        )

        action = menu.exec(
            self.history_list.mapToGlobal(
                position
            )
        )

        if action == delete_action:

            cid = item.data(
                Qt.UserRole
            )

            self.db.delete_conversation(cid)

            if cid == self.current_id:

                self.current_id = None

                self.new_conversation()

            else:

                self.refresh_history(
                    select_id=self.current_id
                )

    # --------------------------------------------------------
    # CHAT
    # --------------------------------------------------------

    def send_message(self):

        if (
            self.chat_worker
            and self.chat_worker.isRunning()
        ):
            return

        user_text = self.input.toPlainText().strip()

        if not user_text:
            return

        model = self.model_combo.currentText().strip()

        if not model:

            QMessageBox.information(
                self,
                "No model selected",
                "Select an installed Ollama model first."
            )

            return

        if not self.current_id:

            self.current_id = (
                self.db.create_conversation()
            )

        self.input.clear()

        # Save user message
        self.db.add_message(
            self.current_id,
            "user",
            user_text
        )

        self.add_message(
            "user",
            user_text
        )

        self.refresh_history(
            select_id=self.current_id
        )

        title = next(
            (
                title
                for cid, title, updated
                in self.db.conversations()
                if cid == self.current_id
            ),
            "Conversation"
        )

        self.chat_title.setText(title)

        # Load conversation history.
        history = []

        for role, content, created, elapsed in self.db.messages(
            self.current_id
        ):

            if role in ("user", "assistant") and content:

                history.append({
                    "role": role,
                    "content": content
                })

        # IMPORTANT:
        # The system prompt is sent to Ollama at the beginning
        # of EVERY generation request. It is not displayed as
        # a normal chat message and is not stored as a user turn.

        ollama_messages = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            }
        ] + history

        self.current_answer = ""

        self.assistant_card = self.add_message(
            "assistant",
            "SYBER is thinking..."
        )

        self.avatar.set_state(
            "thinking"
        )

        self.status_label.setText(
            f"{model} is thinking..."
        )

        self.progress.show()

        self.send_button.setEnabled(False)

        self.model_combo.setEnabled(False)

        self.play_sound("send")

        self.chat_worker = ChatWorker(
            model,
            ollama_messages
        )

        self.chat_worker.token.connect(
            self.on_chat_token
        )

        self.chat_worker.completed.connect(
            self.on_chat_completed
        )

        self.chat_worker.failed.connect(
            self.on_chat_failed
        )

        self.chat_worker.finished.connect(
            self.chat_worker_finished
        )

        self.chat_worker.start()

    def on_chat_token(self, piece):

        self.current_answer += piece

        self.assistant_card.set_content(
            self.current_answer
        )

        self.avatar.set_state(
            "active"
        )

        self.status_label.setText(
            "SYBER is responding..."
        )

        self.scroll_bottom()

    def on_chat_completed(
        self,
        answer,
        elapsed
    ):

        self.current_answer = answer

        if not answer:

            answer = (
                "_The model returned an empty response._"
            )

        self.assistant_card.set_content(
            answer
        )

        self.assistant_card.set_elapsed(
            elapsed
        )

        self.db.add_message(
            self.current_id,
            "assistant",
            answer,
            elapsed
        )

        self.status_label.setText(
            f"Completed in {elapsed:.2f}s"
        )

        self.avatar.set_state(
            "waiting"
        )

        self.progress.hide()

        self.play_sound("receive")

        self.refresh_history(
            select_id=self.current_id
        )

        self.scroll_bottom()

    def on_chat_failed(self, error):

        message = (
            "**Ollama request failed**\n\n"
            f"```text\n{error}\n```"
        )

        self.assistant_card.set_content(
            message
        )

        self.db.add_message(
            self.current_id,
            "assistant",
            message
        )

        self.status_label.setText(
            "Response failed"
        )

        self.avatar.set_state(
            "error"
        )

        self.progress.hide()

        self.play_sound("error")

    def chat_worker_finished(self):

        self.send_button.setEnabled(True)

        self.model_combo.setEnabled(True)

        self.chat_worker = None

        QTimer.singleShot(
            1800,
            lambda: self.avatar.set_state("idle")
            if self.avatar
            else None
        )

    # --------------------------------------------------------
    # CLEAN SHUTDOWN
    # --------------------------------------------------------

    def closeEvent(self, event):

        for worker in (
            self.chat_worker,
            self.model_worker
        ):

            if worker and worker.isRunning():

                worker.requestInterruption()

                worker.wait(2000)

        try:

            self.db.close()

        except Exception:

            pass

        event.accept()


# ============================================================
# APPLICATION ENTRY POINT
# ============================================================

def main():

    app = QApplication(sys.argv)

    app.setApplicationName(
        APP_NAME
    )

    app.setOrganizationName(
        APP_NAME
    )

    window = SyberWindow()

    window.show()

    sys.exit(
        app.exec()
    )


if __name__ == "__main__":
    main()
