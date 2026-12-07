FROM python:3.11-slim

LABEL maintainer="Handright Web Studio"
ENV PYTHONUNBUFFERED=1
ENV DEBIAN_FRONTEND=noninteractive

WORKDIR /app

# 安装图像依赖与中文开源字体（防止 Linux VPS 缺字体出现豆腐块方格）
RUN apt-get update && apt-get install -y --no-install-recommends \
    fonts-wqy-microhei \
    fonts-wqy-zenhei \
    libfreetype6 \
    libjpeg62-turbo \
    zlib1g \
    && rm -rf /var/lib/apt/lists/*

# 复制并安装 Python 依赖
COPY requirements-web.txt .
RUN pip install --no-cache-dir -r requirements-web.txt

# 复制整个项目源码
COPY . .

# 暴露 FastAPI 服务端口
EXPOSE 8000

# 启动服务
CMD ["uvicorn", "src.backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
