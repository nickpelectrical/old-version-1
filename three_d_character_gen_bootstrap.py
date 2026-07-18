"""Bootstrap side-effects for three_d_character_gen (world chat wire)."""


def bootstrap(mod) -> None:
    """Called from three_d_character_gen.init_app when present."""
    app = getattr(mod, "_boot_app", None)
    if app is None:
        return
    try:
        import world_chat_api

        world_chat_api.init_app(app)
    except Exception:
        pass
