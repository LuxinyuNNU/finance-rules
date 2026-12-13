# finance-rules

干净、严格按司法管辖区隔离的**分地区金融服务（香港 / 美国 / 德国）**分流规则集，适用于 Mihomo（Clash.Meta）/ OpenClash / Surge / Loon / Stash。

## 设计原则

1. **严格按司法管辖区隔离（零跨区误伤）**：
   - 每个地区规则集仅收录该地区实体域名，CI 自动运行跨区互斥审计，确保不同地区之间零重叠、零劫持：
     - **香港 (`hk-finance`)**：仅收香港持牌银行、香港本地/中资/互联网港股券商及交易所监管（绝不收 `moomoo.com`、`schwab.com`、`n26.com`、`hsbc.com`、`sc.com`）。
     - **美国 (`us-finance`)**：覆盖嘉信理财、Moomoo US、Fidelity、Vanguard、Robinhood、Webull US、Chase、BoA、Citi US、Amex、HSBC US、华美/Velo、Plaid、Zelle 及美国征信/税务（**不含** `IBKR` 与 `PayPal`，方便单独分流）。
     - **德国 (`de-finance`)**：覆盖 N26、德意志银行、商业银行、Sparkasse、DKB、ING DE、C24、Trade Republic、Scalable Capital、BaFin、SCHUFA 等德国本土银行与券商。
   - **全局黑名单保护**：自动拦截跨区共享根域名（`hsbc.com`、`sc.com`、`dbs.com`、`ocbc.com`、`fubon.com`、`wise.com`、`revolut.com`、`stripe.com`）与第三方埋点/安全 SDK（`appsflyersdk.com`、`crashlytics.com`、`app-measurement.com`、`mixpanel.com`、`zimperium.com`）。
2. **自动化构建与 CI 校验**：所有 `rules/*` 由 `scripts/build.py` 从 `source/*.list` 自动编译生成，每次推送自动执行金丝雀域名归属测试与跨区互斥校验。

## 规则文件一览

| 地区 | 文件 | 用途 | 格式 |
| :--- | :--- | :--- | :--- |
| 🇭🇰 香港 | [`rules/hk-finance.yaml`](rules/hk-finance.yaml) | **香港全量合集**（银行 + 券商 + 交易所/监管/支付） | Clash / Mihomo (`classical`, `yaml`) |
| 🇭🇰 香港 | [`rules/hk-banks.yaml`](rules/hk-banks.yaml) / [`hk-brokers.yaml`](rules/hk-brokers.yaml) / [`hk-infra.yaml`](rules/hk-infra.yaml) | 香港拆分规则集 | Clash / Mihomo (`classical`, `yaml`) |
| 🇺🇸 美国 | [`rules/us-finance.yaml`](rules/us-finance.yaml) | **美国金融合集**（美股券商 + 美卡银行 + ACH/征信） | Clash / Mihomo (`classical`, `yaml`) |
| 🇩🇪 德国 | [`rules/de-finance.yaml`](rules/de-finance.yaml) | **德国金融合集**（N26 + 德国传统/数字银行 + 券商） | Clash / Mihomo (`classical`, `yaml`) |
| 通用 | `rules/{hk,us,de}-finance.list` | 纯文本列表（Surge / Loon / QuantumultX / Stash） | Plain List |

## Mihomo / OpenClash 使用示例

```yaml
rule-providers:
  HK_Finance_Rules:
    type: http
    behavior: classical
    format: yaml
    url: "https://raw.githubusercontent.com/LuxinyuNNU/finance-rules/main/rules/hk-finance.yaml"
    path: ./rule_provider/hk_finance.yaml
    interval: 86400

  US_Finance_Rules:
    type: http
    behavior: classical
    format: yaml
    url: "https://raw.githubusercontent.com/LuxinyuNNU/finance-rules/main/rules/us-finance.yaml"
    path: ./rule_provider/us_finance.yaml
    interval: 86400

  DE_Finance_Rules:
    type: http
    behavior: classical
    format: yaml
    url: "https://raw.githubusercontent.com/LuxinyuNNU/finance-rules/main/rules/de-finance.yaml"
    path: ./rule_provider/de_finance.yaml
    interval: 86400

rules:
  # 你的独立金融规则（如 IBKR）放在上方
  - RULE-SET,US_Finance_Rules,🇺🇸 美国金融
  - RULE-SET,DE_Finance_Rules,🇩🇪 德国节点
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
