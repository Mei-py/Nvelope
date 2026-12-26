FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY manage.py .
COPY config/ config/
COPY access/ access/
COPY budgets/ budgets/
COPY accounts/ accounts/
COPY categories/ categories/
COPY transactions/ transactions/
COPY shared/ shared/
COPY templates/ templates/
COPY static/ static/
USER 10001
# Local Compose only. Serve static assets with DEBUG disabled.
CMD ["sh", "-c", "python manage.py migrate --noinput && exec python manage.py runserver 0.0.0.0:8000 --noreload --insecure"]
