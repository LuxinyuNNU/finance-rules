# hk-finance-rules

干净、严格按司法管辖区隔离的**香港银行 / 券商 / 金融基础设施**分流规则集，适用于 Mihomo（Clash.Meta）/ OpenClash / Surge / Loon / Stash。

## 设计原则

1. **严格司法管辖区隔离（零跨区误伤）**：
   - 仅收录香港持牌银行、香港本土及中资/互联网港股券商、香港交易所与监管机构。
   - **明确排除**所有美/欧/新/澳/台金融实体及跨区共享根域名，防止触发海外银行或美股券商风控：
     - 不收录美区/海外券商：`moomoo.com`、`futuinc.com`、`futusg.com`、`futuau.com`、`schwab.com`、`interactivebrokers.com`、`ibkr.com`、`webull.com`、`sofi.com`、`tradeup.com`、`longbridge.sg`、`usmartglobal.com`、`tradingview.com`。
     - 不收录欧洲/海外银行与支付：`n26.com`、`tech26.de`、`wise.com`、`revolut.com`、`monzo.com`、`chase.com`。
     - 不收录跨区共享根域名：`hsbc.com`（仅收 `hsbc.com.hk` / `hk.hsbc.com`）、`sc.com`（仅收 `sc.com.hk` / `standardchartered.com.hk`）、`dbs.com`、`citi.com`、`ocbc.com`、`fubon.com`。
     - 不收录第三方埋点/统计 SDK：`appsflyersdk.com`、`crashlytics.com`、`app-measurement.com`、`mixpanel.com`、`zimperium.com`。
2. **自动化防污染校验**：`scripts/build.py` 内置防劫持审计清单，CI 在每次提交自动校验，确保不会误引入上述海外金融域名或重复规则。
3. **单一入口 + 拆分可选**：既可一次性引用全量合集 `rules/hk-finance.yaml`，也可按需拆分引用银行、券商、基础设施。

## 规则文件一览

| 文件 | 用途 | 格式 |
| :--- | :--- | :--- |
| [`rules/hk-finance.yaml`](rules/hk-finance.yaml) | **全量合集**（香港银行 + 香港券商 + 交易所/监管/支付） | Clash / Mihomo (`classical`, `yaml`) |
| [`rules/hk-banks.yaml`](rules/hk-banks.yaml) | 仅香港持牌银行（传统银行 + 8 家数字银行） | Clash / Mihomo (`classical`, `yaml`) |
| [`rules/hk-brokers.yaml`](rules/hk-brokers.yaml) | 仅香港持牌券商（本地老牌 + 中资港商 + 互联网港商） | Clash / Mihomo (`classical`, `yaml`) |
| [`rules/hk-infra.yaml`](rules/hk-infra.yaml) | 仅香港交易所、监管机构、本地支付与行情 | Clash / Mihomo (`classical`, `yaml`) |
| [`rules/hk-finance.list`](rules/hk-finance.list) | 全量纯文本列表（Surge / Loon / QuantumultX / Stash） | Plain List |

## Mihomo / OpenClash 使用示例

```yaml
rule-providers:
  HK_Finance_Rules:
    type: http
    behavior: classical
    format: yaml
    url: "https://raw.githubusercontent.com/LuxinyuNNU/hk-finance-rules/main/rules/hk-finance.yaml"
    path: ./rule_provider/hk_finance.yaml
    interval: 86400

rules:
  # 你的专属海外金融规则放在上方（如 IBKR、N26、Schwab 等）
  - RULE-SET,HK_Finance_Rules,🇭🇰 香港节点

  # 可选：在主流国际服务规则（Google/Apple/AI/IBKR）之后、geolocation-!cn 之前，
  # 增加 1 行 .hk 兜底规则，可自动覆盖所有未列出的香港本地机构域名：
  # - DOMAIN-SUFFIX,hk,🇭🇰 香港节点
```

## 本地构建与校验

编辑 `source/*.list` 后运行：

```bash
python3 scripts/build.py
python3 scripts/build.py --check
```

## License

MIT
