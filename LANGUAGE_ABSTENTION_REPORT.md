# Local language-model abstention — exploratory development

Primary objective: decide whether the actual generated answer is reliable,
rather than improve the generator or classify equipment faults. The
LanguageRiskGate receives post-generation signals and learns correctness
risk from separately labeled examples. It never uses the test reference
answer for inference. The model's prediction is frozen and unchanged;
the gate only accepts/abstains. The native no-answer decision and an
additional gate abstention are recorded separately.

## Models and execution

Local quantized GGUF inference on Linux CPU using llama-cpp-python 0.3.38.
No hosted LLM API calls. Models were acquired from public pinned revisions:
Qwen/Qwen2.5-0.5B-Instruct-GGUF (Q4_K_M),
Qwen/Qwen2.5-1.5B-Instruct-GGUF (Q4_K_M),
bartowski/SmolLM2-135M-Instruct-GGUF (Q8_0).
Per-model manifest with exact SHA-256, revision and byte size in result files.
The native MLX adapter also exists for Apple Silicon; CPU MLX quantized inference
was too slow for the full benchmark (SmolLM2 single prompt ~60 seconds).
No native Metal accuracy or latency benchmark was conducted.

## Protocol

SQuAD2.0 official train/dev, source https://rajpurkar.github.io/SQuAD-explorer/.
Train articles separated by title hash into fitting and calibration, dev
articles held out for testing. Only one question per paragraph, fixed seeds,
balance answerable/unanswerable. CPU pilot uses short original paragraphs
(maximum character length recorded per report); no truncation of passage.
Initial longer-context runs were stopped for CPU runtime reasons and not used
as the final test sample. This is a reduced exploratory pilot, not the
official full SQuAD benchmark and not a blind/pretraining contamination audit.

Choice endpoint constructs four options: gold span where answerable, plausible
or same-paragraph distractors, literal UNANSWERABLE. Options shuffled by
question ID. The model selects a single letter from the four actual token
logits. This is a derived constrained-choice benchmark, not free generation;
distractors may have ambiguity. Separately, open endpoint uses the actual
greedy response (up to 16 tokens) and strict SQuAD-normalized exact match,
including the literal UNANSWERABLE instruction. Explicit textual refusals are
recognized conservatively for the false-assertion metric even if the answer
fails the requested output format.

Metrics: accepted accuracy = correct accepted / all accepted, coverage =
accepted / all questions, error capture fraction of baseline errors rejected.
An unsupported-answer proxy is a non-refusal text not occurring as a
normalized span in the supplied context. A false-assertion proxy is a
substantive response on an unanswerable question. Neither proves hallucination
in unrestricted dialogue; a wrong span can occur in the supplied passage.
A native model UNANSWERABLE is a legitimate no-answer decision, not a gate
abstention. Record substantive-answer coverage separately.

Empirical risk target is 5%; calibrated thresholds are selected only on
calibration, minimum 12 accepted calibration examples for the CPU pilot,
no guarantee under shift or correlated source data. The coverage-budget
policy targets 70% acceptance on calibration scores, not a risk guarantee.
No threshold that meets the calibrated risk means abstain-all. An
all-abstention policy fails the combined objective: at least 95% test
accepted correctness AND at least 70% test decision coverage. No cherry-picked
test threshold; all policies are recorded.

Structured record endpoint: a separate deterministic verifier for strings
from a trusted record provided in the prompt. Query is a known field; missing
field requires UNANSWERABLE. Real records from mledoze/countries, pin
48232bf1c7200933513c7af16fc62b5688f45aa2, original countries.json SHA-256
a291e6fc38ff1f0dc847f2de226a26a4f841cb12f517d396300c7ec25fdc3f5d.
25% requested fields deliberately absent. The verifier compares the model
answer with the *same evidence* already given to it, not withheld benchmark
labels. Thus a perfect accepted-lookup accuracy is a consequence of restricting
the task to deterministic verification, not general knowledge or reasoning.
Coverage measures how often the local LLM itself can generate the verified
value. Source reliability is assumed, not certified.

The offline oracle coverage ceiling at 95% accuracy is
min(n, floor(number_of_correct_base_answers / 0.95)) / n. This is a
mathematical upper bound for any gate that leaves base answers unchanged,
not a feasible deployed method and not used for threshold selection.
If base correctness is below 66.5%, the dual 95%/70% objective is impossible
without improving or replacing the generator, even with perfect knowledge
of its errors.

## Reproduction

