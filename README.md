# 配置LNMP

## 介绍
配置LNMP是一个用于快速部署LNMP（Linux, Nginx, MySQL, PHP）环境的开源项目。它简化了安装和配置过程，使开发者能够更高效地搭建Web开发环境。

## 软件架构
本项目基于常见的LNMP架构，包含以下主要组件：
- **Linux**：操作系统基础。
- **Nginx**：高性能的Web服务器。
- **MySQL**：关系型数据库管理系统。
- **PHP**：服务器端脚本语言，用于动态网页开发。

## 安装教程
1. **克隆仓库**：
   ```bash
   git clone https://gitee.com/henanzj/configure-lnmp.git
   ```
2. **进入项目目录**：
   ```bash
   cd configure-lnmp
   ```
3. **运行安装脚本**：
   ```bash
   ./install.sh
   ```

## 使用说明
- **启动服务**：
  ```bash
  ./start.sh
  ```
- **停止服务**：
  ```bash
  ./stop.sh
  ```
- **重启服务**：
  ```bash
  ./restart.sh
  ```

## 参与贡献
欢迎贡献代码和文档。请遵循以下步骤：
1. Fork 仓库。
2. 创建新分支。
3. 提交代码更改。
4. 发起 Pull Request。

## 特技
- 快速部署：一键安装LNMP环境。
- 简洁配置：简化了复杂的配置步骤。
- 跨平台支持：兼容主流Linux发行版。

## 许可证
本项目采用MIT License。详情请查看项目中的许可证文件。