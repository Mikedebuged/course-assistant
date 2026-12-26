"""Reorder search results with Amazon Rerank 1.0 on Bedrock."""
import boto3

from assistant.chunking import Chunk

MODEL_ID = "amazon.rerank-v1:0"
REGION = "ca-central-1"


class Reranker:
    """Asks a Bedrock model which chunks best match a question."""

    def __init__(self, model_id: str = MODEL_ID, region: str = REGION, client=None):
        self.client = client or boto3.client("bedrock-agent-runtime", region_name=region)
        self.model_arn = f"arn:aws:bedrock:{region}::foundation-model/{model_id}"

    def best(self, question: str, chunks: list[Chunk], k: int) -> list[int]:
        """Return the positions in `chunks` of the k best matches, best first."""
        sources = [
            {"type": "INLINE", "inlineDocumentSource": {
                "type": "TEXT", "textDocument": {"text": f"{chunk.label}\n{chunk.text}"}}}
            for chunk in chunks
        ]
        response = self.client.rerank(
            queries=[{"type": "TEXT", "textQuery": {"text": question}}],
            sources=sources,
            rerankingConfiguration={
                "type": "BEDROCK_RERANKING_MODEL",
                "bedrockRerankingConfiguration": {
                    "modelConfiguration": {"modelArn": self.model_arn},
                    "numberOfResults": min(k, len(chunks)),
                },
            },
        )
        return [result["index"] for result in response["results"]]