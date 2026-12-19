FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir ".[nlp]" \
    && python -m spacy download en_core_web_sm
RUN useradd --create-home appuser
USER appuser
EXPOSE 8000
# Set MASKPIPE_SALT at run time, e.g.  docker run -e MASKPIPE_SALT=... -p 8000:8000 maskpipe
CMD ["uvicorn", "maskpipe.api:app", "--host", "0.0.0.0", "--port", "8000"]