# Imagem da app. Construída a partir da raiz do repositório (ver docker-compose.yml),
# porque a app usa o módulo comum/.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY comum/ comum/
COPY web/ web/
# db/ entra na imagem para o botão "Recarregar o seed" (web/admin.py).
COPY db/ db/

# Serviços como o Render definem a porta na variável PORT; localmente, 8000.
EXPOSE 8000
CMD ["sh", "-c", "uvicorn web.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips=*"]
