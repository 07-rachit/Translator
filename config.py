import os

class Config:
    SECRET_KEY = os.environ.get("SESSION_SECRET", "default_secret_key")
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///translations.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
