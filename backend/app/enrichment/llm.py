from functools import lru_cache
from typing import Any


@lru_cache
def _load_model(model_path: str) -> Any:
    """Loading a GGUF file per request would be far too slow - cache the
    loaded model per path. `llama_cpp` is imported lazily here (not at module
    top level) so the rest of the product works whether or not the optional
    `enrichment` extra is installed."""
    import llama_cpp

    return llama_cpp.Llama(model_path=model_path, n_ctx=4096, verbose=False)


def generate(prompt: str, model_path: str) -> str:
    model = _load_model(model_path)
    result = model.create_chat_completion(
        messages=[{"role": "user", "content": prompt}],
        max_tokens=512,
        temperature=0.1,
    )
    return result["choices"][0]["message"]["content"]
