from starlette.datastructures import MutableHeaders


class CabecalhosSegurancaMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def enviar_com_cabecalhos(mensagem):
            if mensagem["type"] == "http.response.start":
                headers = MutableHeaders(scope=mensagem)
                headers["Content-Security-Policy"] = (
                    "default-src 'self'; script-src 'self'; style-src 'self'; "
                    "img-src 'self' data:; connect-src 'self'; media-src 'self'; "
                    "frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
                )
                headers["X-Content-Type-Options"] = "nosniff"
                headers["Referrer-Policy"] = "no-referrer"
                headers["Permissions-Policy"] = "microphone=(self), camera=(), geolocation=()"
                headers["Strict-Transport-Security"] = "max-age=31536000"
                headers["X-Frame-Options"] = "DENY"
                if scope["path"].startswith("/api/painel/") or scope["path"] == "/api/painel":
                    headers["Cache-Control"] = "no-store"
            await send(mensagem)

        await self.app(scope, receive, enviar_com_cabecalhos)
