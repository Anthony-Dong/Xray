# Xray (VLESS + Reality) Docker 镜像

本仓库是 [233boy/Xray](https://github.com/233boy/Xray) 的 **Docker 化维护分支**：不再使用整机的 systemd 安装脚本，改为一个**自包含的 Docker 镜像**来部署和维护 233boy 风格的 **VLESS + Reality** 服务端——无需自己的域名和证书，TLS 握手直接"借用"真实大网站的证书，抗主动探测能力最强。

## 镜像特性

- Xray-core v26.11.9 静态二进制，多阶段构建 + SHA256 校验，支持 amd64 / arm64
- 复刻 233boy 脚本生成的 VLESS-REALITY 配置：`flow=xtls-rprx-vision`、屏蔽 BT / 国内 IP / 内网 IP
- UUID / x25519 密钥对首次启动自动生成并持久化到数据卷，重启 / 重建容器不变
- 内置 `info` 命令，随时查看连接信息与分享链接
- 构建和运行阶段均基于官方 `python:3.13-slim`。宿主机只需 Docker。镜像构建时用 `render-config.py` 生成基础配置，容器启动时用同一脚本渲染最终配置。UUID 和 REALITY 密钥在运行时加载或生成。

## 快速开始

```bash
docker build -t xray-reality .
# 国内加速:  docker build --build-arg GITHUB_MIRROR=https://ghfast.top/ -t xray-reality .
# 固定版本:  docker build --build-arg XRAY_VERSION=v26.11.9 -t xray-reality .
docker run -d --name xray --restart unless-stopped --network host -v xray-data:/etc/xray xray-reality
```

## 查看连接信息 / 分享链接

```bash
docker exec xray info     # 随时打印 地址/端口/UUID/SNI/公钥/分享链接
docker logs xray          # 启动时也会自动打印一次
```

用 v2rayN / v2rayNG / Shadowrocket / Clash.Meta 等客户端导入分享链接即可。

## 环境变量（均有默认值，可不填）

| 变量 | 默认值 | 说明 |
|---|---|---|
| `XRAY_PORT` | `443` | 监听端口 |
| `XRAY_SNI` | `www.paypal.com` | 伪装域名（233boy 候选: amazon/ebay/paypal/aws） |
| `XRAY_UUID` | 随机生成并持久化 | 用户 ID |
| `XRAY_PRIVATE_KEY` / `XRAY_PUBLIC_KEY` | 随机生成并持久化 | Reality 密钥对，只给私钥会自动推导公钥 |
| `XRAY_ADDR` | 自动探测公网 IP | 分享链接里拼的服务器地址 |
| `XRAY_LOG_LEVEL` | `warning` | 日志级别 |
| `XRAY_ACCESS_LOG` | `/dev/null` | 访问日志，改 `/dev/stdout` 可在 docker logs 看连接记录 |
| `XRAY_BAN_BT` / `XRAY_BAN_CN` / `XRAY_BAN_PRIVATE` | `true` | 屏蔽 BT / 国内 IP / 内网 IP |

| `XRAY_SITE_STATS` | `false` | 生成配置时启用站点分类与本机 Stats API |

站点流量和 IP 流量的小时、日报部署方式见 [流量统计](traffic/README.md)。

## 日常维护

```bash
docker stop xray        # 停止
docker start xray       # 启动
docker restart xray     # 重启
docker rm -f xray       # 删除容器 (xray-data 卷保留, 凭据不丢)
docker logs -f xray     # 跟踪日志
```

升级 Xray 版本：改 Dockerfile 里的 `XRAY_VERSION`（或 `latest`）→ `docker build` → `docker rm -f xray` → 重新 `docker run`。保留原数据卷可继续使用现有客户端配置，替换容器时连接会短暂中断。

## 备份与迁移

备份配置与凭据数据卷：

```bash
tar -czf xray-data-backup.tar.gz -C /var/lib/docker/volumes/xray-data/_data .
```

在新机器检出仓库后，构建镜像并恢复数据卷：

```bash
docker build -t xray-reality .
mkdir -p /var/lib/docker/volumes/xray-data/_data
tar -xzf xray-data-backup.tar.gz -C /var/lib/docker/volumes/xray-data/_data
docker run -d --name xray --restart unless-stopped --network host -v xray-data:/etc/xray xray-reality
```

UUID / 公钥 / SNI 原样迁移，客户端零改动。**注意**：`xray-data-backup.tar.gz` 含私钥，不要提交到仓库或放到不安全的地方（已在 .gitignore 中排除）。

## 与上游脚本的差异

| 上游 233boy 脚本 | 本镜像 |
|---|---|
| systemd 服务管理 | Docker 容器 + `--restart unless-stopped` |
| 交互式 `xray` 管理命令 | `docker exec xray info` |
| 一键 bbr 等内核调优 | 宿主机自行执行 `sysctl` |
| 安装时随机选 SNI | 固定默认 `www.paypal.com`（环境变量可改） |
| 整机安装，重装麻烦 | 镜像零依赖，`docker save/load` 随处迁移 |

配置生成逻辑参考了 [上游 VLESS-REALITY 实现](https://github.com/233boy/Xray)。
