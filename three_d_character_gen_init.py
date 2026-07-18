"""Wire helpers for three_d_character_gen.init_app (world chat)."""


def wire_init_app(app) -> None:
    """Register world group chat blueprint (safe if module missing)."""
    try:
        import world_chat_api

        world_chat_api.init_app(app)
    except Exception:
        pass
