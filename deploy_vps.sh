#!/usr/bin/env bash
set -e

echo "=================================================="
echo "  Handright Studio - 东京 VPS 一键部署脚本"
echo "=================================================="

# 检查 Docker 是否安装
if ! command -v docker &> /dev/null; then
    echo "[!] 未检测到 Docker，正在自动安装 Docker..."
    curl -fsSL https://get.docker.com | bash
    systemctl start docker
    systemctl enable docker
fi

# 检查 Docker Compose 是否安装
if ! docker compose version &> /dev/null; then
    echo "[!] 正在安装 Docker Compose 插件..."
    apt-get update && apt-get install -y docker-compose-plugin || yum install -y docker-compose-plugin
fi

# 创建持久化数据目录
mkdir -p data/fonts data/papers data/exports

echo "[+] 正在构建并启动 Handright 服务容器..."
docker compose down || true
docker compose up -d --build

echo ""
echo "=================================================="
echo "  🎉 部署成功！"
SERVER_IP=$(curl -s ifconfig.me || echo "你的VPS公网IP")
echo "  请在浏览器访问: http://${SERVER_IP}:8000"
echo "=================================================="
