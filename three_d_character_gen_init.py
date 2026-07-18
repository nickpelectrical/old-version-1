"""init_app helper — keeps three_d_character_gen.py under size limits for MCP push."""
from __future__ import annotations


def wire_init_app(mod) -> None:
    """Attach routes module and define init_app on parent module."""
    import three_d_character_gen_routes as routes

    routes.attach(mod)

    def init_app(app) -> None:
        """Register blueprint on the Flask app (idempotent)."""
        name = mod.bp.name
        if name in getattr(app, "blueprints", {}):
            return
        # Register routes once before blueprint attach
        if not getattr(mod, "_routes_registered", False):
            routes.register_routes(mod.bp)
            mod._routes_registered = True
        app.register_blueprint(mod.bp)
        try:
            mod._chars_root()
            mod._jobs_dir()
        except Exception:
            pass

    mod.init_app = init_app
