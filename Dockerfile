FROM python:latest
WORKDIR /app
COPY pyproject.toml .
RUN python -c "import tomllib; print('\n'.join(tomllib.load(open('pyproject.toml','rb'))['project']['dependencies']))" > requirements.txt \
    && pip install --no-cache-dir -r requirements.txt
COPY orion ./orion
COPY llm_stub ./llm_stub
COPY migrations ./migrations
ENV PYTHONPATH=/app
