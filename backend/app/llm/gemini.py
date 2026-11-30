class GeminiProvider:
    """Gemini via SDK oficial `google-genai`, pedindo resposta em JSON."""

    def __init__(
        self, api_key: str, model: str, temperature: float = 0.0, thinking: str = "low", timeout_s: float = 20.0
    ):
        from google import genai  # import aqui: os testes rodam sem o SDK em uso nem rede
        from google.genai import types

        # o SDK espera o timeout em milissegundos
        self._client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=int(timeout_s * 1000)))
        self.ultimo_modelo: str | None = None
        self._model = model
        self._temperature = temperature
        self._thinking = thinking

    def generate_json(self, system: str, user: str) -> str:
        from google.genai import types

        resposta = self._client.models.generate_content(
            model=self._model,
            contents=user,
            config=types.GenerateContentConfig(
                system_instruction=system,
                temperature=self._temperature,
                response_mime_type="application/json",
                thinking_config=types.ThinkingConfig(thinking_level=self._thinking),
            ),
        )
        self.ultimo_modelo = f"gemini:{self._model}"
        return resposta.text or ""
