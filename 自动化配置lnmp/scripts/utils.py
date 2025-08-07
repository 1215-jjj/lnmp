#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import subprocess
import logging
import configparser
import time
from datetime import datetime

# 配置日志
def setup_logger(log_file=None):
    """设置日志记录器"""
    logger = logging.getLogger('lnmp_wordpress_ops')
    logger.setLevel(logging.INFO)

    # 清除已存在的处理器
    if logger.handlers:
        logger.handlers.clear()

    # 控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)

    # 文件处理器（如果提供了日志文件路径）
    if log_file:
        # 确保日志目录存在
        log_dir = os.path.dirname(log_file)
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir)

        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(logging.INFO)
        file_formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)

    return logger

# 执行shell命令
def run_command(command, shell=False, timeout=300):
    """执行shell命令并返回结果"""
    logger = logging.getLogger('lnmp_wordpress_ops')
    try:
        logger.info(f"执行命令: {command}")
        if shell:
            result = subprocess.run(command, shell=True, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout, text=True)
        else:
            result = subprocess.run(command, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout, text=True)
        logger.info(f"命令执行成功: {result.stdout.strip()}")
        return True, result.stdout.strip()
    except subprocess.CalledProcessError as e:
        logger.error(f"命令执行失败: {e}")
        logger.error(f"错误输出: {e.stderr.strip()}")
        return False, e.stderr.strip()
    except subprocess.TimeoutExpired:
        logger.error(f"命令执行超时: {command}")
        return False, "命令执行超时"

# 读取配置文件
def read_config(config_file):
    """读取INI配置文件"""
    if not os.path.exists(config_file):
        logging.error(f"配置文件不存在: {config_file}")
        return None

    config = configparser.ConfigParser()
    config.read(config_file, encoding='utf-8')
    return config

# 检查系统类型
def get_system_type():
    """获取系统类型（ubuntu, debian, centos等）"""
    if os.path.exists('/etc/os-release'):
        with open('/etc/os-release', 'r') as f:
            content = f.read()
            if 'ubuntu' in content.lower():
                return 'ubuntu'
            elif 'debian' in content.lower():
                return 'debian'
            elif 'centos' in content.lower():
                return 'centos'
            elif 'rhel' in content.lower():
                return 'rhel'
            else:
                return 'unknown'
    else:
        return 'unknown'

# 检查服务是否运行
def check_service_status(service_name):
    """检查Linux服务是否运行"""
    # 尝试使用systemctl
    success, output = run_command(['systemctl', 'is-active', service_name])
    if success and output.strip() == 'active':
        return True

    # 尝试使用service命令
    success, output = run_command(f'service {service_name} status', shell=True)
    if success and 'running' in output.lower():
        return True

    return False

# 清理旧文件
def clean_old_files(directory, days=7):
    """清理指定目录下超过指定天数的旧文件"""
    if not os.path.exists(directory):
        logging.error(f"目录不存在: {directory}")
        return False

    current_time = time.time()
    cutoff_time = current_time - (days * 86400)  # 86400秒 = 1天

    try:
        for filename in os.listdir(directory):
            file_path = os.path.join(directory, filename)
            if os.path.isfile(file_path):
                file_modified_time = os.path.getmtime(file_path)
                if file_modified_time < cutoff_time:
                    os.remove(file_path)
                    logging.info(f"已删除旧文件: {file_path}")
        return True
    except Exception as e:
        logging.error(f"清理旧文件时出错: {e}")
        return False

# 发送邮件
def send_email(smtp_server, smtp_port, smtp_user, smtp_password, sender, recipients, subject, message):
    """发送邮件"""
    import smtplib
    from email.mime.text import MIMEText
    from email.mime.multipart import MIMEMultipart

    try:
        # 创建邮件对象
        msg = MIMEMultipart()
        msg['From'] = sender
        msg['To'] = ', '.join(recipients)
        msg['Subject'] = subject

        # 添加邮件正文
        msg.attach(MIMEText(message, 'plain'))

        # 连接SMTP服务器
        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()  # 启用TLS加密
        server.login(smtp_user, smtp_password)

        # 发送邮件
        server.sendmail(sender, recipients, msg.as_string())
        server.quit()

        logging.info(f"邮件发送成功: {subject}")
        return True
    except Exception as e:
        logging.error(f"邮件发送失败: {e}")
        return False

if __name__ == '__main__':
    # 测试工具函数
    logger = setup_logger()
    logger.info("测试utils.py")

    # 测试执行命令
    success, output = run_command(['ls', '-la'])
    if success:
        logger.info(f"命令执行结果: {output}")
    else:
        logger.error(f"命令执行失败: {output}")

    # 测试获取系统类型
    system_type = get_system_type()
    logger.info(f"系统类型: {system_type}")