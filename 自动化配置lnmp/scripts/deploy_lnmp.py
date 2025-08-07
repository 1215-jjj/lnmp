#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import logging
from utils import setup_logger, run_command, read_config, get_system_type

# 添加当前目录到 Python 路径
script_dir = os.path.dirname(os.path.abspath(__file__))
if script_dir not in sys.path:
    sys.path.append(script_dir)

def install_nginx(config, system_type):
    """安装并配置 Nginx"""
    logging.info("开始安装 Nginx")

    # 根据系统类型安装 Nginx
    if system_type in ['ubuntu', 'debian']:
        success, output = run_command(['apt', 'update'], shell=False)
        if not success:
            logging.error("更新软件源失败")
            return False

        success, output = run_command(['apt', 'install', '-y', 'nginx'], shell=False)
        if not success:
            logging.error("安装 Nginx 失败")
            return False
    elif system_type in ['centos', 'rhel']:
        success, output = run_command(['yum', 'install', '-y', 'nginx'], shell=False)
        if not success:
            logging.error("安装 Nginx 失败")
            return False
    else:
        logging.error(f"不支持的系统类型: {system_type}")
        return False

    # 启动 Nginx 服务并设置开机自启
    if system_type in ['ubuntu', 'debian']:
        success, output = run_command(['systemctl', 'start', 'nginx'], shell=False)
        if not success:
            logging.error("启动 Nginx 失败")
            return False

        success, output = run_command(['systemctl', 'enable', 'nginx'], shell=False)
        if not success:
            logging.error("设置 Nginx 开机自启失败")
            return False
    elif system_type in ['centos', 'rhel']:
        success, output = run_command(['service', 'nginx', 'start'], shell=False)
        if not success:
            logging.error("启动 Nginx 失败")
            return False

        success, output = run_command(['chkconfig', 'nginx', 'on'], shell=False)
        if not success:
            logging.error("设置 Nginx 开机自启失败")
            return False

    logging.info("Nginx 安装和配置成功")
    return True

def install_mysql(config, system_type):
    """安装并配置 MySQL"""
    logging.info("开始安装 MySQL")

    mysql_version = config.get('mysql', 'version')
    root_password = config.get('mysql', 'root_password')
    db_name = config.get('mysql', 'db_name')
    db_user = config.get('mysql', 'db_user')
    db_password = config.get('mysql', 'db_password')

    # 根据系统类型安装 MySQL
    if system_type in ['ubuntu', 'debian']:
        # Ubuntu/Debian 安装 MySQL
        success, output = run_command(['apt', 'update'], shell=False)
        if not success:
            logging.error("更新软件源失败")
            return False

        # 设置 MySQL root 密码
        os.environ['DEBIAN_FRONTEND'] = 'noninteractive'
        success, output = run_command([
            'apt', 'install', '-y', f'mysql-server-{mysql_version}'
        ], shell=False)
        if not success:
            logging.error("安装 MySQL 失败")
            return False

        # 设置 root 密码
        success, output = run_command([
            'mysqladmin', '-u', 'root', 'password', root_password
        ], shell=False)
        if not success:
            logging.error("设置 MySQL root 密码失败")
            return False
    elif system_type in ['centos', 'rhel']:
        # CentOS/RHEL 安装 MySQL
        # 添加 MySQL YUM 源
        success, output = run_command([
            'yum', 'install', '-y', 'https://dev.mysql.com/get/mysql80-community-release-el7-3.noarch.rpm'
        ], shell=False)
        if not success:
            logging.error("添加 MySQL YUM 源失败")
            return False

        # 安装 MySQL
        success, output = run_command(['yum', 'install', '-y', 'mysql-community-server'], shell=False)
        if not success:
            logging.error("安装 MySQL 失败")
            return False

        # 启动 MySQL
        success, output = run_command(['systemctl', 'start', 'mysqld'], shell=False)
        if not success:
            logging.error("启动 MySQL 失败")
            return False

        # 获取临时密码
        success, output = run_command([
            'grep', 'temporary password', '/var/log/mysqld.log'
        ], shell=False)
        if not success:
            logging.error("获取 MySQL 临时密码失败")
            return False

        temp_password = output.split(': ')[1].strip()

        # 修改 root 密码
        success, output = run_command([
            'mysql', '-u', 'root', '-p' + temp_password, '-e',
            f"ALTER USER 'root'@'localhost' IDENTIFIED BY '{root_password}';"\'
        ], shell=True)
        if not success:
            logging.error("修改 MySQL root 密码失败")
            return False
    else:
        logging.error(f"不支持的系统类型: {system_type}")
        return False

    # 启动 MySQL 服务并设置开机自启
    if system_type in ['ubuntu', 'debian']:
        success, output = run_command(['systemctl', 'start', 'mysql'], shell=False)
        if not success:
            logging.error("启动 MySQL 失败")
            return False

        success, output = run_command(['systemctl', 'enable', 'mysql'], shell=False)
        if not success:
            logging.error("设置 MySQL 开机自启失败")
            return False
    elif system_type in ['centos', 'rhel']:
        success, output = run_command(['systemctl', 'enable', 'mysqld'], shell=False)
        if not success:
            logging.error("设置 MySQL 开机自启失败")
            return False

    # 创建数据库和用户
    mysql_commands = [
        f"CREATE DATABASE IF NOT EXISTS {db_name};",
        f"CREATE USER IF NOT EXISTS '{db_user}'@'localhost' IDENTIFIED BY '{db_password}';",
        f"GRANT ALL PRIVILEGES ON {db_name}.* TO '{db_user}'@'localhost';",
        "FLUSH PRIVILEGES;"
    ]

    for cmd in mysql_commands:
        success, output = run_command([
            'mysql', '-u', 'root', '-p' + root_password, '-e', cmd
        ], shell=True)
        if not success:
            logging.error(f"执行 MySQL 命令失败: {cmd}")
            return False

    logging.info("MySQL 安装和配置成功")
    return True

