#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import logging
import tarfile
import requests
from utils import setup_logger, run_command, read_config

# 添加当前目录到 Python 路径
script_dir = os.path.dirname(os.path.abspath(__file__))
if script_dir not in sys.path:
    sys.path.append(script_dir)

def download_wordpress(config):
    """下载 WordPress 源码"""
    logging.info("开始下载 WordPress 源码")

    wp_version = config.get('wordpress', 'version')
    install_dir = config.get('wordpress', 'install_dir')

    # 确保安装目录存在
    if not os.path.exists(install_dir):
        os.makedirs(install_dir, exist_ok=True)

    # 下载链接
    if wp_version == 'latest':
        download_url = 'https://wordpress.org/latest.tar.gz'
    else:
        download_url = f'https://wordpress.org/wordpress-{wp_version}.tar.gz'

    # 临时文件路径
    temp_file = '/tmp/wordpress.tar.gz'

    try:
        # 下载文件
        logging.info(f"从 {download_url} 下载 WordPress")
        response = requests.get(download_url, stream=True)
        with open(temp_file, 'wb') as f:
            for chunk in response.iter_content(chunk_size=1024):
                if chunk:
                    f.write(chunk)

        # 解压文件
        logging.info(f"解压 WordPress 到 {install_dir}")
        with tarfile.open(temp_file, 'r:gz') as tar:
            tar.extractall(path=os.path.dirname(install_dir))

        # 移动文件（如果需要）
        extracted_dir = os.path.join(os.path.dirname(install_dir), 'wordpress')
        if os.path.exists(extracted_dir) and extracted_dir != install_dir:
            # 确保目标目录为空
            if os.listdir(install_dir):
                logging.warning(f"安装目录 {install_dir} 不为空，将覆盖现有文件")
            # 移动文件
            for item in os.listdir(extracted_dir):
                src = os.path.join(extracted_dir, item)
                dst = os.path.join(install_dir, item)
                if os.path.isdir(src):
                    if not os.path.exists(dst):
                        os.makedirs(dst)
                    # 递归移动目录内容
                    for sub_item in os.listdir(src):
                        sub_src = os.path.join(src, sub_item)
                        sub_dst = os.path.join(dst, sub_item)
                        if os.path.exists(sub_dst):
                            if os.path.isdir(sub_dst):
                                os.rmdir(sub_dst)
                            else:
                                os.remove(sub_dst)
                        os.rename(sub_src, sub_dst)
                else:
                    if os.path.exists(dst):
                        os.remove(dst)
                    os.rename(src, dst)
            # 删除空目录
            os.rmdir(extracted_dir)

        # 删除临时文件
        os.remove(temp_file)

        logging.info("WordPress 下载和解压成功")
        return True
    except Exception as e:
        logging.error(f"下载或解压 WordPress 时出错: {e}")
        return False

def configure_wordpress(config):
    """配置 WordPress"""
    logging.info("开始配置 WordPress")

    install_dir = config.get('wordpress', 'install_dir')
    db_host = config.get('database', 'host')
    db_name = config.get('database', 'name')
    db_user = config.get('database', 'user')
    db_password = config.get('database', 'password')
    db_port = config.get('database', 'port')

    # 生成 wp-config.php 文件
    wp_config_sample = os.path.join(install_dir, 'wp-config-sample.php')
    wp_config = os.path.join(install_dir, 'wp-config.php')

    if not os.path.exists(wp_config_sample):
        logging.error(f"找不到 wp-config-sample.php 文件: {wp_config_sample}")
        return False

    try:
        with open(wp_config_sample, 'r') as f:
            content = f.read()

        # 替换数据库配置
        content = content.replace('database_name_here', db_name)
        content = content.replace('username_here', db_user)
        content = content.replace('password_here', db_password)
        content = content.replace('localhost', f'{db_host}:{db_port}')

        # 生成随机盐值
        salt_url = 'https://api.wordpress.org/secret-key/1.1/salt/'
        try:
            response = requests.get(salt_url)
            salt_content = response.text
            # 替换盐值部分
            start_marker = 'define(\'AUTH_KEY\',         \'put your unique phrase here\');'
            end_marker = 'define(\'NONCE_KEY\',        \'put your unique phrase here\');'
            start_index = content.find(start_marker)
            end_index = content.find(end_marker) + len(end_marker)
            if start_index != -1 and end_index != -1:
                content = content[:start_index] + salt_content + content[end_index:]
            else:
                logging.warning("无法找到盐值标记，跳过替换")
        except Exception as e:
            logging.warning(f"获取随机盐值失败: {e}，使用默认值")

        # 写入配置文件
        with open(wp_config, 'w') as f:
            f.write(content)

        logging.info("WordPress 配置成功")
        return True
    except Exception as e:
        logging.error(f"配置 WordPress 时出错: {e}")
        return False

