import os
from dotenv import load_dotenv

BASEDIR = os.path.abspath(os.path.dirname(__file__))
load_dotenv()


class Config:
    TESTING = False
    DATABASE_URL = os.environ.get("DATABASE_URL")


class DevelopmentConfig(Config):
    DEBUG = True
