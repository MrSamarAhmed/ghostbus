# Recovery workflow tasks

- [x] 1. Persist isolated previews and the expiring approval queue.
  - Requirement FLOW-01
- [x] 2. Bind approval and execute under an SQLite writer transaction.
  - Requirement FLOW-02
- [x] 3. Read verification telemetry through a separate Modbus exchange.
  - Requirement FLOW-03

- [ ] Review these acceptance criteria and exercise the relevant verification task in a genuine Kiro session.

- [ ] 4. In Kiro, implement the reconciliation evidence view for FLOW-04 and FLOW-05. Reuse the incident's recorded audit evidence and existing operator session authorization.
- [ ] 5. In the same Kiro session, add and run a focused test that demonstrates timeout evidence, missing readback, and incident isolation. Save the outcome for the submission write-up.