def configure_nginx(config):
    """配置 Nginx 虚拟主机"""
    logging.info("开始配置 Nginx 虚拟主机")

    domain = config.get('wordpress', 'domain')
    install_dir = config.get('wordpress', 'install_dir')
    site_config = config.get('nginx', 'site_config')

    # 读取 LNMP 配置
    lnmp_config_file = os.path.join(os.path.dirname(script_dir), 'config', 'lnmp_config.ini')
    lnmp_config = read_config(lnmp_config_file)
    if not lnmp_config:
        logging.error("读取 LNMP 配置文件失败")
        return False

    nginx_sites_enabled = lnmp_config.get('nginx', 'sites_enabled')
    nginx_sites_available = lnmp_config.get('nginx', 'export_path')

    # 创建 Nginx 配置文件
    config_content = f'''
server {{
    listen 80;
    server_name {domain};
    root {install_dir};
    index index.php index.html index.htm;

    location / {{
        try_files $uri $uri/ /index.php?$args;
    }}

    location ~ \.php$ {{
        include snippets/fastcgi-php.conf;
        fastcgi_pass unix:/var/run/php/php-fpm.sock;
    }}

    location ~ /\.ht {{
        deny all;
    }}
}}
'''

    # 写入配置文件
    config_path = os.path.join(nginx_sites_available, site_config)
    try:
        with open(config_path, 'w') as f:
            f.write(config_content)

        # 创建符号链接
        enabled_path = os.path.join(nginx_sites_enabled, site_config)
        if os.path.exists(enabled_path):
            os.remove(enabled_path)
        os.symlink(config_path, enabled_path)

        # 测试 Nginx 配置
        success, output = run_command(['nginx', '-t'], shell=False)
        if not success:
            logging.error(f"Nginx 配置测试失败: {output}")
            return False

        # 重启 Nginx
        success, output = run_command(['systemctl', 'restart', 'nginx'], shell=False)
        if not success:
            logging.error(f"重启 Nginx 失败: {output}")
            return False

        logging.info("Nginx 虚拟主机配置成功")
        return True
    except Exception as e:
        logging.error(f"配置 Nginx 虚拟主机时出错: {e}")
        return False

def set_file_permissions(config):
    """设置文件权限"""
    logging.info("开始设置文件权限")

    install_dir = config.get('wordpress', 'install_dir')

    try:
        # 设置目录权限
        success, output = run_command(['chown', '-R', 'www-data:www-data', install_dir], shell=False)
        if not success:
            logging.error(f"设置目录权限失败: {output}")
            return False

        # 设置文件权限
        success, output = run_command(['find', install_dir, '-type', 'd', '-exec', 'chmod', '755', '{}', ';'], shell=True)
        if not success:
            logging.error(f"设置目录权限失败: {output}")
            return False

        success, output = run_command(['find', install_dir, '-type', 'f', '-exec', 'chmod', '644', '{}', ';'], shell=True)
        if not success:
            logging.error(f"设置文件权限失败: {output}")
            return False

        logging.info("文件权限设置成功")
        return True
    except Exception as e:
        logging.error(f"设置文件权限时出错: {e}")
        return False

def main():
    # 设置日志
    logger = setup_logger()
    logger.info("开始 WordPress 站点部署")

    # 读取配置文件
    config_file = os.path.join(os.path.dirname(script_dir), 'config', 'wp_config.ini')
    config = read_config(config_file)
    if not config:
        logger.error("读取配置文件失败")
        return 1

    # 下载 WordPress
    if not download_wordpress(config):
        logger.error("下载 WordPress 失败")
        return 1

    # 配置 WordPress
    if not configure_wordpress(config):
        logger.error("配置 WordPress 失败")
        return 1

    # 配置 Nginx 虚拟主机
    if not configure_nginx(config):
        logger.error("配置 Nginx 虚拟主机失败")
        return 1

    # 设置文件权限
    if not set_file_permissions(config):
        logger.error("设置文件权限失败")
        return 1

    # 输出站点信息
    domain = config.get('wordpress', 'domain')
    logger.info(f"WordPress 站点部署成功！访问地址: http://{domain}")
    return 0

if __name__ == '__main__':
    sys.exit(main())