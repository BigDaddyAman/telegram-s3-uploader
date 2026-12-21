import asyncio
import logging
from threading import Lock

from pyrogram.errors import MessageNotModified, RPCError
from s3transfer.subscribers import BaseSubscriber

PROGRESS_INTERVAL_SECONDS = 5
logger = logging.getLogger(__name__)


def format_size(size: int) -> str:
    for factor, unit in ((1024**3, "GiB"), (1024**2, "MiB"), (1024, "KiB")):
        if size >= factor:
            return f"{size / factor:.2f} {unit}"
    return f"{size} B"


class UploadProgress(BaseSubscriber):
    def __init__(self, telegram, message, size: int):
        self._telegram = telegram
        self._message = message
        self._size = size
        self._downloaded = 0
        self._uploaded = 0
        self._uploading = False
        self._upload_lock = Lock()
        self._finished = asyncio.Event()

    async def record_download(self, current: int, total: int):
        self._downloaded = current

    def start_upload(self):
        self._uploading = True

    def on_progress(self, future, bytes_transferred: int, **kwargs):
        with self._upload_lock:
            self._uploaded += bytes_transferred

    def finish(self):
        self._finished.set()

    async def report(self):
        last_text = None
        while not self._finished.is_set():
            try:
                await asyncio.wait_for(self._finished.wait(), PROGRESS_INTERVAL_SECONDS)
                return
            except TimeoutError:
                pass
            if self._finished.is_set():
                return

            text = self._text()
            if text == last_text:
                continue
            try:
                if await self._telegram.try_send(self._message.edit, text):
                    last_text = text
            except MessageNotModified:
                last_text = text
            except (OSError, RPCError):
                logger.exception("Unable to update upload progress")
                return

    def _text(self) -> str:
        if self._uploading:
            with self._upload_lock:
                transferred = self._uploaded
            title = "☁️ Uploading to storage"
            hint = "\n\nSend /cancel to stop this upload."
        else:
            transferred = self._downloaded
            title = "📥 Downloading from Telegram"
            hint = ""

        transferred = max(0, min(transferred, self._size))
        percent = transferred * 100 // self._size
        return f"{title}\n{format_size(transferred)} / {format_size(self._size)} ({percent}%){hint}"
