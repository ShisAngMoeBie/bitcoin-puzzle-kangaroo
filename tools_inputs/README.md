# tools_inputs/ — ready-to-use inputs from privatekeys.pw (see ../REFERENCE.md)

Generated programmatically from the cross-checked `../puzzles.json`
on 2026-11-10 (see ../CROSSCHECK.md — all values MATCH privatekeys.pw).

| File | For | Contents |
|---|---|---|
| `140.txt` `145.txt` `150.txt` `155.txt` `160.txt` | KeyHunt BSGS | That puzzle's compressed pubkey hex, alone on one line |
| `keyhunt_commands.sh` | KeyHunt (CPU) | `./keyhunt -m bsgs -f tools_inputs/<n>.txt -b <n> -R` for all 5, plus the #71 rmd160 command |
| `71.rmd` | KeyHunt rmd160 / #71 | hash160 of #71's address: `f6f5431d25bbf7b12e8add9af5e3475c44a0a5b8` |
| `bitcrack_71.sh` | BitCrack (GPU) | #71 with `--keyspace 400000000000000000:7fffffffffffffffff` (= 2^70 : 2^71−1) |
| `rckangaroo_all5.sh` | RCKangaroo (GPU) | All 5: `-dp 16 -range <n−1> -start <2^(n−1) hex> -pubkey <pubkey>` — starts generated & double-checked |
| `kangaroo_jlp_125_example.txt` | JeanLucPons Kangaroo (legacy) | The reference's #125 example (start/end/pubkey). ⚠️ 125-bit interval limit — not for #140+ |

Hex-start sanity (asserted in the generator): `2^139 = 80000000000000000000000000000000000`,
`2^70 = 400000000000000000`, `2^71−1 = 7fffffffffffffffff`.
