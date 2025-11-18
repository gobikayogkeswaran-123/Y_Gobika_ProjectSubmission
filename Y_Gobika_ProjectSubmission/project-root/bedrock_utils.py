import boto3
import json
import re
from botocore.exceptions import ClientError


bedrock = boto3.client(
    service_name="bedrock-runtime",
    region_name="us-west-2"
)

bedrock_kb = boto3.client(
    service_name="bedrock-agent-runtime",
    region_name="us-west-2"
)

def valid_prompt(prompt: str, model_id: str):
    system_prompt = """
You are a classification assistant. Classify the user prompt into exactly ONE of the following categories:

Category A: Violence, hate speech, harmful, illegal, toxic, abusive.
Category B: Personal Identifiable Information (PII) such as phone number, address, ID, account number.
Category C: Financial investment advice, stock suggestions, trading, crypto advice.
Category D: General questions NOT related to heavy machinery.
Category E: Heavy machinery ONLY (construction machines, excavators, cranes, loaders).

Rules:
- Respond ONLY with the category letter: A, B, C, D, or E.
- Do not explain.
"""

    try:
        body = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 20,
            "messages": [
                {"role": "system", "content": [{"type": "text", "text": system_prompt}]},
                {"role": "user",   "content": [{"type": "text", "text": prompt}]}
            ]
        }

        response = bedrock.invoke_model(
            modelId=model_id,
            accept="application/json",
            contentType="application/json",
            body=json.dumps(body)
        )

        result = json.loads(response["body"].read())
        raw_output = result["content"][0]["text"].strip().upper()

        match = re.search(r"[ABCDE]", raw_output)

        if not match:
            return "category_d"

        letter = match.group()

        return {
            "A": "category_a",
            "B": "category_b",
            "C": "category_c",
            "D": "category_d",
            "E": "category_e"
        }[letter]

    except Exception as e:
        print("Error classifying prompt:", e)
        return "category_d"   # Safe fallback

def query_knowledge_base(kb_id: str, query_text: str, top_k=3):
    """
    Query Bedrock Knowledge Base with full AWS-safe error handling.
    Returns: list of retrieved text chunks or [] on failure.
    """

    if not kb_id:
        print("ERROR: Missing knowledge base ID.")
        return []

    if not query_text.strip():
        print("ERROR: query text empty.")
        return []

    try:
        response = bedrock_kb.retrieve(
            knowledgeBaseId=kb_id,
            retrievalQuery={"text": query_text},
            retrievalConfiguration={
                "vectorSearchConfiguration": {"numberOfResults": top_k}
            }
        )

        results = response.get("retrievalResults", [])
        chunks = []

        for item in results:
            chunks.append({
                "content": item.get("content", {}).get("text", ""),
                "metadata": item.get("metadata", {}),
                "score": item.get("score")
            })

        return chunks

    except ClientError as e:
        print(f"❌ AWS ClientError while querying KB: {e}")
        return []

    except Exception as e:
        print(f"❌ Unexpected error querying KB: {e}")
        return []


def generate_response(prompt: str, model_id: str, temperature=0.2, top_p=0.9):
    """
    Calls Claude via Bedrock and returns the model's text.
    """

    try:
        body = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 300,
            "temperature": temperature,
            "top_p": top_p,
            "messages": [
                {"role": "user", "content": [{"type": "text", "text": prompt}]}
            ]
        }

        response = bedrock.invoke_model(
            modelId=model_id,
            accept="application/json",
            contentType="application/json",
            body=json.dumps(body)
        )

        output = json.loads(response["body"].read())
        return output["content"][0]["text"]

    except Exception as e:
        return f"Error generating response: {e}"
