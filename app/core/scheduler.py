import subprocess
import sys
import os
import logging
from apscheduler.schedulers.background import BackgroundScheduler

logger = logging.getLogger(__name__)
scheduler = BackgroundScheduler()


def daily_data_refresh():
    """每日凌晨 3:00 刷新线路/站点数据"""
    logger.info("开始每日数据刷新...")
    script_path = os.path.join(os.path.dirname(__file__), "..", "..", "scripts", "fetch_all_lines.py")
    try:
        result = subprocess.run(
            [sys.executable, script_path],
            capture_output=True, text=True, timeout=300
        )
        if result.returncode == 0:
            logger.info("数据刷新完成")
        else:
            logger.error(f"数据刷新失败: {result.stderr}")
    except Exception as e:
        logger.error(f"数据刷新异常: {e}")


def start_scheduler():
    scheduler.add_job(daily_data_refresh, 'cron', hour=3, minute=0, id='daily_refresh')
    scheduler.start()
    logger.info("调度器已启动，每日 03:00 刷新数据")


def stop_scheduler():
    if scheduler.running:
        scheduler.shutdown()
