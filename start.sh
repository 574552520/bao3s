#!/bin/bash
# 爆款复刻3s - Linux/Mac 启动脚本

echo "========================================"
echo "  爆款复刻3s - 启动脚本"
echo "========================================"
echo

# 检查 Python
if ! command -v python3 &> /dev/null; then
    echo "[错误] 未找到 Python，请先安装 Python 3.9+"
    exit 1
fi

# 检查虚拟环境
if [ ! -d "venv" ]; then
    echo "[信息] 正在创建虚拟环境..."
    python3 -m venv venv
fi

# 激活虚拟环境
source venv/bin/activate

# 检查依赖
if ! pip show fastapi &> /dev/null; then
    echo "[信息] 正在安装依赖..."
    pip install -r requirements.txt
fi

# 检查 .env
if [ ! -f ".env" ]; then
    echo "[警告] 未找到 .env 文件，正在从 .env.example 复制..."
    cp .env.example .env
    echo "[提示] 请编辑 .env 文件配置 API 密钥"
fi

# 启动
echo
echo "[信息] 正在启动服务..."
echo "[信息] API 文档地址: http://localhost:8000/docs"
echo "[信息] 按 Ctrl+C 停止服务"
echo

cd backend
python main.py
