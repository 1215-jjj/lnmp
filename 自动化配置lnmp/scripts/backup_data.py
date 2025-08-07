#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import logging
import time
import tarfile
import schedule
from datetime import datetime
from utils import setup_logger, run_command, read_config, clean_old_files

# 添加当前目录到 Python 路径
script_dir = os.path.dirname(os.path.abspath(__file__))
if script_dir not in sys.path:
    sys.path.append(script_dir)

def backup_database(config):
    """备份 MySQL 数据库"""
    logging.info("开始备份数据库")

    # 读取 WordPress 配置
    wp_config_file = os.path.join(os.path.dirname(script_dir), 'config', 'wp_config.ini')
    wp_config = read_config(wp_config_file)
    if not wp_config:
        logging.error("读取 WordPress 配置文件失败")
        return False

    db_host = wp_config.get('database', 'host')
    db_name = wp_config.get('database', 'name')
    db_user = wp_config.get('database', 'user')
    db_password = wp_config.get('database', 'password')

    # 读取备份配置
    backup_dir = os.path.join(os.path.dirname(script_dir), 'backups')
    os.makedirs(backup_dir, exist_ok=True)

    # 备份文件名
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    backup_file = os.path.join(backup_dir, f'db_backup_{db_name}_{timestamp}.sql.gz')

    # 执行备份命令
    command = f'mysqldump -h {db_host} -u {db_user} -p{db_password} {db_name} | gzip > {backup_file}'
    success, output = run_command(command, shell=True)
    if not success:
        logging.error(f"数据库备份失败: {output}")
        return False

    logging.info(f"数据库备份成功: {backup_file}")
    return True

def backup_files(config):
    """备份 WordPress 文件"""
    logging.info("开始备份文件")

    # 读取 WordPress 配置
    wp_config_file = os.path.join(os.path.dirname(script_dir), 'config', 'wp_config.ini')
    wp_config = read_config(wp_config_file)
    if not wp_config:
        logging.error("读取 WordPress 配置文件失败")
        return False

    install_dir = wp_config.get('wordpress', 'install_dir')

    # 读取备份配置
    backup_dir = os.path.join(os.path.dirname(script_dir), 'backups')
    os.makedirs(backup_dir, exist_ok=True)

    # 备份文件名
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    backup_file = os.path.join(backup_dir, f'files_backup_{timestamp}.tar.gz')

    # 创建 tar 文件
    try:
        with tarfile.open(backup_file, 'w:gz') as tar:
            tar.add(install_dir, arcname=os.path.basename(install_dir))

        logging.info(f"文件备份成功: {backup_file}")
        return True
    except Exception as e:
        logging.error(f"文件备份失败: {e}")
        return False

def backup_task(config):
    """备份任务"""
    logging.info("开始备份任务")

    # 备份数据库
    if not backup_database(config):
        logging.error("数据库备份失败")
    else:
        logging.info("数据库备份成功")

    # 备份文件
    if not backup_files(config):
        logging.error("文件备份失败")
    else:
        logging.info("文件备份成功")

    # 清理旧备份
    backup_dir = os.path.join(os.path.dirname(script_dir), 'backups')
    expire_days = config.getint('backup', 'expire_days')
    if clean_old_files(backup_dir, expire_days):
        logging.info(f"已清理超过 {expire_days} 天的旧备份")
    else:
        logging.error("清理旧备份失败")

    logging.info("备份任务完成")

def main():
    # 设置日志
    config_file = os.path.join(os.path.dirname(script_dir), 'config', 'monitor_config.ini')
    config = read_config(config_file)
    if not config:
        # 如果无法读取配置，使用默认日志设置
        logger = setup_logger()
        logger.error("读取配置文件失败")
        return 1

    # 添加备份配置（如果不存在）
    if not config.has_section('backup'):
        config.add_section('backup')
        config.set('backup', 'interval_hours', '24')  # 默认每天备份一次
        config.set('backup', 'expire_days', '7')      # 默认保留7天备份

    log_file = os.path.join(os.path.dirname(script_dir), 'logs', 'backup.log')
    logger = setup_logger(log_file)
    logger.info("启动数据备份服务")

    # 获取备份间隔
    interval_hours = config.getint('backup', 'interval_hours')
    logger.info(f"备份间隔: {interval_hours} 小时")

    # 立即执行一次备份
    backup_task(config)

    # 设置定时任务
    schedule.every(interval_hours).hours.do(backup_task, config)

    # 循环执行定时任务
    try:
        while True:
            schedule.run_pending()
            time.sleep(60)
    except KeyboardInterrupt:
        logger.info("备份服务已停止")
        return 0
    except Exception as e:
        logger.error(f"备份服务异常: {e}")
        return 1

if __name__ == '__main__':
    sys.exit(main())