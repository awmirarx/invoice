FROM python:3.12-slim

WORKDIR /app

COPY . .

RUN mkdir -p /app/data

EXPOSE 8765

CMD ["python", "app.py", "--port", "8765"]