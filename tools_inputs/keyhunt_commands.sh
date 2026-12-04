#!/bin/sh
# KeyHunt (CPU, by Alberto / btcpuzzle) — commands per privatekeys.pw examples.

# --- BSGS mode: exposed-pubkey puzzles (input file = pubkey hex alone, see <n>.txt) ---
./keyhunt -m bsgs -f tools_inputs/140.txt -b 140 -R    # puzzle #140
./keyhunt -m bsgs -f tools_inputs/145.txt -b 145 -R    # puzzle #145
./keyhunt -m bsgs -f tools_inputs/150.txt -b 150 -R    # puzzle #150
./keyhunt -m bsgs -f tools_inputs/155.txt -b 155 -R    # puzzle #155
./keyhunt -m bsgs -f tools_inputs/160.txt -b 160 -R    # puzzle #160

# --- rmd160 mode: puzzle #71 (no exposed pubkey; input file = hash160 of the address) ---
./keyhunt -m rmd160 -f tools_inputs/71.rmd -b 71 -l compress -R
