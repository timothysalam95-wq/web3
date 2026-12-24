FROM python:3.12-alpine

WORKDIR /app
COPY scraper.py /app/scraper.py
COPY config.yaml /app/config.yaml
RUN adduser -D -u 10001 watcher
USER watcher

CMD ["python", "-u", "scraper.py"]
