from pathlib import Path
import os
if not (Path(__file__).parents[1] / ".env").exists():
    os.environ.setdefault("DATABASE_URL", "mysql+pymysql://medisense:medisense_local_only@127.0.0.1:3306/medisense?charset=utf8mb4")
