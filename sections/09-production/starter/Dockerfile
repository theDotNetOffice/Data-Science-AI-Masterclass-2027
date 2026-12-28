# Lecture 9.3: the recipe for our box. Build it with:  docker compose up --build

# 1. Start with a small Linux computer that already has Python
FROM python:3.12-slim
WORKDIR /desk

# 2. The packages first. They change rarely, so Docker can keep this layer
# TODO 1: copy requirements.txt, and install the packages: pip install --no-cache-dir -r requirements.txt

# 3. Then our own files. The file .dockerignore says what stays outside
COPY . .

# 4. Not as the boss: this user can only write into the folder live
RUN useradd desk && mkdir -p live && chown desk live
# TODO 2: from here on, work as the user desk

# 5. Settings. Inside a box, 0.0.0.0 means: also listen to the world outside
ENV HOST=0.0.0.0 PORT=8000 MODEL_SIZE=small WORKERS=1 AI_PROVIDER=none PYTHONUNBUFFERED=1
EXPOSE 8000

# 6. Are you still alive? And the command that starts everything
HEALTHCHECK --interval=30s --timeout=10s --start-period=90s \
  CMD python -c "import os, urllib.request; urllib.request.urlopen('http://localhost:' + os.environ['PORT'] + '/health', timeout=8)"
CMD ["python", "app.py"]
