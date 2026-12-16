import os


class FakeChoice:
    def __init__(self, message):
        self.message = message


class FakeMessage:
    def __init__(self, content):
        self.content = content


class FakeCompletions:
    def create(self, model: str, temperature: float = 0,
               response_format=None, messages=None):
        prompt = "\n".join(m["content"] for m in (messages or []))
        lower = prompt.lower()
        if "planner" in lower and "next action" in lower:
            content = "move right"
            if "move right" in prompt:
                content = "pick"
        else:
            content = '{"plan":["move right"]}'
        return FakeChoice(FakeMessage(content))


class FakeChat:
    def __init__(self):
        self.completions = FakeCompletions()


class FakeClient:
    def __init__(self):
        self.chat = FakeChat()
        self.calls = 0

    def record(self):
        self.calls += 1


class OpenAICompatibleClient:
    def __init__(self):
        self.calls = 0
        api_key = os.getenv("OPENAI_API_KEY")
        if api_key:
            try:
                from openai import OpenAI
                self._sdk = OpenAI(api_key=api_key)
                self.chat = self._sdk.chat
            except Exception:
                self.chat = FakeChat()
        else:
            self.chat = FakeChat()


client = OpenAICompatibleClient()
