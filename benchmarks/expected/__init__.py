"""Expected values for the outstanding runs, and the capture of memory and tensor access.

  kv_trace.py   runs the connector's real data path with a model-shaped cache and records every
                access to a tensor or buffer, with the memory of the process and of the GPU
  calibrate.py  times the copy primitives of that path on the machine it runs on
  expected.py   computes the expected values from the model geometry, the constants of the code
                and a hardware profile, and writes EXPECTED.md

Nothing in this folder is a measurement of the testbed. A value from here is a prediction, and it
does not go into a results table of the thesis.
"""
