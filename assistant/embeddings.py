"""Turn text into vectors with Amazon Titan Embeddings V2 on Bedrock"""
import json

import boto3
import numpy as np

MODEL_ID = "amazon.titan-embed-text-v2:0"
REGION = "ca-central-1"
DIMENSIONS = 1024

class Embedder:
    """Calls Titan to embed text, reusing one Bedrock connetion and countind tokens."""
    
    def __init__(self, region: str = REGION, dimensions: int = DIMENSIONS):
        self.client = boto3.client("bedrock-runtime", region_name=region)
        self.dimensions = dimensions
        self.tokens = 0 # running total, for the cost tracj=king in RQ3
        
        
        
    def embed(self, text: str) -> np.ndarray:
        """Return one normalised vector for `text` ."""
        body = json.dumps({"inputText": text, "dimensions": self.dimensions, "normalize": True})
        response = self.client.invoke_model(modelId=MODEL_ID, body=body)    
        result = json.loads(response["body"].read())
        self.tokens += result["inputTextTokenCount"]
        return np.array(result["embedding"], dtype=np.float32)