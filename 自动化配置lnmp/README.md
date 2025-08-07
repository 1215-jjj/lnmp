# LNMP-WordPress 自动化运维工具箱

英文名：lnmp-wordpress-ops

## 项目核心目标
用 Python 脚本实现 LNMP 环境的自动化部署、WordPress 站点的快速搭建、服务监控与数据备份，替代手动操作，体现运维自动化思维。

## 技术栈
- 底层环境：Linux（Ubuntu/Debian 或 CentOS）
- LNMP 组件：Nginx、MySQL（或 MariaDB）、PHP
- 应用：WordPress
- 自动化工具：Python（subprocess 模块执行 shell 命令、configparser 处理配置、smtplib 发送告警邮件等）

## 项目结构
```
lnmp-wordpress-ops/
├── config/                  # 配置文件目录
│   ├── lnmp_config.ini      # LNMP 组件版本、安装路径等配置
│   ├── wp_config.ini        # WordPress 数据库信息、站点域名等
│   └── monitor_config.ini   # 监控阈值（CPU/内存使用率、磁盘空间等）
├── scripts/                 # 核心脚本目录
│   ├── deploy_lnmp.py       # 自动化部署 LNMP 环境
│   ├── deploy_wordpress.py  # 基于 LNMP 部署 WordPress 站点
│   ├── monitor_services.py  # 监控服务器资源和 LNMP 服务状态
│   ├── backup_data.py       # 备份 WordPress 数据（文件+数据库）
│   └── utils.py             # 通用工具函数（执行命令、日志处理等）
├── logs/                    # 脚本运行日志
├── backups/                 # 数据备份存放目录
├── README.md                # 项目说明
└── requirements.txt         # Python 依赖
```

## 核心功能说明
1. **LNMP 环境自动化部署** (deploy_lnmp.py)
   - 自动检测系统版本，安装并配置 Nginx、MySQL、PHP
   - 自动初始化 MySQL，配置 Nginx 虚拟主机
   - 安装 PHP 扩展，启动服务并设置开机自启

2. **WordPress 站点部署** (deploy_wordpress.py)
   - 自动下载 WordPress 源码、解压、配置数据库连接
   - 自动修改文件权限，输出站点访问地址

3. **服务监控** (monitor_services.py)
   - 定时监控服务器资源和 LNMP 服务状态
   - 超过阈值时发送告警邮件
   - 记录监控日志，支持按天轮转

4. **数据备份** (backup_data.py)
   - 定时备份 WordPress 网站文件和 MySQL 数据库
   - 支持设置备份保留天数
   - 支持本地备份 + 可选云存储

## 使用方法
1. 克隆项目到本地
2. 配置 config 目录下的各配置文件
3. 安装依赖：pip install -r requirements.txt
4. 运行相应脚本：python scripts/xxx.py

## 注意事项
- 请在 Linux 环境下运行此项目
- 运行脚本前请确保有足够的权限
- 首次运行前请仔细配置 config 目录下的各文件