# app/services/nlp.py
from transformers import pipeline, AutoModelForSeq2SeqLM, AutoTokenizer, AutoModelForSequenceClassification
import spacy, torch, os
from functools import lru_cache

# cap CPU threads to avoid BLAS crashes
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
try:
    torch.set_num_threads(1)
except Exception:
    pass

def _prefer_device():
    # Prefer Apple GPU (MPS) if available; else CPU
    if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
        return "mps"
    return "cpu"

_DEVICE = _prefer_device()

@lru_cache
def _spacy():
    return spacy.load("en_core_web_sm")

@lru_cache
def _summarizer(model_name: str):
    if _DEVICE == "mps":
        # Explicitly load model & move to MPS for stability
        tok = AutoTokenizer.from_pretrained(model_name)
        mdl = AutoModelForSeq2SeqLM.from_pretrained(model_name)
        mdl = mdl.to("mps")
        return pipeline("summarization", model=mdl, tokenizer=tok, device="mps")
    else:
        return pipeline("summarization", model=model_name, device=-1)  # CPU

@lru_cache
def _sentiment(model_name: str):
    if _DEVICE == "mps":
        tok = AutoTokenizer.from_pretrained(model_name)
        mdl = AutoModelForSequenceClassification.from_pretrained(model_name)
        mdl = mdl.to("mps")
        return pipeline("sentiment-analysis", model=mdl, tokenizer=tok, device="mps")
    else:
        return pipeline("sentiment-analysis", model=model_name, device=-1)  # CPU

def summarize(text: str, model_name: str) -> str:
    if not text.strip():
        return ""
    chunk = text[:3000]  # keep it modest
    out = _summarizer(model_name)(chunk, max_length=120, min_length=40, do_sample=False)
    return out[0]["summary_text"]

def sentiment(text: str, model_name: str) -> str:
    if not text.strip():
        return "neutral"
    res = _sentiment(model_name)(text[:1200])
    return res[0]["label"].lower()

def extract_action_items(text: str) -> list[dict]:
    nlp = _spacy()
    doc = nlp(text)
    items: list[dict] = []
    for sent in doc.sents:
        s = sent.text.strip()
        lower = s.lower()
        if any(w in lower for w in ["should", "need to", "let's", "we will", "assign", "deadline", " by "]):
            items.append({"description": s})
    return items[:15]
