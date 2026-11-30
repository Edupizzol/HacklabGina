GROQ_BASE_URL = "https://api.groq.com/openai/v1"


class GroqProvider:
    """Groq pela API compatível com OpenAI, pedindo resposta em JSON."""

    def __init__(self, api_key: str, model: str, temperature: float = 0.0):
        from openai import OpenAI  # import aqui: os testes rodam sem rede

        self._client = OpenAI(api_key=api_key, base_url=GROQ_BASE_URL)
        self._model = model
        self._temperature = temperature

    def generate_json(self, system: str, user: str) -> str:
        resposta = self._client.chat.completions.create(
            model=self._model,
            temperature=self._temperature,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        return resposta.choices[0].message.content or ""
