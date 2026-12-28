FROM python:3.12-slim
WORKDIR /desk
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
ENV HOST=127.0.0.1 PORT=8000
EXPOSE 8000
CMD ["python", "app.py"]
