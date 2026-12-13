#!/usr/bin/env python3
"""Build Clash/Mihomo YAML and plain .list rulesets from source/*.list with strict cross-region isolation audits."""

from pathlib import Path
import argparse
import sys

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "source"
OUT_DIR = ROOT / "rules"

HK_SUB_SOURCES = [
    ("hk-banks", "Hong Kong Licensed Banks (Traditional & Digital)"),
    ("hk-brokers", "Hong Kong Licensed Brokers (Local, Chinese-funded & Internet)"),
    ("hk-infra", "Hong Kong Financial Infrastructure, Regulators & Local Payment"),
]

SINGLE_REGION_SOURCES = [
    ("us-finance", "United States Financial Services (Banks, Brokers, Credit Cards & Tax)"),
    ("de-finance", "Germany Financial Services (Banks, Digital Banks, Brokers & Regulators)"),
]

# Domains that must NEVER appear in ANY regional ruleset (dedicated policy groups or global SDKs)
GLOBALLY_FORBIDDEN_DOMAINS = [
    # Dedicated broker/payment policy groups (managed independently)
    "interactivebrokers.com",
    "interactivebrokers.com.hk",
    "ibkr.com",
    "ibkr.com.hk",
    "paypal.com",
    # Cross-region shared global root domains
    "hsbc.com",
    "sc.com",
    "www.sc.com",
    "api.sc.com",
    "dbs.com",
    "ocbc.com",
    "fubon.com",
    "wise.com",
    "revolut.com",
    "monzo.com",
    "stripe.com",
    # Global analytics / security SDKs
    "appsflyersdk.com",
    "crashlytics.com",
    "app-measurement.com",
    "mixpanel.com",
    "zimperium.com",
]

# Canary domains per region: each region MUST match its own canaries and MUST NOT match any other region's canaries
REGION_CANARIES = {
    "hk-finance": [
        "www.bochk.com",
        "www.hsbc.com.hk",
        "www.chiefgroup.com.hk",
        "www.bsgroup.com.hk",
        "www.futunn.com",
        "www.longportapp.com",
        "www.za.group",
        "www.sfc.hk",
    ],
    "us-finance": [
        "www.moomoo.com",
        "www.futuinc.com",
        "www.schwab.com",
        "www.schwab.com.hk",
        "www.chase.com",
        "www.bankofamerica.com",
        "www.us.hsbc.com",
        "www.fidelity.com",
        "www.robinhood.com",
        "www.plaid.com",
    ],
    "de-finance": [
        "n26.com",
        "app.tech26.de",
        "www.deutsche-bank.de",
        "www.commerzbank.de",
        "www.dkb.de",
        "www.ing.de",
        "www.traderepublic.com",
        "www.c24.de",
    ],
}

VALID_TYPES = {"DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD"}


def parse_source(path: Path) -> list[str]:
    rules = []
    seen = set()
    for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split(",")]
        if len(parts) != 2 or parts[0] not in VALID_TYPES or not parts[1]:
            raise ValueError(f"{path.name}:{lineno}: invalid rule format: {line!r}")
        normalized = f"{parts[0]},{parts[1].lower()}"
        if normalized in seen:
            raise ValueError(f"{path.name}:{lineno}: duplicate rule: {normalized}")
        seen.add(normalized)
        rules.append(normalized)
    return rules


def rule_matches_domain(rule: str, domain: str) -> bool:
    rtype, value = rule.split(",", 1)
    domain = domain.lower()
    if rtype == "DOMAIN":
        return domain == value
    if rtype == "DOMAIN-SUFFIX":
        return domain == value or domain.endswith("." + value)
    if rtype == "DOMAIN-KEYWORD":
        return value in domain
    return False


