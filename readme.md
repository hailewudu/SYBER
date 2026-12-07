
python -m PyInstaller --noconfirm --clean --onefile --windowed --name SYBER --add-data "assets;assets" --add-data "VERSION.txt;." --collect-all PySide6 --collect-all pygments --hidden-import markdown.extensions.fenced_code --hidden-import markdown.extensions.tables --hidden-import markdown.extensions.codehilite --hidden-import PySide6.QtMultimedia main.py
