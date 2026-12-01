# Keep blocking rules ahead of site classifications and preserve the default outbound.
["youtube", "github", "openai", "google"] as $groups
| if .api or .stats or any(.outbounds[]; (.tag // "") | startswith("site-")) then
    error("site grouping requires a config without an existing stats API or site tags")
  else . end
| (.outbounds[] | select(.tag == "direct" and .protocol == "freedom")) as $direct
| .stats = {}
| .api = {"tag": "traffic-api", "services": ["StatsService"]}
| .inbounds += [{
    "tag": "traffic-api-in", "listen": "127.0.0.1", "port": 10085,
    "protocol": "dokodemo-door", "settings": {"address": "127.0.0.1"}
  }]
| .policy.system.statsOutboundUplink = true
| .policy.system.statsOutboundDownlink = true
| .routing.domainStrategy = "IPOnDemand"
| .routing.rules = (
    [{"type": "field", "inboundTag": ["traffic-api-in"], "outboundTag": "traffic-api"}]
    + .routing.rules
    + [$groups[] | {
        "type": "field", "inboundTag": ["vless-reality"],
        "domain": ["geosite:" + .], "outboundTag": ("site-" + .)
      }]
  )
| .outbounds += [$groups[] | . as $group | $direct + {"tag": ("site-" + $group)}]
