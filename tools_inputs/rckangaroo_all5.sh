#!/bin/sh
# RCKangaroo (GPU, by RetiredCoder) — all 5 exposed-pubkey puzzles.
# Pattern per privatekeys.pw for #140: -dp 16 -range <bits-1> -start <2^(bits-1) in hex, no 0x> -pubkey <compressed>
# NOTE: no GPU on Muse's VM — these are ready to copy to a GPU box / pool. -dp 16 as in the reference example.

# Puzzle #140 — 14.0 BTC — 1QKBaU6WAeycb3DbKbLBkX7vJiaS8r42Xo — expected 2^70 kangaroo ops
RCKangaroo -dp 16 -range 139 -start 80000000000000000000000000000000000 -pubkey 031f6a332d3c5c4f2de2378c012f429cd109ba07d69690c6c701b6bb87860d6640

# Puzzle #145 — 14.5 BTC — 19GpszRNUej5yYqxXoLnbZWKew3KdVLkXg — expected 2^72.5 kangaroo ops
RCKangaroo -dp 16 -range 144 -start 1000000000000000000000000000000000000 -pubkey 03afdda497369e219a2c1c369954a930e4d3740968e5e4352475bcffce3140dae5

# Puzzle #150 — 15.0 BTC — 1MUJSJYtGPVGkBCTqGspnxyHahpt5Te8jy — expected 2^75 kangaroo ops
RCKangaroo -dp 16 -range 149 -start 20000000000000000000000000000000000000 -pubkey 03137807790ea7dc6e97901c2bc87411f45ed74a5629315c4e4b03a0a102250c49

# Puzzle #155 — 15.5 BTC — 1AoeP37TmHdFh8uN72fu9AqgtLrUwcv2wJ — expected 2^77.5 kangaroo ops
RCKangaroo -dp 16 -range 154 -start 400000000000000000000000000000000000000 -pubkey 035cd1854cae45391ca4ec428cc7e6c7d9984424b954209a8eea197b9e364c05f6

# Puzzle #160 — 16.0 BTC — 1NBC8uXJy1GiJ6drkiZa1WuKn51ps7EPTv — expected 2^80 kangaroo ops
RCKangaroo -dp 16 -range 159 -start 8000000000000000000000000000000000000000 -pubkey 02e0a8b039282faf6fe0fd769cfbc4b6b4cf8758ba68220eac420e32b91ddfa673
