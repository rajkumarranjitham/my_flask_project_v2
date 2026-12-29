import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().with_name(".env"))

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")