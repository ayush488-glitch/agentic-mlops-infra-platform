# Haiku 4.5 evaluation on synthetic evidence

Expectations frozen in 7ac78f0. Each column counts correct choices out of 19. First and corrected scores were identical. The SDK rejected the first invocation before transmission due to an unsupported temperature option. Those reservations remain in the ledger. Subsequent batches had no missing cases.

| Batch | Route | Proposal | Review | USD | Elapsed seconds |
|---|---:|---:|---:|---:|---:|
| 2 / v1 | 16 | 13 | 14 | 0.011742 | 21.4 |
| 2 / v2 | 17 | 17 | 13 | 0.013752 | 21.9 |
| 3 / v3 | 17 | 18 | 16 | 0.014502 | 11.1 |
| 4 / v4 | 19 | 19 | 17 | 0.013932 | 11.2 |
| 5 / v4 | 19 | 19 | 19 | 0.014475 | 11.2 |

Batch 4 wrongly turned two algorithm corrections into training. Batch 5 prevents review from escalating advice to execution. Cases Q–S were fresh at the first evaluation and reused during tuning. These results do not estimate performance on unseen requests. No external ML operations ran in these tests.

The integration audit reran v4 with the same 19 cases after adding the execution veto. All 19 first and final decisions matched at each of the three phases. Recorded cost was $0.014475. The separate isolated test rejects RUN after WAIT.
