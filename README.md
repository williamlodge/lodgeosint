# LodgeOSINT

One-time digital footprint reports — email and username scans across 2,700+ platforms, breach intelligence, dated verification stamps. Defensive OSINT only.

**Live:** https://lodgeosint.com (waitlist mode)

## What's here

| Path | What it is |
|---|---|
| `index.html` | Landing page — single-file, no build step. Paper-cream editorial + acid-green accent design system. Animated scan terminal hero, redacted sample report, pricing, ground rules, waitlist capture. |
| `collect.php` | Waitlist endpoint — appends signup emails (timestamp, IP) to `waitlist.txt`. Deploy next to index.html on the VPS. |
| `docs/MVP_SPEC.md` | Full MVP spec — product definition, architecture, DB schema, build phases with go/no-go gates, open decisions. |

## Deploy

```bash
# from the repo folder on your machine
scp index.html collect.php root@YOUR_VPS:/root/vpsdownload/
# on the VPS
cp /root/vpsdownload/index.html /root/vpsdownload/collect.php /home/admin/domains/lodgeosint.com/public_html/
chown admin:admin /home/admin/domains/lodgeosint.com/public_html/*.php /home/admin/domains/lodgeosint.com/public_html/*.html
```

If `collect.php` is absent the waitlist form degrades gracefully and stores signups in the visitor's browser (localStorage) — no errors, no fake success.

## Status

- Landing page: **live** in waitlist mode
- Scan engine (user-scanner, MIT): Phase 0 accuracy benchmark pending
- Checkout, order queue, PDF pipeline: not built (Phase 1)
- Methodology + terms pages: pending (required before paid orders)

## Ground rules (non-negotiable)

1. Defensive/authorized use only — acknowledgment required at order time
2. "Account exists" never means "this is your person" — confidence-rated findings only
3. Published refund policy: scan fails = refund; completed scan = results stand
4. Target data purged 90 days after delivery

---

Built by [William Lodge](https://williamlodge.com) · Powered by the [user-scanner](https://github.com/kaifcodec/user-scanner) engine (MIT)
