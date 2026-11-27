# Modbus TCP register map

Unit ID 1, zero-based addresses, unsigned 16-bit network order. Function 03 reads contiguous holding registers. The MBAP header carries transaction ID, protocol ID 0, length, and unit ID. [Modbus TCP Implementation Guide](https://www.modbus.org/file/secure/messagingimplementationguide.pdf)

| Registers | Signal | Representation |
| --- | --- | --- |
| 0 | Temperature | °C × 10, integer °C in the model |
| 1 | Pressure | bar × 10 |
| 2 | Vibration | mm/s × 10 |
| 3 | Motor speed | rpm |
| 4 | Motor state | 0 stopped, 1 running |
| 5 | Cooling | 0 inactive, 1 active |
| 6 | Alarm | 0 clear, 1 high temperature, 2 critical temperature, 3 pump fault |
| 7–8 | State version | High word, then low word |
| 9 | Time | Virtual tick |
| 10 | Freshness | Age in virtual ticks |
| 11 | Fault | 0 none, 1 overheating, 2 stale, 3 timeout, 4 verification, 5 modeled reset fault |
| 12 | State | 0 normal, 1 warning, 2 critical, 3 cooling, 4 stopped, 5 faulted, 6 recovered |
| 13 | Command status | 0 initial, 1 last command applied |
| 14 | Operation sequence | Increments once per applied command |
| 100–108 | Guarded command | Function 16. Command code followed by the eight words of an internal, single-use permit. |

The application uses an ephemeral private TCP listener per observation or execution. The only configured commands are RESET, COOL_DOWN, and EMERGENCY_STOP. The server accepts a valid write only for the command bound to that listener by the executor. PyModbus is used independently in the interoperability test.
