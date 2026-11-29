---
name: subguard
description: Use the SubGuard Taku OS tool-provider plugin to evaluate AI subscription recharge offers before paying, score merchant orders for QR-code triangle scams, and generate SHA-256 tamper-evident local trade receipts.
---

# SubGuard (Taku OS Tool Provider Plugin)

Call the installed `io.github.siuserxiaowei.subguard` plugin tools through Taku OS God Mode MCP when the user asks to:

1. **Check an AI subscription recharge quote before paying** → call `check_buyer` with `product`, `price_cny`, `seller`, `channel`, and observed `flags`.
2. **Audit a card-shop / recharge order for QR-code triangle scam risk** → call `check_merchant_order` with `amount_cny`, `qr_to_pay_sec`, `orders_in_1h`, `distinct_payers`, `first_time_buyer`, `auto_deliver`, and `email_domain`.
3. **Create a tamper-evident local commitment receipt before transferring money** → call `create_receipt` with `product`, `price_cny`, `seller`, `payment`, and `promise`, then remind the user to inspect their subscription on Day 3, Day 7, and Day 27.

Always present findings as objective risk signals and cross-check suggestions rather than legal accusations.
