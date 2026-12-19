# Proxy Configs

Personal proxy configuration assets for Stash and Loon.

## Structure

- `configs/loon/` - complete Loon configuration files.
- `rules/stash/` - Clash/Stash YAML rule providers.
- `rules/loon/` - Loon `.lsr` rule providers.
- `assets/icons/` - icons used by proxy groups.

## Rule Files

- `Custom_Direct` - custom direct rules.
- `AI` - AI service rules synced from iKeLee.
- `Apple_Push` - APNs push notification rules based on Stash FAQ and Apple's APNs network ranges.

## Raw URLs

Stash:

- `https://raw.githubusercontent.com/TianJianJun0727/proxy-configs/refs/heads/main/rules/stash/Custom_Direct.yaml`
- `https://raw.githubusercontent.com/TianJianJun0727/proxy-configs/refs/heads/main/rules/stash/AI.yaml`
- `https://raw.githubusercontent.com/TianJianJun0727/proxy-configs/refs/heads/main/rules/stash/Apple_Push.yaml`

Loon:

- `https://raw.githubusercontent.com/TianJianJun0727/proxy-configs/refs/heads/main/rules/loon/Custom_Direct.lsr`
- `https://raw.githubusercontent.com/TianJianJun0727/proxy-configs/refs/heads/main/rules/loon/Apple_Push.lsr`

## Egern rule sets

Generated Egern rules are in `rules/egern/generated/`, with upstreams and groups in `rules/egern/sources.json`. Add an HTTPS URL under `sources` and reference its name in the desired `groups` list. Each source must be an Egern YAML rule set. The configured URLs are used as written; if an upstream publishes a new URL, update the configuration.

The GitHub Actions workflow refreshes all groups daily at 02:00 UTC (10:00 Beijing time) and can also be started manually. GitHub may delay scheduled runs. A failed download, parse, or build stops publication and leaves previously committed outputs intact. The workflow log records fetched sources and before/after rule counts. Each output is deduplicated separately, so independently configurable rules remain separate. Equivalent domain suffixes and fully contained IP networks are removed within each output; other rule types are deduplicated by exact value. Sources with incompatible IP `no_resolve` options cannot be combined.

Raw links follow this pattern:

`https://raw.githubusercontent.com/TianJianJun0727/proxy-configs/refs/heads/main/rules/egern/generated/China.yaml`

Available outputs: China, Apple, Meta, AI, Direct, OpenAI, Gemini, Grok, Anthropic, AppleIntelligence, Global, GitHub, Google, Spotify, Bing, TikTok, Netflix, Telegram, Twitter, YouTube, Shopify, Disney, NTPService, Advertising, Speedtest. Rule files contain match conditions, not policies; choose DIRECT, REJECT, or a proxy in Egern. Put specialized rules before broader overlapping rules when they use different policies.

To build locally: `python -m pip install PyYAML==6.0.2` and `python scripts/build_egern_rules.py`.
