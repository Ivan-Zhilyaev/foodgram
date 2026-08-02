FROM python:3.12-slim

WORKDIR /app

RUN pip install gunicorn==25.3.0

COPY requirements.txt .

RUN pip install -r requirements.txt --no-cache-dir

COPY . .

RUN mkdir -p /app/data
COPY data/ingredients.json /app/data/ingredients.json

CMD ["gunicorn", "--bind", "0.0.0.0:8000", "foodgram.wsgi"]