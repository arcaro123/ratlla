"""Notify the branded web loader only after a real game frame is drawn."""
def install(namespace):
    if not namespace["HAS_JS"]:return
    App=namespace["App"];old=App.draw
    def draw(app):
        result=old(app)
        if not getattr(app,"_ratlla_web_ready",False):
            try:
                namespace["js"].window.ratllaReady()
                app._ratlla_web_ready=True
            except Exception:
                pass
        return result
    App.draw=draw
