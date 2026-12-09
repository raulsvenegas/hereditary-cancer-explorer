FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV HCE_PUBLIC_DEPLOYMENT=1

WORKDIR /app

COPY requirements.txt requirements-production.txt ./

RUN python -m pip install --no-cache-dir -r requirements-production.txt

COPY *.py ./
COPY templates/ ./templates/
COPY static/ ./static/
COPY licenses/ ./licenses/
COPY THIRD_PARTY_NOTICES.md ./

RUN useradd --system --no-create-home appuser

USER appuser

EXPOSE 8080

CMD ["sh", "-c", "exec gunicorn wsgi:app --bind 0.0.0.0:${PORT:-8080} --workers 1 --threads 4 --timeout 120 --access-logfile - --error-logfile -"]
