# The backend (main.py): FastAPI plus the form filler, which needs a real browser (Chromium), so Vercel's functions cannot run it.
# Build and run:  docker build -t form-agent . && docker run -p 8000:8000 --env-file .env form-agent
# Not included on purpose: atria_voice (the voice assistant opens windows and uses a microphone, so it runs on the person's own computer).
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
# playwright install downloads the Chromium that matches the installed playwright version
RUN pip install --no-cache-dir -r requirements.txt && playwright install --with-deps chromium
COPY . .
ENV PORT=8000
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT}"]
