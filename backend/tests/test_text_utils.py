from app.utils.text_utils import chunk_text, normalize_title, split_sentences


def test_normalize_title():
    assert normalize_title("  Hello, World!  ") == "hello world"


def test_split_sentences():
    sents = split_sentences("This is the first sentence of the text. This is the second sentence of the text.")
    assert len(sents) == 2


def test_chunk_text_overlap():
    text = "word " * 400
    chunks = chunk_text(text, max_chars=500, overlap=50)
    assert len(chunks) >= 2
