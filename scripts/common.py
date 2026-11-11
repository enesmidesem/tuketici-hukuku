"""Tüm scriptlerin ortak yardımcıları: config okuma, yol çözme, log."""
import hashlib
import logging
import sys
from pathlib import Path

import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent

# .env dosyasındaki API anahtarlarını ortam değişkeni olarak yükler
load_dotenv(ROOT / ".env")


def load_config(path=None):
    p = Path(path) if path else ROOT / "config.yaml"
    with open(p, encoding="utf-8") as f:
        return yaml.safe_load(f)


def yol(cfg_yolu: str, dizin=False) -> Path:
    """config'teki göreli yolu proje köküne göre çözer; dizin=True ise oluşturur."""
    p = ROOT / cfg_yolu
    (p if dizin else p.parent).mkdir(parents=True, exist_ok=True)
    return p


def get_logger(ad: str) -> logging.Logger:
    (ROOT / "reports").mkdir(exist_ok=True)
    log = logging.getLogger(ad)
    if not log.handlers:
        fmt = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
        for h in (
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(ROOT / "reports" / f"{ad}.log", encoding="utf-8"),
        ):
            h.setFormatter(fmt)
            log.addHandler(h)
        log.setLevel(logging.INFO)
    return log


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()