# How fast is project search?

Mosspeak's built-in `/find` command took a **median of 17.32 ms** to locate one function in a synthetic project containing 1,000,000 Qwen tokens across 101 files. The result includes the source path and line number.

| What was measured | Details |
| --- | --- |
| Hardware | AMD Ryzen 5 PRO 7645, 16 GB RAM |
| Environment | Windows x64, Python 3.13.17, bundled Qwen tokenizer |
| Workload | 99 repetitive Python files, one short file with a single match, one padding file |
| Query | `/find total_due` → `pkg/checkout.py:1` |
| Timing | Two warm-up runs, 20 measured runs using a monotonic performance counter |
| Result | 16.69–18.20 ms, median 17.32 ms |

This measures **in-memory literal search** with a small result set. It excludes disk access, token counting, network requests, the interface and language model generation. Different files, hardware and queries can change the result. This test says nothing about how quickly a model answers a question or whether it can process a million tokens in one prompt.

## Reproduce

From the repository root, run the [benchmark script](search.py) with the bundled Windows tokenizer or with `tokenizers==0.22.2` installed. No model or Ollama installation is needed.

```powershell
py -3 -B benchmarks/search.py
```

The script builds the corpus in memory and checks the token count and returned location. To run the full offline test suite, use `py -3 -B -m unittest discover -v`.

<details><summary>Individual measurements in milliseconds</summary>

```text
17.33 17.97 17.30 17.83 18.20 17.21 17.34 17.33 16.90 17.24
17.45 17.31 17.17 16.85 16.69 17.58 17.33 17.40 17.20 17.12
```

</details>
