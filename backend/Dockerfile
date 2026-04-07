FROM python:3.11-slim

WORKDIR /app

COPY . .

RUN pip install fastapi uvicorn sqlalchemy psycopg2-binary \
    passlib[bcrypt]==1.7.4 bcrypt==4.1.2 python-jose

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--log-level", "warning"]