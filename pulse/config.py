import os

from dotenv import load_dotenv

load_dotenv()


class Config:
    TESTING = False
    DEBUG = False
    DATABASE_URL = os.environ.get("DATABASE_URL")
    API_TOKEN = os.environ.get("API_TOKEN")
    WORKER_CONCURRENCY = int(os.environ.get("WORKER_CONCURRENCY", "50"))


class DevelopmentConfig(Config):
    DEBUG = True


class TestingConfig(Config):
    TESTING = True
    DATABASE_URL = os.environ.get("TEST_DATABASE_URL")
    API_TOKEN = "test-token"


class ProductionConfig(Config):
    pass


config_by_name = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
