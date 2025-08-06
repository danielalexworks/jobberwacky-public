from openai import OpenAI
import config

class AgentCore:
    def __init__(self, system_prompt: str):
        self.client = OpenAI()
        self.system_prompt = system_prompt

    def chat(self, user_input: str) -> str:
        response = self.client.chat.completions.create(
            #model="gpt-3.5-turbo",
            model="gpt-4.1",
            messages=[
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": user_input}
            ]
        )
        return response.choices[0].message.content.strip()
