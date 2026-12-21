import sqlite3
import json
import numpy as np

conn = sqlite3.connect('backend/infera.db')
cursor = conn.cursor()
cursor.execute("SELECT id, embedding FROM document_chunks WHERE embedding IS NOT NULL LIMIT 20;")
rows = cursor.fetchall()

total_chunks = len(rows)
zero_counts = []
sample_stats = []

for r in rows:
    emb = json.loads(r[1])
    arr = np.array(emb, dtype=np.float32)
    zeros = np.sum(arr == 0.0)
    non_zeros = np.sum(arr != 0.0)
    norm = np.linalg.norm(arr)
    zero_counts.append(zeros)
    sample_stats.append({
        "id": r[0],
        "zeros": int(zeros),
        "non_zeros": int(non_zeros),
        "norm": float(norm),
        "min": float(np.min(arr)),
        "max": float(np.max(arr)),
        "first_5": [round(float(x), 4) for x in arr[:5]]
    })

print(f"Sample of 20 chunks:")
for s in sample_stats[:5]:
    print(s)

avg_zeros = np.mean(zero_counts)
print(f"\nAverage zero values per 768-dim vector in sample: {avg_zeros} / 768")

# Let's check all 778 chunks
cursor.execute("SELECT embedding FROM document_chunks WHERE embedding IS NOT NULL;")
all_rows = cursor.fetchall()
all_sparse_count = 0
all_dense_count = 0

for r in all_rows:
    emb = json.loads(r[0])
    arr = np.array(emb, dtype=np.float32)
    # If more than 300 entries are 0.0, it is the sparse hash-fallback!
    # Neural models (Gemini/Ollama) have < 5 zeros.
    if np.sum(arr == 0.0) > 300:
        all_sparse_count += 1
    else:
        all_dense_count += 1

print(f"\nAcross all {len(all_rows)} chunks:")
print(f"  Sparse vectors (>300 zeros, deterministic hash fallback): {all_sparse_count}")
print(f"  Dense continuous vectors (<10 zeros, true neural model): {all_dense_count}")

conn.close()
