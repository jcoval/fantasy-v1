import os

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://fantasy:fantasy@localhost:5432/fantasy_test"
)
# Tests must never touch the dev/prod database.
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
