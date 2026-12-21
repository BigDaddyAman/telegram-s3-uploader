FROM python:3.14-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY bot.py config.py ./
COPY handlers/*.py ./handlers/
COPY s3/*.py ./s3/
COPY utils/*.py ./utils/

CMD ["python", "bot.py"]
