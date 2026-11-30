class GeminiProvider:
    """Gemini via SDK oficial `google-genai`, pedindo resposta em JSON."""

    def __init__(self, api_key: str, model: str, temperature: float = 0.0):
        from google import genai  # import aqui: os testes rodam sem o SDK em uso nem rede

        self._client = genai.Client(api_key=api_key)
        self._model = model
        self._temperature = temperature

    def generate_json(self, system: str, user: str) -> str:
        from google.genai import types

        resposta = self._client.models.generate_content(
            model=self._model,
            contents=user,
            config=types.GenerateContentConfig(
                system_instruction=system,
                temperature=self._temperature,
                response_mime_type="application/json",
            ),
        )
        return resposta.text or ""
