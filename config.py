import os
from dotenv import load_dotenv

load_dotenv()

API_ID = int(os.getenv("API_ID"))
API_HASH = os.getenv("API_HASH")
BOT_TOKEN = os.getenv("BOT_TOKEN")

ALLOWED_USERS = os.getenv("ALLOWED_USERS", "").strip()
if ALLOWED_USERS:
    ALLOWED_USERS = {int(x.strip()) for x in ALLOWED_USERS.split(",")}
else:
    ALLOWED_USERS = set()


def is_allowed_user(user_id: int) -> bool:
    return not ALLOWED_USERS or user_id in ALLOWED_USERS


def int_setting(name: str, default: int, minimum: int = 1) -> int:
    value = int(os.getenv(name, str(default)))
    if value < minimum:
        raise ValueError(f"{name} must be at least {minimum}")
    return value


S3_ENDPOINT = os.getenv("S3_ENDPOINT")
ALLOW_INSECURE_S3_ENDPOINT = (
    os.getenv("ALLOW_INSECURE_S3_ENDPOINT", "false").lower() == "true"
)
S3_REGION = os.getenv("S3_REGION")
S3_ACCESS_KEY = os.getenv("S3_ACCESS_KEY")
S3_SECRET_KEY = os.getenv("S3_SECRET_KEY")
S3_BUCKET = os.getenv("S3_BUCKET")

DOWNLOAD_DIR = "downloads"

ENABLE_PRESIGNED_URL = os.getenv(
    "ENABLE_PRESIGNED_URL", "true"
).lower() == "true"

PRESIGNED_EXPIRE_SECONDS = int_setting("PRESIGNED_EXPIRE_SECONDS", 3600)
if PRESIGNED_EXPIRE_SECONDS > 604800:
    raise ValueError("PRESIGNED_EXPIRE_SECONDS must be at most 604800")

S3_MAX_CONCURRENCY = int_setting("S3_MAX_CONCURRENCY", 6)
S3_MULTIPART_THRESHOLD_MB = int_setting("S3_MULTIPART_THRESHOLD_MB", 100)
S3_MULTIPART_CHUNK_MB = int_setting("S3_MULTIPART_CHUNK_MB", 50)

MIB = 1024 * 1024
MAX_PARALLEL_UPLOADS = int_setting("MAX_PARALLEL_UPLOADS", 3)
MAX_QUEUED_UPLOADS = int_setting("MAX_QUEUED_UPLOADS", 3, minimum=0)
MAX_FILE_SIZE_MIB = int_setting("MAX_FILE_SIZE_MIB", 4096)
PUBLIC_UPLOADS_PER_USER_PER_DAY = int_setting("PUBLIC_UPLOADS_PER_USER_PER_DAY", 20)
PUBLIC_UPLOAD_MIB_PER_USER_PER_DAY = int_setting("PUBLIC_UPLOAD_MIB_PER_USER_PER_DAY", 8192)
PUBLIC_UPLOADS_PER_DAY = int_setting("PUBLIC_UPLOADS_PER_DAY", 1000)
PUBLIC_UPLOAD_MIB_PER_DAY = int_setting("PUBLIC_UPLOAD_MIB_PER_DAY", 32768)
UPLOAD_QUOTA_DB = os.getenv("UPLOAD_QUOTA_DB") or "upload-quota.sqlite3"

required = [
    "API_ID",
    "API_HASH",
    "BOT_TOKEN",
    "S3_ACCESS_KEY",
    "S3_SECRET_KEY",
    "S3_BUCKET",
]

for var in required:
    if not globals().get(var):
        raise RuntimeError(f"Missing env var: {var}")
