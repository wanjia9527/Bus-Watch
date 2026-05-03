#!/bin/sh
# 如果数据库不存在，从 CSV 导入数据
if [ ! -f /app/data/bus_data.db ]; then
    echo "初始化数据库..."
    python scripts/fetch_all_lines.py
fi

exec uvicorn app.main:app --host 0.0.0.0 --port 8000
