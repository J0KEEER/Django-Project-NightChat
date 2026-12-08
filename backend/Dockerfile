FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
# Daphne (ASGI) is required for WebSockets; runserver is for dev only
CMD ["daphne", "-b", "0.0.0.0", "-p", "8000", "nightchat.asgi:application"]
