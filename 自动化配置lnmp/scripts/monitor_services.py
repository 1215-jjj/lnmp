#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import logging
import time
import schedule
import psutil
from datetime import datetime
from utils import setup_logger, read_config, check_service_status, send_email, clean_old_files

# 添加当前目录到 Python 路径
script_dir = os.path.dirname(os.path.abspath(__file__))
if script_dir not in sys.path:
    sys.path.append(script_dir)

def get_system_metrics():
    """获取系统资源指标"""
    # CPU 使用率
    cpu_usage = psutil.cpu_percent(interval=1)

    # 内存使用率
    memory = psutil.virtual_memory()
    memory_usage = memory.percent

    # 磁盘使用率（根目录）
    disk = psutil.disk_usage('/')
    disk_usage = disk.percent

    # MySQL 连接数（模拟，实际需要连接数据库查询）
    mysql_connections = 0
    try:
        import pymysql
        lnmp_config_file = os.path.join(os.path.dirname(script_dir), 'config', 'lnmp_config.ini')
        lnmp_config = read_config(lnmp_config_file)
        if lnmp_config:
            db_host = 'localhost'
            db_user = lnmp_config.get('mysql', 'root_password')
            db_password = lnmp_config.get('mysql', 'root_password')
            conn = pymysql.connect(host=db_host, user='root', password=db_password)
            cursor = conn.cursor()
            cursor.execute("SHOW STATUS LIKE 'Threads_connected'")
            result = cursor.fetchone()
            if result:
                mysql_connections = int(result[1])
            cursor.close()
            conn.close()
    except Exception as e:
        logging.warning(f"获取 MySQL 连接数失败: {e}")

    # PHP-FPM 进程数
    php_fpm_processes = 0
    try:
        for proc in psutil.process_iter(['name']):
            if proc.info['name'] == 'php-fpm':
                php_fpm_processes += 1
    except Exception as e:
        logging.warning(f"获取 PHP-FPM 进程数失败: {e}")

    return {
        'cpu_usage': cpu_usage,
        'memory_usage': memory_usage,
        'disk_usage': disk_usage,
        'mysql_connections': mysql_connections,
        'php_fpm_processes': php_fpm_processes
    }

def check_thresholds(metrics, config):
    """检查是否超过阈值"""
    thresholds = {
        'cpu_usage': config.getfloat('thresholds', 'cpu_threshold'),
        'memory_usage': config.getfloat('thresholds', 'memory_threshold'),
        'disk_usage': config.getfloat('thresholds', 'disk_threshold'),
        'mysql_connections': config.getint('thresholds', 'mysql_connections_threshold'),
        'php_fpm_processes': config.getint('thresholds', 'php_fpm_processes_threshold')
    }

    alerts = []

    for metric, value in metrics.items():
        if value > thresholds[metric]:
            alerts.append({
                'metric': metric,
                'value': value,
                'threshold': thresholds[metric]
            })

    return alerts

def check_service_statuses(config):
    """检查服务状态"""
    services = config.get('services', 'services').split(',')
    services = [service.strip() for service in services]

    failed_services = []

    for service in services:
        if not check_service_status(service):
            failed_services.append(service)

    return failed_services

def send_alert_email(config, alerts, failed_services):
    """发送告警邮件"""
    if not config.getboolean('email', 'enabled'):
        logging.info("邮件告警已禁用")
        return False

    smtp_server = config.get('email', 'smtp_server')
    smtp_port = config.getint('email', 'smtp_port')
    smtp_user = config.get('email', 'smtp_user')
    smtp_password = config.get('email', 'smtp_password')
    sender = config.get('email', 'sender')
    recipients = config.get('email', 'recipients').split(',')
    recipients = [recipient.strip() for recipient in recipients]

    # 构建邮件主题和内容
    subject = "服务器监控告警"
    message = "服务器监控告警\n\n"

    if alerts:
        message += "资源使用超过阈值:\n"
        for alert in alerts:
            message += f"  - {alert['metric']}: {alert['value']} (阈值: {alert['threshold']})\n"
        message += "\n"

    if failed_services:
        message += "服务运行异常:\n"
        for service in failed_services:
            message += f"  - {service}: 未运行\n"

    # 发送邮件
    return send_email(
        smtp_server, smtp_port, smtp_user, smtp_password, sender, recipients, subject, message
    )

def monitor_task(config):
    """监控任务"""
    logging.info("开始监控任务")

    # 获取系统指标
    metrics = get_system_metrics()
    logging.info(f"系统指标: {metrics}")

    # 检查阈值
    alerts = check_thresholds(metrics, config)

    # 检查服务状态
    failed_services = check_service_statuses(config)

    # 发送告警（如果有）
    if alerts or failed_services:
        logging.warning(f"发现 {len(alerts)} 个指标超过阈值，{len(failed_services)} 个服务异常")
        send_alert_email(config, alerts, failed_services)
    else:
        logging.info("所有指标正常，所有服务运行正常")

    # 清理旧日志
    log_file = config.get('system', 'log_file')
    if log_file:
        log_dir = os.path.dirname(log_file)
        expire_days = config.getint('system', 'expire_days')
        clean_old_files(log_dir, expire_days)

    logging.info("监控任务完成")

def main():
    # 设置日志
    config_file = os.path.join(os.path.dirname(script_dir), 'config', 'monitor_config.ini')
    config = read_config(config_file)
    if not config:
        # 如果无法读取配置，使用默认日志设置
        logger = setup_logger()
        logger.error("读取配置文件失败")
        return 1

    log_file = config.get('system', 'log_file')
    logger = setup_logger(log_file)
    logger.info("启动服务器监控服务")

    # 获取监控间隔
    interval = config.getint('system', 'interval')
    logger.info(f"监控间隔: {interval} 秒")

    # 立即执行一次监控
    monitor_task(config)

    # 设置定时任务
    schedule.every(interval).seconds.do(monitor_task, config)

    # 循环执行定时任务
    try:
        while True:
            schedule.run_pending()
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("监控服务已停止")
        return 0
    except Exception as e:
        logger.error(f"监控服务异常: {e}")
        return 1

if __name__ == '__main__':
    sys.exit(main())