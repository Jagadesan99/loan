# Loan data projects

Three independent studies cover repayment outcomes, loan performance over time and matching incoming payments. Each folder has its own setup, tests and limitations. Use Python 3.12 and run the commands from the corresponding folder.

| Question | Where to start | Data |
|---|---|---|
| How much do account characteristics improve risk ranking? | [Credit model validation](risk) | Historical UCI contracts |
| Which loans have enough follow-up to measure delinquency? | [Vintage and roll rates](vintages) | Simulated monthly snapshots |
| Can a payment balance while still needing review? | [Payment reconciliation](reconciliation) | Simulated ledger and bank files |

The original [application notebook](analysis.ipynb) and its data remain separate. An approval decision does not establish a repayment outcome.
