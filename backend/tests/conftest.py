import os

os.environ["APP_ENV"] = "test"
os.environ["DATABASE_URL"] = "sqlite:///./halophyte-test.db"
os.environ["DEMO_SEED"] = "false"
