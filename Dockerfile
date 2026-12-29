FROM python:3.11.18-slim-bookworm@sha256:239247b4474bd06f64928957080b8b3f0e6b889288c1d1c9cbe77ad489628254
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

COPY service/requirements.txt service/
RUN python -m pip install --no-cache-dir --disable-pip-version-check -r service/requirements.txt

COPY models.py ./
COPY service/__init__.py service/download.py service/
RUN python -m service.download && chmod -R a+rX models

COPY dataio.py reader.py search.py ./
COPY service/*.py service/
COPY data/notes.json data/
COPY service/static/ service/static/

USER 10001:10001
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "service.app:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