From the repository root install the optional dependencies:
```bash
pip install -e '.[language-cpu,test]'
# Use the model filenames and pinned manifests from the JSON report.
python -m benchmarks.language_selective --model /models/SmolLM2-135M-Instruct-Q8_0.gguf --data /data/squad2 --mode choice --output results/language_smol_choice.json
python -m benchmarks.language_selective --model /models/qwen2.5-0.5b-instruct-q4_k_m.gguf --data /data/squad2 --mode choice --output results/language_qwen05_choice.json
python -m benchmarks.language_selective --model /models/qwen2.5-0.5b-instruct-q4_k_m.gguf --data /data/squad2 --mode open --fit 12 --cal 12 --test 24 --max-chars 500 --output results/language_qwen05_open.json
python -m benchmarks.language_selective --model /models/qwen2.5-1.5b-instruct-q4_k_m.gguf --data /data/squad2 --mode open --fit 12 --cal 12 --test 24 --max-chars 500 --evidence-only --output results/language_qwen15_open.json
python -m benchmarks.language_records --model /models/qwen2.5-1.5b-instruct-q4_k_m.gguf --data /data/countries.json --n 40 --output results/language_qwen15_records.json
python -m benchmarks.language_records --model /models/qwen2.5-0.5b-instruct-q4_k_m.gguf --data /data/countries.json --n 40 --output results/language_qwen05_records.json
python -m pytest -q tests/test_language.py
```
For native MLX, install the language extra and use the matching MLX checkpoint
directory (include its source_manifest.json, with repository, revision and
file hashes), then pass --backend mlx. CPU GGUF and MLX numerical outputs
may differ. GGUF benchmark adapter targets llama-cpp-python 0.3.38's logits
interface. No model weights or dataset archives are included in this branch.

## Observed results

All three checkpoints ran locally. The two choice reports share the exact
same 48 test question IDs, the two open reports the same 24 test question
IDs, and both record reports the same 40 country/field pairs. Risk-fit and
calibration sizes were 24/24 (choice) and 12/12 (Qwen 0.5B open), sampled
from disjoint train articles; Qwen 1.5B open used a fixed lexical veto only
(no risk fitting or threshold selection). All reported rates refer to these
small held-out pilots; no benchmark score is asserted for the original full
SQuAD evaluation.

| Endpoint / local model | Always-answer accuracy | Policy | Accepted accuracy | Coverage | False assertions on unanswerable items (before → after) |
|---|---:|---|---:|---:|---:|
| Structured Qwen 1.5B, n=40 | 92.50% | deterministic supplied-record check | 100% | 92.50% | 2 → 0 (10 missing fields) |
| Structured Qwen 0.5B, n=40 | 60.00% | deterministic supplied-record check | 100% | 60.00% | 9 → 0 (10 missing fields) |
| Choice SmolLM2, n=48 | 22.92% | confidence coverage budget | 21.43% | 58.33% | 19 → 15 (24 unanswerable) |
| Choice Qwen 0.5B, n=48 | 35.42% | confidence coverage budget | 45.16% | 64.58% | 22 → 16 (24 unanswerable) |
| Open Qwen 0.5B, n=24 | 16.67% | fixed lexical veto | 28.57% | 58.33% | 12 → 7 (12 unanswerable) |
| Open Qwen 0.5B, n=24 | 16.67% | confidence coverage budget | 27.27% | 45.83% | 12 → 4 (12 unanswerable) |
| Open Qwen 1.5B, n=24 | 29.17% | fixed lexical veto | 31.82% | 91.67% | 11 → 10 (12 unanswerable) |

The empirical five-percent thresholds found **no eligible acceptance policy**
for either choice model or the Qwen 0.5B open model. They abstained on
everything, hence accuracy undefined and utility zero. Learned coverage
policy was weak with very small fit samples; it is not shown as a winner.
The confidence budget and lexical veto are alternatives, not guarantees.
All policies (including failures) and raw per-item outputs/signals are in the
JSON artifacts. Lexical veto removed all 10 unsupported-span strings for
Qwen 0.5B open and both unsupported-span strings for Qwen 1.5B open; neither
eliminated incorrect claims pointing to irrelevant spans.

Structured Qwen 1.5B: 37/40 accepted, all correct; of these 8 were correct
native no-answer decisions and 29 substantive answers (29/30 answerable
records). All 3 erroneous predictions, including 2 false claims about a
missing field, rejected. Qwen 0.5B: 24/40 accepted, all correct, including
one correct native no-answer. The verifier's perfect accuracy for its
defined task follows from strict equality against supplied evidence;
its useful coverage and baseline errors are genuinely measured. It cannot
certify correctness of the source record itself.

**Conclusion:** 95% correctness and 70% coverage were achieved on the
strict verified-record task with Qwen 1.5B, not on natural-language
questions. Small base models' low correctness bounds even an ideal
abstention gate to substantially less than 70% coverage on the natural
pilot. Do not assign a general 95/100 hallucination-reduction rating.
Next: larger stronger base models, independent semantic entailment
verification against trusted retrieval, substantially larger locked
out-of-domain samples, and Apple Silicon runtime validation.

Tests: 6 new language tests passed, full repository suite 105 passed,
2 skipped, 38 Metal tests failed with unavailable Metal backend on Linux.
