# Acoltye's web API in a container

FROM python:3.12-slim

WORKDIR /app

# Libaries first: Docker reuses this layer untill requirements.txt changes 
 COPY requirements.txt . 
 RUN pip install --no-cache-dir -r requirements.txt

COPY assistant/ assistant/

# Run as an ordinary user, not root
RUN useradd --create-home acolyte
USER acolyte

EXPOSE 8000
CMD ["uvicorn", "--factory", "assistant.api:create_app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]