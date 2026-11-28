# Citation integrity and evaluation

A source ID alone can be misleading. The cited source may live in a collection yet never have been retrieved for the answer. A quotation can also contain a silent unit or punctuation change. An audit pairs the answer with a case recorded separately and checks the allowed source and exact span. A stable fingerprint covers the source text, allowed source lists and citation requirements.

Treat citation integrity as one evaluation layer. Measure answer correctness, retrieval quality and factual support with the evaluation methods appropriate to the application. Exact spans make review faster by giving a human or another evaluator the original text. See the [ALCE paper](https://arxiv.org/abs/2305.14627) and the [MLflow RAG evaluation guide](https://mlflow.org/articles/catch-regressions-early-with-rag-evaluation-and-mlflow-for-engineers/).

The demonstration contains three synthetic cases. The baseline passes all three. The candidate changes one quotation and cites an out-of-context source in a different case. The third case allows an evidence-free response. These cases demonstrate behavior and exit codes. Use representative examples from your own task to assess a model.
