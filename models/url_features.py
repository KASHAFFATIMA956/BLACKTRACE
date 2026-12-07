"""Consistent lexical representation for URL character sequences.

Inputs are encoded with the original Kaggle character vocabulary and truncated
at 200 characters, matching the project's existing data preparation.
"""
import pickle
from pathlib import Path
import numpy as np

VOCAB_PATH = Path(__file__).resolve().parent.parent / 'data' / 'char_vocab.pkl'
with VOCAB_PATH.open('rb') as f:
    CHAR_VOCAB = pickle.load(f)
MAX_LENGTH = 200
FEATURE_NAMES = (['url_length', 'unique_chars', 'digit_fraction', 'letter_fraction',
                  'punctuation_fraction', 'max_repeated_char'] +
                 [f'char_{c}' for c in 'abcdefghijklmnopqrstuvwxyz0123456789'] +
                 [f'symbol_{name}' for name in ('dot','slash','hyphen','underscore','at','question','equals','percent','ampersand','colon','plus')] +
                 ['https_prefix', 'http_prefix', 'www_prefix'])
SYMBOLS = '.-_@?=%&:+#'

def encode_urls(urls):
    x = np.zeros((len(urls), MAX_LENGTH), dtype=np.int32)
    for i, url in enumerate(urls):
        for j, char in enumerate(url[:MAX_LENGTH]):
            x[i, j] = CHAR_VOCAB.get(char, 0)
    return x

def transform(x):
    x = np.asarray(x, dtype=np.int32)
    if x.ndim != 2 or x.shape[1] != MAX_LENGTH:
        raise ValueError('Expected URL token matrix with width 200')
    n = x.shape[0]
    length = np.maximum((x != 0).sum(axis=1).astype(np.float32), 1)
    columns = [length / MAX_LENGTH]
    # Count unique tokens, ignoring padding. Prevent excessive memory usage.
    columns.append(np.array([len(np.unique(row[row != 0])) for row in x], dtype=np.float32) / length)
    digit_ids = [CHAR_VOCAB[c] for c in '0123456789']
    letter_ids = [CHAR_VOCAB[c] for c in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ']
    digits = np.isin(x, digit_ids).sum(axis=1).astype(np.float32) / length
    letters = np.isin(x, letter_ids).sum(axis=1).astype(np.float32) / length
    columns.extend([digits, letters, 1 - digits - letters])
    # Longest run of identical characters, normalized; useful for repetitive URLs.
    repeats = (x[:, 1:] == x[:, :-1]) & (x[:, 1:] != 0)
    columns.append(repeats.sum(axis=1).astype(np.float32) / length)
    for c in 'abcdefghijklmnopqrstuvwxyz0123456789':
        ids = [CHAR_VOCAB[c]]
        if c.isalpha(): ids.append(CHAR_VOCAB[c.upper()])
        columns.append(np.isin(x, ids).sum(axis=1).astype(np.float32) / length)
    for c in SYMBOLS:
        columns.append((x == CHAR_VOCAB[c]).sum(axis=1).astype(np.float32) / length)
    for prefix in ['https://','http://','www.']:
        prefix_ids = np.array([CHAR_VOCAB[c] for c in prefix],dtype=np.int32)
        columns.append(np.all(x[:, :len(prefix_ids)] == prefix_ids, axis=1).astype(np.float32))
    out = np.column_stack(columns).astype(np.float32)
    assert out.shape[1] == len(FEATURE_NAMES)
    return out

def vectorize_urls(urls):
    return transform(encode_urls(urls))
