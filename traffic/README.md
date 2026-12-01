# Xray 流量统计

## 站点分组

为使用镜像入口脚本生成配置的容器设置 `XRAY_SITE_STATS=true`。启用后先匹配原有的拦截规则，再按 YouTube、GitHub、OpenAI（含 Codex）、Google 分配出站标签，其余走 direct。Stats API 只监听 `127.0.0.1:10085`。站点采集不需要访问日志。

已有自定义配置可以在宿主机上用 `python3 render-config.py --add-site-stats 原配置.json > 候选配置.json` 生成候选文件。保持配置文件权限仅管理员可读，先执行 `docker exec xray xray run -test -c /etc/xray/<候选配置文件名>`，再备份并替换运行配置，重启容器。启用前确认本机 10085 未被占用。

## 在宿主机安装采集任务

需要 Python 3.9+、systemd 和名为 `xray` 的 Docker 容器。从仓库根目录运行：

```bash
sudo install -d -m 0700 /var/lib/xray-traffic
sudo install -m 0755 traffic/xray-site-traffic /usr/local/bin/xray-site-traffic
sudo install -m 0644 traffic/systemd/xray-site-traffic.{service,timer} /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now xray-site-traffic.timer
sudo /usr/local/bin/xray-site-traffic day
```

IP 计量任务使用独立的 nftables 表。部署这个任务前，确认容器使用 host 网络、systemd cgroup，公网网卡名为 `eth0`，代理监听 TCP 443，且 conntrack mark 位 `0x20000000` 未被其他规则使用。若环境不同，先调整脚本中的相应配置。安装方法相同，使用 `traffic/xray-traffic` 和 `xray-traffic-meter.{service,timer}`。查询用 `sudo xray-traffic hour` 或 `sudo xray-traffic day --at 2026-12-01`。

两套任务均每分钟采集，按北京时间汇总并保留约 90 天。站点分组依赖 GeoSite 规则和可识别域名；IP 统计可查看来源和出口目的，不能将两者逐一配对。EIP 计费口径只看发往客户端和目的端的公网出方向用量。容器内地址库随镜像分发，当前未配置自动更新。
