import os
from dotenv import load_dotenv

BASEDIR = os.path.abspath(os.path.dirname(__file__))
load_dotenv()

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY')
    TESTING = False

class DevelopmentConfig(Config):
    DEBUG = True
    DATABASE_URI = f"{os.path.join(BASEDIR, 'instance/dev.db')}"