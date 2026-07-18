"""Companion: ensure poyo_cdn_proxy registers when three_d_character_gen boots.

Imported at end of three_d_character_gen.init_app OR can be forced from app:
    import three_d_character_gen_init_poyo as _poyo_wire
    _poyo_wire.ensure(app)
"""


def ensure(app) -> None:
    try:
        import poyo_cdn_proxy
        poyo_cdn_proxy.init_app(app)
    except Exception:
        pass
