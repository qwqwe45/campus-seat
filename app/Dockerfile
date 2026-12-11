FROM python:3.12-slim-bookworm
WORKDIR /service
COPY service.py index.html ./
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
USER 10001:10001
ENTRYPOINT ["python", "/service/service.py"]
