import asyncio
import logging
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from pyrogram import enums, filters
from s3transfer.exceptions import CancelledError as TransferCancelledError
from s3transfer.futures import TransferFuture
from s3transfer.manager import TransferManager

from handlers.upload_progress import UploadProgress, format_size
from utils.filenames import sanitize_filename
from utils.helpers import ensure_dir
from utils.upload_quota import reserve_upload_quota
from s3.client import (
    S3_TRANSFER_CONFIG,
    get_s3_client,
    generate_presigned_url,
)
from config import (
    DOWNLOAD_DIR,
    S3_BUCKET,
    ALLOWED_USERS,
    ENABLE_PRESIGNED_URL,
    MAX_FILE_SIZE_MIB,
    MAX_PARALLEL_UPLOADS,
    MAX_QUEUED_UPLOADS,
    MIB,
    PRESIGNED_EXPIRE_SECONDS,
    is_allowed_user,
)

s3 = get_s3_client()
logger = logging.getLogger(__name__)


def finish_transfer(manager: TransferManager, transfer: TransferFuture) -> bool:
    try:
        transfer.result()
    except TransferCancelledError:
        return False
    finally:
        manager.shutdown()
    return True


def handle_private_upload(app, telegram):
    slots = asyncio.Semaphore(MAX_PARALLEL_UPLOADS)
    pending_users: set[int] = set()
    active_transfers: dict[int, TransferFuture] = {}
    reserved_download_bytes = 0

    async def upload_to_s3(user_id, file_path, key, progress):
        manager = TransferManager(s3, S3_TRANSFER_CONFIG)
        try:
            transfer = manager.upload(
                file_path,
                S3_BUCKET,
                key,
                extra_args={"ContentDisposition": "attachment"},
                subscribers=[progress],
            )
        except Exception:
            await asyncio.to_thread(manager.shutdown, cancel=True)
            raise

        active_transfers[user_id] = transfer
        progress.start_upload()
        completion = asyncio.create_task(asyncio.to_thread(finish_transfer, manager, transfer))
        try:
            return await asyncio.shield(completion)
        finally:
            active_transfers.pop(user_id)
            if not completion.done():
                transfer.cancel()
                await asyncio.gather(completion, return_exceptions=True)

    @app.on_message(filters.private & filters.command("cancel"))
    async def cancel_handler(client, message):
        if not message.from_user or not is_allowed_user(message.from_user.id):
            await telegram.send(message.reply, "⛔ You are not allowed to use this bot.")
            return

        transfer = active_transfers.get(message.from_user.id)
        if transfer is None or transfer.done():
            await telegram.send(message.reply, "You don't have an active S3 upload to cancel.")
            return

        transfer.cancel()
        await telegram.send(message.reply, "Cancellation requested. I'll update the upload message when it finishes.")

    @app.on_message(
        filters.private
        & (filters.document | filters.video | filters.audio | filters.photo)
    )
    async def upload_handler(client, message):
        nonlocal reserved_download_bytes
        if not message.from_user or not is_allowed_user(message.from_user.id):
            await telegram.send(message.reply, "⛔ You are not allowed to use this bot.")
            return

        user_id = message.from_user.id
        media = message.document or message.video or message.audio or message.photo
        size_bytes = getattr(media, "file_size", None)
        if not size_bytes or size_bytes < 0:
            await telegram.send(message.reply, "I couldn't determine the file size. Try sending it as a document.")
            return
        if size_bytes > MAX_FILE_SIZE_MIB * MIB:
            await telegram.send(message.reply, f"That file exceeds the {MAX_FILE_SIZE_MIB} MiB upload limit.")
            return
        if user_id in pending_users:
            await telegram.send(message.reply, "You already have a file waiting or uploading.")
            return
        if len(pending_users) >= MAX_PARALLEL_UPLOADS + MAX_QUEUED_UPLOADS:
            await telegram.send(message.reply, "The upload queue is full. Try again shortly.")
            return

        fallback = "photo.jpg" if message.photo else "file"
        filename = sanitize_filename(getattr(media, "file_name", None) or fallback)
        s3_key = f"users/{user_id}/{message.id}/{filename}"
        status = None
        uploaded = False
        pending_users.add(user_id)

        try:
            status = await telegram.send(
                message.reply,
                "⏳ Waiting for slot...\n\nSend /cancel during the S3 upload to stop it.",
            )
            async with slots:
                download_dir = Path(DOWNLOAD_DIR).resolve()
                ensure_dir(str(download_dir))
                if shutil.disk_usage(download_dir).free < reserved_download_bytes + size_bytes:
                    await telegram.send(
                        status.edit, "The bot does not have enough temporary disk space. Try again later."
                    )
                    return

                reserved_download_bytes += size_bytes
                remaining_reservation = size_bytes
                try:
                    if not ALLOWED_USERS:
                        rejection = await asyncio.to_thread(reserve_upload_quota, user_id, size_bytes)
                        if rejection:
                            await telegram.send(status.edit, rejection)
                            return

                    with TemporaryDirectory(dir=download_dir) as temp_dir:
                        progress = UploadProgress(telegram, status, size_bytes)
                        reporter = asyncio.create_task(progress.report())
                        try:
                            file_path = await message.download(
                                file_name=str(Path(temp_dir) / "file"),
                                progress=progress.record_download,
                            )
                            reserved_download_bytes -= remaining_reservation
                            remaining_reservation = 0
                            complete = file_path and Path(file_path).stat().st_size == size_bytes
                            if complete:
                                uploaded = await upload_to_s3(user_id, file_path, s3_key, progress)
                        finally:
                            progress.finish()
                            await reporter
                finally:
                    reserved_download_bytes -= remaining_reservation

            if not complete:
                await telegram.send(
                    status.edit, "I couldn't download the complete file from Telegram. Try sending it again."
                )
                return
            if not uploaded:
                await telegram.send(status.edit, "Upload canceled.")
                return

            async def send_result():
                result = (
                    f"✅ Uploaded!\n\n"
                    f"📄 File: {filename}\n"
                    f"📦 Size: {format_size(size_bytes)}\n\n"
                )

                if ENABLE_PRESIGNED_URL:
                    presigned_url = generate_presigned_url(
                        s3=s3,
                        bucket=S3_BUCKET,
                        key=s3_key,
                        expires=PRESIGNED_EXPIRE_SECONDS,
                    )
                    result += (
                        f"🔗 Download link (expires in {PRESIGNED_EXPIRE_SECONDS} seconds):\n"
                        f"{presigned_url}"
                    )
                else:
                    result += f"🗂 Stored at:\n{s3_key}"

                await status.edit(result, parse_mode=enums.ParseMode.DISABLED, disable_web_page_preview=True)

            await telegram.send(send_result)
        except Exception:
            logger.exception("Upload processing failed for Telegram message %s", message.id)
            if status is None:
                return
            if uploaded:
                await telegram.send(
                    status.edit,
                    f"The file was uploaded to {s3_key}, but I couldn't send the usual confirmation.",
                    parse_mode=enums.ParseMode.DISABLED,
                )
            else:
                await telegram.send(status.edit, "I couldn't complete the upload. Try again later.")
        finally:
            pending_users.remove(user_id)
