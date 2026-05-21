import os
from datetime import timedelta

class Config:
    # --------------------------------------------------
    # SECRET KEY - ganti dengan string acak yang kuat
    # --------------------------------------------------
    SECRET_KEY = os.environ.get('SECRET_KEY', 'luwes-trans-secret-key-2024-ganti-ini')

    # --------------------------------------------------
    # KONEKSI DATABASE MySQL via XAMPP
    # Format: mysql+pymysql://user:password@host/nama_db
    # --------------------------------------------------
    MYSQL_HOST     = os.environ.get('MYSQL_HOST', 'localhost')
    MYSQL_PORT     = int(os.environ.get('MYSQL_PORT', 3306))
    MYSQL_USER     = os.environ.get('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD', '')       # default XAMPP kosong
    MYSQL_DB       = os.environ.get('MYSQL_DB', 'luwes_trans')

    SQLALCHEMY_DATABASE_URI = (
        f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}"
        f"@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DB}?charset=utf8mb4"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_recycle': 280,
        'pool_pre_ping': True,
    }

    # --------------------------------------------------
    # SESSION & LOGIN
    # --------------------------------------------------
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    SESSION_COOKIE_HTTPONLY     = True
    SESSION_COOKIE_SAMESITE     = 'Lax'

    # --------------------------------------------------
    # UPLOAD FILE
    # --------------------------------------------------
    BASE_DIR          = os.path.abspath(os.path.dirname(__file__))
    UPLOAD_FOLDER     = os.path.join(BASE_DIR, 'uploads')
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024   # maks 5 MB per file
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'pdf', 'webp'}

    # --------------------------------------------------
    # PENGATURAN APLIKASI
    # --------------------------------------------------
    APP_NAME     = 'Luwes Trans & RentCar'
    APP_CITY     = 'Madiun, Jawa Timur'
    DP_PERSEN    = 30       # persentase DP default


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False
    SESSION_COOKIE_SECURE = True


# Config aktif yang dipakai
config_aktif = DevelopmentConfig