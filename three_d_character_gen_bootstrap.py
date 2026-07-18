"""Call at end of three_d_character_gen load — wires routes + init_app."""
from __future__ import annotations


def bootstrap(mod) -> None:
    import three_d_character_gen_init
    three_d_character_gen_init.wire_init_app(mod)
