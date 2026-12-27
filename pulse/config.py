import os

from dotenv import load_dotenv

load_dotenv()


class Config:
    TESTING = False
    DEBUG = False
    DATABASE_URL = os.environ.get("DATABASE_URL")


class DevelopmentConfig(Config):
    DEBUG = True


class TestingConfig(Config):
    TESTING = True
    DATABASE_URL = os.environ.get("TEST_DATABASE_URL")


class ProductionConfig(Config):
    pass


config_by_name = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