def install_php(config, system_type):
    """安装并配置 PHP"""
    logging.info("开始安装 PHP")

    php_version = config.get('php', 'version')
    extensions = config.get('php', 'extensions').split(',')
    extensions = [ext.strip() for ext in extensions]

    # 根据系统类型安装 PHP
    if system_type in ['ubuntu', 'debian']:
        # 添加 PHP PPA 源（对于较新的 PHP 版本）
        success, output = run_command([
            'add-apt-repository', 'ppa:ondrej/php', '-y'
        ], shell=False)
        if not success:
            logging.error("添加 PHP PPA 源失败")
            return False

        success, output = run_command(['apt', 'update'], shell=False)
        if not success:
            logging.error("更新软件源失败")
            return False

        # 安装 PHP 和扩展
        php_packages = [f'php{php_version}', f'php{php_version}-fpm']
        for ext in extensions:
            php_packages.append(f'php{php_version}-{ext}')

        success, output = run_command(['apt', 'install', '-y'] + php_packages, shell=False)
        if not success:
            logging.error("安装 PHP 失败")
            return False
    elif system_type in ['centos', 'rhel']:
        # 添加 EPEL 和 Remi 源
        success, output = run_command(['yum', 'install', '-y', 'epel-release'], shell=False)
        if not success:
            logging.error("安装 EPEL 源失败")
            return False

        success, output = run_command([
            'yum', 'install', '-y', 'http://rpms.remirepo.net/enterprise/remi-release-7.rpm'
        ], shell=False)
        if not success:
            logging.error("安装 Remi 源失败")
            return False

        # 启用 Remi PHP 仓库
        success, output = run_command([
            'yum-config-manager', '--enable', f'remi-php{php_version}'
        ], shell=False)
        if not success:
            logging.error(f"启用 Remi PHP {php_version} 仓库失败")
            return False

        # 安装 PHP 和扩展
        php_packages = [f'php', f'php-fpm']
        for ext in extensions:
            php_packages.append(f'php-{ext}')

        success, output = run_command(['yum', 'install', '-y'] + php_packages, shell=False)
        if not success:
            logging.error("安装 PHP 失败")
            return False
    else:
        logging.error(f"不支持的系统类型: {system_type}")
        return False

    # 启动 PHP-FPM 服务并设置开机自启
    if system_type in ['ubuntu', 'debian']:
        php_fpm_service = f'php{php_version}-fpm'
        success, output = run_command(['systemctl', 'start', php_fpm_service], shell=False)
        if not success:
            logging.error(f"启动 {php_fpm_service} 失败")
            return False

        success, output = run_command(['systemctl', 'enable', php_fpm_service], shell=False)
        if not success:
            logging.error(f"设置 {php_fpm_service} 开机自启失败")
            return False
    elif system_type in ['centos', 'rhel']:
        success, output = run_command(['systemctl', 'start', 'php-fpm'], shell=False)
        if not success:
            logging.error("启动 php-fpm 失败")
            return False

        success, output = run_command(['systemctl', 'enable', 'php-fpm'], shell=False)
        if not success:
            logging.error("设置 php-fpm 开机自启失败")
            return False

    logging.info("PHP 安装和配置成功")
    return True

def main():
    # 设置日志
    logger = setup_logger()
    logger.info("开始 LNMP 环境自动化部署")

    # 读取配置文件
    config_file = os.path.join(os.path.dirname(script_dir), 'config', 'lnmp_config.ini')
    config = read_config(config_file)
    if not config:
        logger.error("读取配置文件失败")
        return 1

    # 获取系统类型
    system_type = get_system_type()
    if system_type == 'unknown':
        logger.error("无法确定系统类型")
        return 1

    logger.info(f"检测到系统类型: {system_type}")

    # 安装 Nginx
    if not install_nginx(config, system_type):
        logger.error("Nginx 安装失败")
        return 1

    # 安装 MySQL
    if not install_mysql(config, system_type):
        logger.error("MySQL 安装失败")
        return 1

    # 安装 PHP
    if not install_php(config, system_type):
        logger.error("PHP 安装失败")
        return 1

    logger.info("LNMP 环境部署成功")
    return 0

if __name__ == '__main__':
    sys.exit(main())