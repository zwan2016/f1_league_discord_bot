# Vendored F1 2026 parser

`packets2026.py` is the unmodified parser from the MIT-licensed
[f1-packets 2026.1.1](https://pypi.org/project/f1-packets/2026.1.1/) wheel
(line endings normalized). Wheel SHA-256:
`261185bc4550d5b409cea0e93df1b325f0315787407e2bfef8c9e05df22e1cfb`.
See `LICENSE.f1-packets` for its license.

The installed `f1-packets` dependency remains on 2025 to preserve existing
recorders. Both releases use the same `f1.packets` module name, so upgrading
that dependency alone would break 2025-format recording. The adapter in
`udp_capture/packets.py` selects by packet_format, never game_year.
