import glob
import json
import os
from contextlib import asynccontextmanager

import boto3
import numpy as np
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

REGION = os.getenv("AWS_REGION", "us-east-1")
EMBED_MODEL = os.getenv("EMBED_MODEL_ID", "amazon.titan-embed-text-v2:0")
CHAT_MODEL = os.environ["CHAT_MODEL_ID"]
DOCS_DIR = os.getenv("DOCS_DIR", "/app/docs")
TOP_K = 3

brt = boto3.client("bedrock-runtime", region_name=REGION)
index = {"chunks": [], "vectors": None}


def embed(text: str) -> np.ndarray:
    resp = brt.invoke_model(
        modelId=EMBED_MODEL,
        body=json.dumps({"inputText": text, "dimensions": 512, "normalize": True}),
    )
    return np.array(json.loads(resp["body"].read())["embedding"])


def load_docs():
    chunks = []
    for path in sorted(glob.glob(f"{DOCS_DIR}/*.md")):
        with open(path) as f:
            for part in f.read().split("\n\n"):
                part = part.strip()
                if len(part) > 40:
                    chunks.append({"source": os.path.basename(path), "text": part})
    index["chunks"] = chunks
    index["vectors"] = np.vstack([embed(c["text"]) for c in chunks])


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_docs()
    yield


app = FastAPI(lifespan=lifespan)


class Question(BaseModel):
    question: str


@app.get("/healthz")
def healthz():
    return {"status": "ok", "chunks": len(index["chunks"])}


@app.post("/ask")
def ask(q: Question):
    if not q.question.strip():
        raise HTTPException(400, "empty question")
    scores = index["vectors"] @ embed(q.question)
    top = np.argsort(scores)[::-1][:TOP_K]
    context = "\n\n".join(
        f"[{index['chunks'][i]['source']}]\n{index['chunks'][i]['text']}" for i in top
    )
    resp = brt.converse(
        modelId=CHAT_MODEL,
        system=[{"text": "Answer only from the provided context. "
                         "If the context doesn't contain the answer, say so."}],
        messages=[{"role": "user", "content": [
            {"text": f"Context:\n{context}\n\nQuestion: {q.question}"}]}],
        inferenceConfig={"maxTokens": 512, "temperature": 0.2},
    )
    return {
        "answer": resp["output"]["message"]["content"][0]["text"],
        "sources": sorted({index["chunks"][i]["source"] for i in top}),
    }