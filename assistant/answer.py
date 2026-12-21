"""Answer a question from the course chunks with a model on Bedrock, citing its sources."""
import boto3

from assistant.chunking import Chunk

MODEL_ID = "ca.amazon.nova-lite-v1:0"
REGION = "ca-central-1"

SYSTEM_PROMPT = """You are Acolyte, a course assistant for COMP 2680 (web development) at TRU.
Answer the student's question using only the numbered course passages provided.
After each fact, cite the passage it came from in square brackets, like [2].
If the passages do not contain the answer, say you could not find it in the course materials and suggest asking the instructor.
Keep answers short and clear. 
If the question asks for the solution to an assingment, do not give it. 
Give a hint or point to the passage that explains the idea instead
If you could not find the answer, do not cite any passages."""


def build_prompt(question: str, results: list[tuple[Chunk, float]]) -> str:
    """Number the passages so the model can cite them, then add the question."""
    parts = []
    for number, (chunk, score) in enumerate(results, start=1):
        parts.append(f"[{number}] {chunk.label}\n{chunk.text}")
    passages = "\n\n".join(parts)
    return f"Course passages:\n\n{passages}\n\nQuestion: {question}"


class Answerer:
    """Calls a Bedrock chat model through the Converse API and counts tokens."""

    def __init__(self, model_id: str = MODEL_ID, region: str = REGION, client=None):
        self.client = client or boto3.client("bedrock-runtime", region_name=region)
        self.model_id = model_id
        self.input_tokens = 0
        self.output_tokens = 0

    def answer(self, question: str, results: list[tuple[Chunk, float]]) -> str:
        """Send the passages and the question, return the model's answer."""
        response = self.client.converse(
            modelId=self.model_id,
            system=[{"text": SYSTEM_PROMPT}],
            messages=[{"role": "user", "content": [{"text": build_prompt(question, results)}]}],
            inferenceConfig={"maxTokens": 500, "temperature": 0.2},
        )
        usage = response["usage"]
        self.input_tokens += usage["inputTokens"]
        self.output_tokens += usage["outputTokens"]
        return response["output"]["message"]["content"][0]["text"]
    