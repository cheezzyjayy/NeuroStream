#!/bin/bash

# NeuroStream 快速启动脚本
# 这个脚本会在多个终端窗口中启动所有必要的服务

echo "🧠 启动 NeuroStream BCI 系统..."

# 获取脚本所在目录
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# 启动 EEG 模拟器
echo "⚡ 启动 EEG 模拟器..."
osascript -e "tell application \"Terminal\" to do script \"cd '$SCRIPT_DIR' && source venv/bin/activate && python eeg_simulator.py\""

# 等待 2 秒
sleep 2

# 启动后端服务器
echo "🚀 启动后端服务器..."
osascript -e "tell application \"Terminal\" to do script \"cd '$SCRIPT_DIR' && source venv/bin/activate && uvicorn main:app --reload --port 8000\""

# 等待 2 秒
sleep 2

# 启动前端服务器
echo "🎨 启动前端服务器..."
osascript -e "tell application \"Terminal\" to do script \"cd '$SCRIPT_DIR/frontend' && npm run dev\""

# 等待 3 秒让服务器完全启动
sleep 3

# 打开浏览器
echo "🌐 打开浏览器..."
open http://localhost:5173

echo "✅ 所有服务已启动！"
echo ""
echo "终端窗口说明："
echo "  窗口1: EEG 模拟器 (生成测试数据)"
echo "  窗口2: 后端服务器 (http://127.0.0.1:8000)"
echo "  窗口3: 前端开发服务器 (http://localhost:5173)"
echo ""
echo "要停止服务，请在每个终端窗口中按 Ctrl+C"
