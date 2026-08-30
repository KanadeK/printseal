# Repairing a finding

PrintSeal is read-only. Repair the source or policy, then audit again.

1. Open the reported source line in the original G-code.
2. For `OUT_OF_BOUNDS`, `FEED_LIMIT`, or temperature findings, correct the generating profile or remove the offending line; do not hand-edit a production job without review.
3. For `NOT_HOMED`, confirm that the start sequence homes the verified machine before motion.
4. For `COLD_EXTRUSION`, set a suitable hotend target before positive extrusion and verify the target for the material.
5. For `SAFETY_BYPASS` or `PERSISTENT_CONFIG`, remove the command from an untrusted file and configure the printer separately.
6. For `UNKNOWN_COMMAND`, identify the firmware macro. Allow it only after reviewing its behavior and documenting why it is safe for the named machine.
7. Rerun the same command and retain the report with the job review.

An empty report means “no rule fired under this policy,” not “the physical print is guaranteed safe.”
