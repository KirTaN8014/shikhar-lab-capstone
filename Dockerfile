
FROM python:3.12-slim

WORKDIR /app

COPY wheels/ /wheels/

RUN pip install --no-index --find-links=/wheels PyYAML \
    && rm -rf /wheels

RUN useradd --uid 10001 --no-create-home appuser

COPY app/ .

USER 10001

EXPOSE 8000

CMD ["python", "main.py"]
