# benchmarks/expected

Expected values for the runs that are still outstanding, for Granite 3.3 2B on servers 3 and 4, and a capture
of memory and tensor access on the connector path.

**This folder contains analytical estimates, not measurements of the testbed.** The reference profile is a real measurement on a development VM, not a testbed server. Keep estimated transport values separate from records under `benchmarks/results/`; the thesis run mapping is documented in [`thesis/RESULTS-PROVENANCE.md`](../../thesis/RESULTS-PROVENANCE.md).

| File | What it does |
|---|---|
| `EXPECTED.md` | The report: exact sizes and counts, memory, tensor access per layer, and modeled times with their ranges. Written by `expected.py` |
| `expected.py` | Computes the report. Reads the constants of the blob channel and of the codec out of the code, so it follows the repository |
| `sim.py` | The discrete-event model of one transfer: forward pass, sender thread, link, receiver thread, engine on the decode side |
| `calibrate.py` | Times the copy steps of the path on the machine it runs on and writes `profiles/<name>.measured.json` |
| `kv_trace.py` | Runs the real path (the code of `middleware/vllm_plugin/loopback.py`) and records every access to a tensor or buffer, with the memory of the process and of the GPU |
| `profiles/reference.measured.json` | The host steps on the machine that computed the first report. The assumptions for servers 3 and 4 are this profile times a factor |
| `expected.json` | The numbers of the report, with every assumption |

## On the servers

```bash
# 1. the copy steps of each server (two minutes each); --dtype float16 because the V100 has no bfloat16 tensor cores
python -m benchmarks.expected.calibrate --name server4 --device cuda:0 --dtype float16 --link-gbps 100
python -m benchmarks.expected.calibrate --name server3 --device cuda:0 --dtype float16 --link-gbps 100

# 2. the transfer path between the two, with the trace (decode side first; no serving engine needed)
python -m benchmarks.expected.kv_trace --role consumer --transport fabric --provider verbs --device cuda:0 --dtype float16
python -m benchmarks.expected.kv_trace --role producer --peer <address on the 100 GbE link> \
    --transport fabric --provider verbs --device cuda:0 --dtype float16

# 3. the report again, now with the measured profiles in profiles/
python -m benchmarks.expected.expected
```

`calibrate.py` and `kv_trace.py` need numpy, and torch with CUDA for a GPU device. `expected.py` needs numpy.

## What was checked, and what was not

The three scripts were run on a virtual machine with two cores and no GPU: `kv_trace.py` with numpy caches and
with torch tensors on the processor, over the TCP channel and over the libfabric pool with the TCP provider, and
both sides held the same bytes in every run. The counts of the model (blobs, chunks, writes) agree with the
trace. The push time of the model was below the traced one by a factor of 1.3 to 1.4, and single steps by up to
a factor of 2, on that machine, where four threads share two cores (the table in section 3 of `EXPECTED.md`).

The branches for a GPU device (`--device cuda:0`) have not been run, because that machine has no GPU. The model
has not been compared with a run on servers 3 and 4. That comparison is what steps 1 to 3 above are for.
