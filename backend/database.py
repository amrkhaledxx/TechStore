from pathlib import Path
from dotenv import dotenv_values
from sqlalchemy import create_engine

env_file = Path(__file__).with_name(".env")

config = dotenv_values(env_file, interpolate=False)

engine = create_engine(
    config["DATABASE_URL"],
    pool_pre_ping=True
)
