"""Optional Mistral transport. Offline checks use a mocked HTTP boundary."""
import json
import os
import urllib.error
import urllib.request


def complete(question, evidence, *, api_key=None, model=None, opener=urllib.request.urlopen):
    key = api_key or os.environ.get("MISTRAL_API_KEY")
    chosen = model or os.environ.get("MISTRAL_MODEL")
    if not key or not chosen:
        raise ValueError("Set MISTRAL_API_KEY and an account-available MISTRAL_MODEL explicitly")
    payload = {"model": chosen, "max_tokens": 600, "response_format": {"type": "json_object"},
               "messages": [{"role": "system", "content": 'Use only the supplied evidence. Return JSON with answer, citations [{source,quote}], and confidence (0..1). Abstain when evidence is insufficient.'},
                            {"role": "user", "content": json.dumps({"question": question, "evidence": evidence})}]}
    req = urllib.request.Request("https://api.mistral.ai/v1/chat/completions", data=json.dumps(payload).encode(),
                                 headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"}, method="POST")
    try:
        with opener(req, timeout=30) as response:
            result = json.load(response)
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Model provider HTTP {exc.code}; verify access and limits") from None
    return json.loads(result["choices"][0]["message"]["content"])
