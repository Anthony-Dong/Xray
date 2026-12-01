#!/usr/bin/env python3
"""Generate, render, or enable site statistics on an Xray configuration."""
import argparse
import json
import os
from pathlib import Path
from copy import deepcopy

SITE_GROUPS = ("youtube", "github", "openai", "google")
BLOCK_RULES = (
    ("XRAY_BAN_BT", "protocol", "bittorrent"),
    ("XRAY_BAN_CN", "ip", "geoip:cn"),
    ("XRAY_BAN_PRIVATE", "ip", "geoip:private"),
)


def enabled(name, default):
    value = os.environ.get(name, default)
    if value not in {"true", "false"}:
        raise ValueError(f"{name} must be true or false")
    return value == "true"


def block_rules(use_environment=False):
    return [
        {"type": "field", field: [value], "outboundTag": "block"}
        for name, field, value in BLOCK_RULES
        if not use_environment or enabled(name, "true")
    ]


def template():
    return {
        "log": {"access": "/dev/null", "error": "/dev/stderr", "loglevel": "warning"},
        "dns": {},
        "inbounds": [{
            "tag": "vless-reality",
            "listen": "0.0.0.0",
            "port": 443,
            "protocol": "vless",
            "settings": {"clients": [{"flow": "xtls-rprx-vision"}], "decryption": "none"},
            "streamSettings": {"network": "tcp", "security": "reality", "realitySettings": {"shortIds": [""]}},
            "sniffing": {"enabled": True, "destOverride": ["http", "tls"], "routeOnly": True},
        }],
        "outbounds": [
            {"tag": "direct", "protocol": "freedom", "settings": {}},
            {"tag": "block", "protocol": "blackhole", "settings": {}},
        ],
        "routing": {"domainStrategy": "IPIfNonMatch", "rules": block_rules()},
    }


def add_site_stats(config):
    tags = {"site-" + name for name in SITE_GROUPS}
    if "api" in config or "stats" in config or any(out.get("tag") in tags for out in config["outbounds"]):
        raise ValueError("configuration already has an API, Stats, or site tags")
    direct = next((out for out in config["outbounds"] if out.get("tag") == "direct"), None)
    if direct is None or direct.get("protocol") != "freedom":
        raise ValueError("expected the direct freedom outbound")
    if not any(inbound.get("tag") == "vless-reality" for inbound in config["inbounds"]):
        raise ValueError("missing vless-reality inbound")
    config["stats"] = {}
    config["api"] = {"tag": "traffic-api", "services": ["StatsService"]}
    config["inbounds"].append({
        "tag": "traffic-api-in", "listen": "127.0.0.1", "port": 10085,
        "protocol": "dokodemo-door", "settings": {"address": "127.0.0.1"},
    })
    config.setdefault("policy", {}).setdefault("system", {}).update(
        statsOutboundUplink=True, statsOutboundDownlink=True
    )
    routing = config.setdefault("routing", {})
    routing["domainStrategy"] = "IPOnDemand"
    rules = routing.setdefault("rules", [])
    rules.insert(0, {"type": "field", "inboundTag": ["traffic-api-in"], "outboundTag": "traffic-api"})
    for site in SITE_GROUPS:
        tag = "site-" + site
        rules.append({
            "type": "field", "inboundTag": ["vless-reality"],
            "domain": ["geosite:" + site], "outboundTag": tag,
        })
        outbound = deepcopy(direct)
        outbound["tag"] = tag
        config["outbounds"].append(outbound)
    return config


def render(config):
    env = os.environ
    config["log"].update(access=env["XRAY_ACCESS_LOG"], loglevel=env["XRAY_LOG_LEVEL"])
    inbound = config["inbounds"][0]
    port = int(env["XRAY_PORT"])
    if not 1 <= port <= 65535:
        raise ValueError("XRAY_PORT must be between 1 and 65535")
    inbound["port"] = port
    inbound["settings"]["clients"][0]["id"] = env["XRAY_UUID"]
    sni = env["XRAY_SNI"]
    inbound["streamSettings"]["realitySettings"].update(
        dest=sni + ":443", serverNames=[sni, ""],
        publicKey=env["XRAY_PUBLIC_KEY"], privateKey=env["XRAY_PRIVATE_KEY"],
    )
    config["routing"]["rules"] = block_rules(use_environment=True)
    if enabled("XRAY_SITE_STATS", "false"):
        add_site_stats(config)
    return config


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--template", action="store_true", help="emit the build-time template")
    mode.add_argument("--render", type=Path, metavar="TEMPLATE", help="render a template using runtime environment")
    mode.add_argument("--add-site-stats", type=Path, metavar="CONFIG", help="add site stats to an existing config")
    args = parser.parse_args()
    try:
        if args.template:
            config = template()
        elif args.render:
            config = render(json.loads(args.render.read_text(encoding="utf-8")))
        else:
            config = add_site_stats(json.loads(args.add_site_stats.read_text(encoding="utf-8")))
    except (KeyError, OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(config, indent=2))


if __name__ == "__main__":
    main()
