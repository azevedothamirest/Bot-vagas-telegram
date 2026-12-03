"""Os testes usam o config.yaml de exemplo da raiz (dev front-end fictício em Curitiba)."""
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
os.environ.setdefault("BOT_CONFIG", str(RAIZ / "config.yaml"))
os.environ.setdefault("TELEGRAM_TOKEN", "123:teste")
os.environ.setdefault("TELEGRAM_CHAT_ID", "1")
