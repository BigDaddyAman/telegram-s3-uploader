# Telegram → S3 Uploader

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Platform](https://img.shields.io/badge/platform-Telegram-blue)
![Python](https://img.shields.io/badge/python-3.13%2B-blue)
![Framework](https://img.shields.io/badge/framework-Pyrofork%20(async)-green)
![Deploy](https://img.shields.io/badge/deploy-Railway-purple)
![Docker](https://img.shields.io/badge/docker-supported-blue)

A Telegram bot that uploads files to **S3-compatible storage**
(AWS S3, Cloudflare R2, MinIO, etc.) and returns a **temporary presigned download link**.

This project is designed to be:
- Simple
- Safe by default
- Easy to deploy
- Easy to extend

---

## ✨ Features

- Upload files from Telegram to S3-compatible storage
- Supports documents, videos, audio, and photos
- Private bucket (no public access required)
- Temporary **presigned download links**
- Optional Telegram user allowlist
- Works on local machine, VPS, Docker, and Railway
- Clean, minimal codebase

---

## 📦 Supported Storage

This bot works with any S3-compatible provider, including:

- AWS S3
- Cloudflare R2
- MinIO (local NAS)
- Wasabi
- DigitalOcean Spaces
- Backblaze B2 (S3 API)

---

## 🔐 Security Model

- Configure the destination as a **private bucket** and keep public access blocked
- Access is granted via **temporary presigned URLs**
- Links expire automatically
- Keep storage secret keys and Telegram session files private
- Set `ALLOWED_USERS` to a list of Telegram user IDs for private use. An unset or empty value enables public uploads.
- Use HTTPS for S3. Enable `ALLOW_INSECURE_S3_ENDPOINT` only for a trusted local endpoint.
- Local files are stored temporarily and cleaned up automatically

This bot is intended for **private file upload and backup use cases**.

---

## 🚀 Deployment

### ▶ Deploy on Railway

You can deploy this bot directly to Railway:

[![Deploy on Railway](https://railway.com/button.svg)](https://railway.com/deploy/telegram-s3-uploader?referralCode=nIQTyp&utm_medium=integration&utm_source=template&utm_campaign=generic)

After deployment, set the required environment variables in the Railway dashboard.

> When deployed on Railway, this template attaches a Railway Bucket by default.
> You can remove it and configure any other S3-compatible storage via environment variables.

---

### ▶ Run locally

> Python 3.13 is supported. Python 3.11+ is recommended for widest compatibility.

#### 1. Clone the repository
```bash
git clone https://github.com/BigDaddyAman/telegram-s3-uploader
cd telegram-s3-uploader
```

#### 2. Create virtual environment
```bash
python3.13 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

#### 3. Install dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

#### 4. Configure environment

Copy .env.example to .env and fill in your values:

```bash
cp .env.example .env
```

#### 5. Run the bot
```bash
python bot.py
```

---

### ▶ Run with Docker (build locally)

```bash
docker build -t telegram-s3-uploader .
docker run --env-file .env telegram-s3-uploader
```

---

## ⚙️ Environment Variables

| Variable | Description |
|----------|-------------|
| API_ID | Telegram API ID |
| API_HASH | Telegram API hash |
| BOT_TOKEN | Telegram bot token |
| ALLOWED_USERS | Comma-separated Telegram user IDs. Unset or empty allows anyone to upload in a private chat. |
| S3_ENDPOINT | Custom S3 endpoint (leave empty for AWS) |
| ALLOW_INSECURE_S3_ENDPOINT | Allow HTTP for a trusted local S3 endpoint (default: false) |
| S3_REGION | S3 region (required for AWS) |
| S3_ACCESS_KEY | S3 access key |
| S3_SECRET_KEY | S3 secret key |
| S3_BUCKET | Bucket name |
| PRESIGNED_EXPIRE_SECONDS | Presigned link expiration time (seconds) |
| ENABLE_PRESIGNED_URL | Enable or disable presigned download links (`true` / `false`) |
| S3_MAX_CONCURRENCY | Parallel multipart uploads per file (default: 6) |
| S3_MULTIPART_THRESHOLD_MB | File size threshold to enable multipart uploads (default: 100) |
| S3_MULTIPART_CHUNK_MB | Multipart chunk size in MB (default: 50) |
| MAX_PARALLEL_UPLOADS | Maximum number of files uploading at the same time (default: 3) |
| MAX_QUEUED_UPLOADS | Additional files that can wait for a slot (default: 3) |
| MAX_FILE_SIZE_MIB | Maximum file size (default: 4096 MiB, which supports Telegram Premium's 4 GB uploads) |
| PUBLIC_UPLOADS_PER_USER_PER_DAY | Accepted public uploads per user each UTC day (default: 20) |
| PUBLIC_UPLOAD_MIB_PER_USER_PER_DAY | Total public upload size per user each UTC day (default: 8192 MiB) |
| PUBLIC_UPLOADS_PER_DAY | Accepted public uploads across all users each UTC day (default: 1000) |
| PUBLIC_UPLOAD_MIB_PER_DAY | Total public upload size across all users each UTC day (default: 32768 MiB) |
| UPLOAD_QUOTA_DB | Writable SQLite file for public quotas (default: `upload-quota.sqlite3`) |

---

## 🚦 Upload Limits & Queueing

Each user can have one file waiting or transferring. The bot rejects new work when the queue is full or the temporary disk has insufficient space. A 4 GiB file requires at least 4 GiB of free temporary disk space.

Send `/cancel` in the bot's private chat while your file is uploading to S3. If S3 finishes before the cancellation takes effect, the bot reports the completed upload.

Download and upload progress uses the same message and refreshes at most every five seconds. When Telegram requests a cooldown, the transfer continues and the bot skips progress edits until the cooldown ends.

Public mode counts each admitted transfer toward daily file and byte limits, including transfers that fail. Counters reset at midnight UTC. Keep `UPLOAD_QUOTA_DB` on a persistent volume to preserve counters across redeployments.

Daily limits cap incoming uploads. Set a bucket lifecycle rule for `users/` if you want stored uploads to expire, and enable automatic cleanup of incomplete multipart uploads if your provider supports it.

---


## ⚡ Performance Tuning

For large files (2–4 GB), upload performance can be tuned using environment variables.
The default values are safe and work well for most deployments, but advanced users can
adjust them to balance speed, CPU usage, and memory consumption.

### Multipart upload settings

These settings control how a **single file** is uploaded to S3-compatible storage.

```env
S3_MAX_CONCURRENCY=4
S3_MULTIPART_THRESHOLD_MB=100
S3_MULTIPART_CHUNK_MB=50
```

- **`S3_MAX_CONCURRENCY`**  
  Number of multipart chunks uploaded in parallel for a single file.  
  Higher values increase upload speed but also increase CPU usage.

- **`S3_MULTIPART_THRESHOLD_MB`**  
  File size (in MB) at which multipart uploads are enabled.  
  Files smaller than this value are uploaded using a single request.

- **`S3_MULTIPART_CHUNK_MB`**  
  Size of each multipart chunk (in MB).  
  Larger chunks reduce overhead but increase memory usage.

---

## 📁 File Storage Layout

Uploaded files are stored using a simple structure:

> Files are downloaded to a temporary local directory and removed automatically after upload.

```
users/
└── <telegram_user_id>/
    └── <telegram_message_id>/
        └── filename.ext
```

This makes the storage easy to browse and suitable for backups.

---

## 🧭 Project Scope

This project is intentionally kept small and focused.

It is meant for:

- Personal backups
- Private file storage
- Archiving Telegram content you own or manage

Features related to public distribution, streaming, or content sharing are out of scope.

---

## 🤝 Contributing

Contributions are welcome!

Please see [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines and project scope.

---

## 🔐 Security

If you discover a security issue, please follow the instructions in [SECURITY.md](SECURITY.md).

---

## 📄 License

This project is licensed under the MIT License.
See [LICENSE](LICENSE) for details.
