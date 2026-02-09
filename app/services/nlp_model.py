

# app/services/nlp_model.py

_tokenizer = None
_model = None

def analyze_sentiment(texts: list[str]) -> float:
    """
    Returns sentiment score between -1 and +1
    """

    if not texts:
        return 0.0

    global _tokenizer, _model

    # 🔥 IMPORT INSIDE FUNCTION (CRITICAL)
    from transformers import AutoTokenizer, AutoModelForSequenceClassification
    import torch
    import torch.nn.functional as F

    MODEL_NAME = "ProsusAI/finbert"

    if _model is None:
        _tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
        _model = AutoModelForSequenceClassification.from_pretrained(MODEL_NAME)
        _model.eval()

    inputs = _tokenizer(
        texts,
        padding=True,
        truncation=True,
        return_tensors="pt"
    )

    with torch.no_grad():
        logits = _model(**inputs).logits
        probs = F.softmax(logits, dim=1)

    neg, neu, pos = probs.mean(dim=0).tolist()
    return round(pos - neg, 4)
