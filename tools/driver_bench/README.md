# driver bench: stock Linux drivers against a faulty Cleo

[Results](../../docs/09_driver_bench.md) · [Every run](runs.md) · [tools](../README.md)

- Unmodified Linux kernel drivers run in a virtual machine and talk to Cleo, which is simulated on the host. In each run Cleo misbehaves in one chosen way.
- OpenOCD does the same over JTAG and SWD, against the RTL simulation.
- Nothing here needs a chip or a board, and nothing here has met one.

## Requirements

- Linux on x86-64 with Docker. No root rights, no package to install, no change to the network of the host.
- KVM is optional. The script uses it only when your user can open `/dev/kvm`; otherwise QEMU emulates the CPU and everything takes several times longer.
- 2 GB of free memory; the script waits while less is available. The guest has 2 CPUs and 2 GB.
- About 3 GB of disk in `../driver-bench-cache`, next to the repository. `CLEO_BENCH_CACHE` names another folder.

## Run

```sh
tools/driver_bench/run.sh build        # once: the container
tools/driver_bench/run.sh fetch        # once: the guest image, checked against the signed sums
tools/driver_bench/run.sh provision    # once: compiler, I2C tools and kernel headers inside the guest
tools/driver_bench/run.sh all          # every row twice, then the tables
```

| Command | What it does |
|---|---|
| `run.sh vm lm75` | the rows of one driver; a bus (`i2c`, `spi`, `usb`) or a row (`lm75/nack-once`) works too |
| `run.sh openocd swd_wait` | one OpenOCD row; without a name, all |
| `run.sh repro` | findings 1 to 4 again without Cleo, at normal bus speed ([repro](repro/README.md)) |
| `run.sh report` | takes the results into [results.json](results.json) and writes the tables |
| `run.sh subset` | four faults, compared with the recorded results: the CI job |
| `clean.sh` | removes the container, its image and the cache folder |

- The whole matrix takes about 26 minutes for the guest and 10 minutes for OpenOCD on a laptop with 16 threads.
- `RUNS=1` runs each row once, `J=2` limits the RTL simulations at a time.
- `EDGES=1` also records the edges in the guest and compares them with those that reached the chip ([edges.py](edges.py)).
- Any mirror copy of the image that matches the locked SHA-256 works: put it into `dl/` of the cache folder, and `fetch` only checks it.
- Waveforms are in `out/waves/*.vcd` of the cache folder, one per run.
- Only one bench runs at a time; a second start is refused. `CLEO_BENCH_NAME` gives a second one its own container name; it then needs its own cache folder too.
- The RTL part holds the lock file `CLEO_LOCK` (default: `lock` in the cache folder). Give other heavy jobs of yours the same file, and they wait for each other.

## Files

| File | What it is |
|---|---|
| [Dockerfile](Dockerfile), [requirements.lock](requirements.lock) | the container: QEMU, OpenOCD, Icarus, PyPy, packages of one fixed day |
| [image.lock](image.lock), [fetch.sh](fetch.sh), [user-data](user-data) | the guest: name, SHA-256 and kernel; download and check; cloud-init with the packages of one fixed day |
| [bench.py](bench.py), [matrix.py](matrix.py) | start the guest; run the rows and record them |
| [rows.py](rows.py), [verdicts.py](verdicts.py), [report.py](report.py) | the faults; what they showed; the pages |
| [cleo_i2c.py](cleo_i2c.py), [cleo_spi.py](cleo_spi.py), [cleo_usb.py](cleo_usb.py), [wires.py](wires.py) | Cleo on the simulator, one file per bus, and the link to the guest |
| [fastiss.py](fastiss.py) | loads the unchanged simulator in a form that PyPy runs fast |
| [openocd_faults.py](openocd_faults.py), [openocd.sh](openocd.sh) | the JTAG and SWD rows |
| [edges.py](edges.py), [repro/](repro/README.md) | checks of our own harness: its edges; the findings without it |
| [guest/](guest) | our test harness inside the guest: two small kernel modules that create the buses, the bridge, one user operation |

The drivers under test, their kernel and the bus drivers come from the stock image. Only `guest/` and `repro/` are ours.
