# Safety model

| Rule | Enforcement and evidence |
| --- | --- |
| TEMP_RESET_001 | Above 90 °C, block RESET and record measured temperature and limit. At exactly 90 °C, RESET still requires authorization. |
| APPROVAL_001 | A normal action needs one operator decision in the 120-second proposal window. The binding includes action, operation ID, machine version and policy version. |
| STATE_VERSION_001 | Version mismatch blocks proposals or marks approvals stale. Every state-changing simulator event advances its version. |
| SENSOR_FRESHNESS_001 | Normal commands require valid telemetry within two virtual ticks. Unknown commands fail closed. |
| IDEMPOTENCY_001 | An operation ID belongs to a single action within an incident. Repeated execution after commitment returns the stored result. SQLite serializes concurrent writes. |
| MACHINE_FAULT_001 | The model rejects incompatible normal commands. Cooling requires a thermal alarm and a running pump. An emergency-stopped pump remains stopped for the session. |
| VERIFICATION_001 | A separate protocol read measures the outcome. Cooling requires ≤78 °C, clear alarm, running motor, 1,350–1,550 rpm, 3.8–4.5 bar and vibration ≤2.5 mm/s. |
| EMERGENCY_STOP_001 | The operator alone can request stop without the normal approval queue. Execution still revalidates the snapshot, audits the write and independently checks motor state and speed. |

A missing acknowledgement after a write records OUTCOME_UNKNOWN. The operation is single-use and stays terminal even if later simulator telemetry becomes available. A new incident can be started from the console. These thresholds and transition rules describe the demonstration model.