def audit_regions(region_rules: dict[str, list[str]]) -> list[str]:
    violations = []

    # 1. Check globally forbidden domains across every region
    for region, rules in region_rules.items():
        for rule in rules:
            for forbidden in GLOBALLY_FORBIDDEN_DOMAINS:
                if rule_matches_domain(rule, forbidden):
                    violations.append(f"[{region}] rule {rule!r} matches globally protected domain {forbidden!r}")

    # 2. Check exact rule duplication across regions
    seen_owner: dict[str, str] = {}
    for region, rules in region_rules.items():
        for rule in rules:
            if rule in seen_owner:
                violations.append(f"Duplicate rule {rule!r} in both [{seen_owner[rule]}] and [{region}]")
            seen_owner[rule] = region

    # 3. Check canary ownership and cross-region isolation
    for target_region, canaries in REGION_CANARIES.items():
        for dom in canaries:
            matched_regions = [
                r for r, rules in region_rules.items() if any(rule_matches_domain(rule, dom) for rule in rules)
            ]
            if target_region not in matched_regions:
                violations.append(f"[{target_region}] failed to match its own canary domain {dom!r}")
            foreign = [r for r in matched_regions if r != target_region]
            if foreign:
                violations.append(f"Cross-region hijack: {dom!r} ({target_region}) also matched by {foreign}")

    return violations


def render_yaml(title: str, rules: list[str]) -> str:
    header = [
        f"# {title}",
        "# Generated by scripts/build.py — do not edit manually.",
        f"# Total rules: {len(rules)}",
        "payload:",
    ]
    body = [f"  - '{r}'" for r in rules]
    return "\n".join(header + body) + "\n"


def render_list(title: str, rules: list[str]) -> str:
    header = [
        f"# {title}",
        "# Generated by scripts/build.py — do not edit manually.",
        f"# Total rules: {len(rules)}",
    ]
    return "\n".join(header + rules) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Verify generated files are up-to-date and pass audit")
    args = parser.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    outputs: dict[Path, str] = {}
    region_rules: dict[str, list[str]] = {}

    # Build HK split + combined
    hk_combined = []
    hk_seen = set()
    for slug, title in HK_SUB_SOURCES:
        rules = parse_source(SRC_DIR / f"{slug}.list")
        outputs[OUT_DIR / f"{slug}.yaml"] = render_yaml(title, rules)
        for r in rules:
            if r not in hk_seen:
                hk_seen.add(r)
                hk_combined.append(r)

    hk_title = "Hong Kong Financial Services All-in-One (Banks + Brokers + Infrastructure)"
    outputs[OUT_DIR / "hk-finance.yaml"] = render_yaml(hk_title, hk_combined)
    outputs[OUT_DIR / "hk-finance.list"] = render_list(hk_title, hk_combined)
    region_rules["hk-finance"] = hk_combined

    # Build US & DE
    for slug, title in SINGLE_REGION_SOURCES:
        rules = parse_source(SRC_DIR / f"{slug}.list")
        outputs[OUT_DIR / f"{slug}.yaml"] = render_yaml(title, rules)
        outputs[OUT_DIR / f"{slug}.list"] = render_list(title, rules)
        region_rules[slug] = rules

    violations = audit_regions(region_rules)
    if violations:
        print("CROSS-REGION ISOLATION AUDIT FAILED:", file=sys.stderr)
        for v in violations:
            print(f"  - {v}", file=sys.stderr)
        return 1

    summary = ", ".join(f"{k}={len(v)}" for k, v in region_rules.items())

    if args.check:
        stale = []
        for path, expected in outputs.items():
            if not path.exists() or path.read_text(encoding="utf-8") != expected:
                stale.append(str(path.relative_to(ROOT)))
        if stale:
            print("Generated files out of date:", ", ".join(stale), file=sys.stderr)
            return 1
        print(f"OK: {summary}; 0 cross-region violations; all artifacts up to date.")
        return 0

    for path, content in outputs.items():
        path.write_text(content, encoding="utf-8")
        print(f"Wrote {path.relative_to(ROOT)}")
    print(f"Build succeeded: {summary}; 0 cross-region violations.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
