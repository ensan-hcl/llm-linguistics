# Diagnostic gate

[Test set](test.json) contains 25 positive and 25 negative sentences per
language. Each selected answer agrees with three independent
GPT-6.1 Terra low-effort judgments. Paired texts were placed in distinct
sessions. [Verification](verification.json) and the run directories
preserve the full candidate audit.

All 100 raw model answers must match the test labels. The benchmark lives
outside the experimental observation corpus. [Frozen models](frozen_models.json)
records the source revision and archive hashes from before the candidate
sentences were authored. [Scores](scores.json) report their test results.
