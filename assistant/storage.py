"""Copy the saved index from S3, for when Acolyte runs on AWS."""
from pathlib import Path

import boto3

FILES = ("vectors.npy", "chunks.json")


def download_index(bucket: str, folder: Path, client=None) -> None:
    """Download the two files that `Index.save` wrote into `folder`."""
    client = client or boto3.client("s3")
    folder.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        client.download_file(bucket, f"index/{name}", str(folder / name))