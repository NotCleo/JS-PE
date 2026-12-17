#!/usr/bin/env python3
# make sigrok (docs/spec/sigrok_check.md): simulate the tests that record cases, decode their pads, write docs/SIGROK.md.
# usage: sigrok_run.py [-j N] [--decode-only] [module ...]
import argparse
import ast
import bisect
import glob
import json
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEST = os.path.join(ROOT, "test")
WORK = os.path.join(TEST, "sim_build", "sigrok")
RATE = 100_000_000                                    # 10 ns samples
REPORT = os.path.join(ROOT, "docs", "SIGROK.md")
# tests that reach the hook but record nothing by design
NO_CASE = {"test_spi.test_sc3_answer_window",           # negative test: MISO deliberately too late
           "test_i2c.test_it4_tgt_start_stop_anywhere",  # START / STOP mid-byte: no complete expected stream
           # wire formats without a sigrok decoder (NOT_COVERED)
           "test_spi_family.test_sf2_national_frame", "test_spi_family.test_sf2_national_device",
           "test_spi_family.test_sf3_ssi_both_ends", "test_spi_family.test_sf3_ssi_slave_full_duplex",
           "test_spi_family.test_sf8_dual", "test_spi_family.test_sf9_flash_dual_read",
           "test_extras.test_x3_dshot", "test_extras.test_x17_dshot300", "test_extras.test_x18_dshot150",
           "test_extras.test_x12_sent_tx", "test_extras.test_x13_sent_rx", "test_extras.test_x9_hcsr04",
           "test_extras.test_x6_ir_tx_rx", "test_extras.test_x20_ppm_decode_and_tachometer",
           "test_extras.test_x22_cec_arbitration_lost",  # checks only the loss status
           "test_f11.test_y4_hx711", "test_f11.test_y11_tm1637", "test_f11.test_y3_ssi_biss",
           "test_f11.test_y15_swim", "test_f11.test_y16_swim_hs", "test_f11.test_y18_j1850_vpw",
           "test_f11.test_y19_j1850_pwm"}
# root-caused failures: (test, label substring, root cause, explanation); anything else that fails fails the run
KNOWN = [
    ("test_spi.test_st4_st5_shared_bus", "mode 3", "bench model",
     "a noise pulse returns SCK to idle in the clock in which CS falls (2 times); sigrok counts that edge as bit 0, "
     "the chip does not. Moving the two edges 10 ns earlier makes both cases pass."),
    ("test_uart_family.test_uart_uf1_dmx", "packet", "decoder limit",
     "`dmx512` loses sync when a slot follows the two stop bits with no mark time (allowed by DMX512-A; the program "
     "sends none). It does the same on an ideal generated waveform, and decodes it once 1 sample of mark is added. "
     "The slot bytes of the same packets pass with `uart`."),
    ("test_uart_family.test_uart_uf2_modbus", "t1.5", "decoder limit",
     "the third response has a 25-bit gap inside the frame, which the receiver must reject (t1.5); `modbus` splits "
     "frames only at 28 bits (`framegap`) and reports its CRC as correct."),
    ("test_uart_family.test_uart_uf5_iso7816_lin", "with 2 error signals", "decoder limit",
     "T=0 error signal: the receiver pulls I/O low from 10.5 etu; `uart` has no such rule and reads the pulse as a "
     "start bit. The characters without an error signal pass."),
    ("test_uart_family.test_uart_uf7_gap_idle_majority", "spike", "decoder limit",
     "an 8-clk spike covers the middle of one data bit; the program votes over 3 samples and reads 0xFF (and flags "
     "it), `uart` samples once and reads 0xF7."),
    ("test_extras.test_x4_sk6812", "", "decoder limit",
     "SK6812 T1H 600 ns in a 1200 ns bit (measured on the pad; its nominal timing) is exactly 50 % duty; "
     "`rgb_led_ws281x` reads a 1 only above 50 %."),
    ("test_ws2812.test_w2_pauses", "pauses", "decoder limit",
     "host pauses of 10 and 100 us stretch one low time inside the frame (the LED latches at 280 us). "
     "`rgb_led_ws281x` takes the bit from high / period, so the stretched 1 reads 0, and it treats > 50 us as reset."),
    ("test_can_family.test_f4_listen_fd", "FD", "decoder limit",
     "one frame has a 2-bit ACK slot (allowed in CAN FD); `can` warns 'ACK delimiter must be a recessive bit'. "
     "Identifiers, lengths and all data bytes of the 4 frames are equal."),
    ("test_debug.test_dbg_r1_jtag_ctrl_to_tap", "", "decoder limit",
     "one walk goes Capture-DR, Exit1-DR, Pause-DR, Exit2-DR, Shift-DR; `jtag` counts a bit in that first Exit1-DR, "
     "where IEEE 1149.1 shifts none, and reports 5 bits for 4. The other 7 scans are equal."),
    ("test_ps2.test_ps2_r1_host_to_device", "byte 9 of 9", "decoder limit",
     "`ps2` prints a word only when a 12th falling clock edge arrives; a PS/2 frame has 11 and this is the last "
     "frame of the run."),
    ("test_trial_lpc.test_lpc_write_and_read", "", "decoder limit",
     "flexibility trial, row 13: `lpc` reads every cycle in the field order of a read with exactly one SYNC clock, and "
     "counts pin changes while LCLK is high as clocks. No waveform of an I/O write or of a read with wait states "
     "decodes, ideal ones included (docs/spec/programs/lpc_design.md). The trial counts this as a FAIL."),
    ("test_trial_lpc.test_lpc_error_and_no_device", "", "decoder limit",
     "the same; here `lpc` ends with an exception (negative shift count)."),
]
# families without a sigrok decoder (or without one for the wire format used)
NOT_COVERED = [
    ("TI SSI, National Microwire frame", "`spi` has no frame-sync or turnaround-bit mode"),
    ("dual SPI (3Bh and dual write)", "`spi` samples one data line"),
    ("PS/2 host-to-device frames", "`ps2` samples every bit on the falling clock edge; the host's bits are valid "
     "on the rising edge"),
    ("USB PRE packets", "PRE belongs to full-speed segments; on one, `usb_signalling` switches to reversed polarity"),
    ("USB keep-alive, reset, suspend and resume signalling", "only packets are compared"),
    ("SWIM", "`swim` in libsigrokdecode 0.5.3 raises AttributeError in start() before it reads any sample"),
    ("HX711, TM1637, SSI / BiSS-C encoder, J1850 VPW / PWM", "no decoder in libsigrokdecode 0.5.3 (`ssi32` is an "
     "unrelated SPI-based interface)"),
    ("SD card data blocks and R3 / R7 payload bytes", "only commands and R1 are compared"),
    ("DShot, SENT, HC-SR04, PPM / tachometer, Sony SIRC, IrDA SIR", "no decoder in libsigrokdecode 0.5.3"),
    ("Manchester, 10BASE-T link pulses, MII", "no decoder in libsigrokdecode 0.5.3"),
    ("IRIG-B, PSI5, SpaceWire, Ethernet ARP / UDP on MII (family 12)", "no decoder in libsigrokdecode 0.5.3"),
    ("quad SPI as a 4-bit bus", "`spi` samples one data line: each line is decoded on its own against its share of the "
     "data bytes"),
    ("test_bridge, test_concurrent, test_fault, test_manchester, test_measure, test_monitor, test_rnd, "
     "test_scenario, test (top level)", "not decoded: they add no protocol family to the table above"),
]


def modules(only):
    # module -> tests that reach sigrok_hook (directly or through helpers of the same module)
    out = {}
    for path in sorted(glob.glob(os.path.join(TEST, "test*.py"))):
        m = os.path.basename(path)[:-3]
        src = open(path).read()
        if "sigrok_hook" not in src or (only and m not in only):
            continue
        fn = {n.name: n for n in ast.walk(ast.parse(src)) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
        uses = {k: {x.id for x in ast.walk(v) if isinstance(x, ast.Name)}
                | {x.attr for x in ast.walk(v) if isinstance(x, ast.Attribute)} for k, v in fn.items()}
        hit = {k for k, u in uses.items() if "sg" in u}
        while True:
            more = {k for k, u in uses.items() if u & hit} - hit
            if not more:
                break
            hit |= more
        out[m] = sorted(k for k in hit if k.startswith("test_"))
    return out


def make(args, env=None, log=None):
    cmd = ["make", "-s", "-C", TEST, "SIM_BUILD=sim_build/sigrok/build", "JSPE_DEFINES=-DJSPE_SIGROK", "FST="] + args
    with open(log, "w") as f:
        return subprocess.call(cmd, env=dict(os.environ, PWD=TEST, **(env or {})), stdout=f, stderr=subprocess.STDOUT)


def simulate(item):
    m, tests = item
    base = os.path.join(WORK, m)
    for ext in (".vcd", ".jsonl", ".xml"):
        if os.path.exists(base + ext):
            os.remove(base + ext)
    env = dict(JSPE_SIGROK_OUT=base + ".jsonl", COCOTB_TEST_FILTER=r"'[.](%s)\b'" % "|".join(tests),      # quoted: make pastes it into sh
               COCOTB_RESULTS_FILE=base + ".xml", COCOTB_PLUSARGS="+vcd=" + base + ".vcd")
    make(["COCOTB_TEST_MODULES=" + m], env, base + ".log")
    ok = os.path.exists(base + ".xml") and not re.search(r"<(failure|error)\b", open(base + ".xml").read())
    return m, ok


def read_vcd(path):
    # signal name -> (times in ns, values as bit strings, msb first)
    ids, sig, t, scale = {}, {}, 0.0, 1e-3
    with open(path) as f:
        for line in f:
            if line.startswith("$timescale"):
                text = line + ("" if "$end" in line else next(f))
                n, unit = re.search(r"(\d+)\s*(ps|ns|us)", text).groups()
                scale = int(n) * {"ps": 1e-3, "ns": 1.0, "us": 1e3}[unit]
            elif line.startswith("$var"):
                p = line.split()
                ids[p[3]] = p[4]
                sig[p[4]] = ([], [], int(p[2]))
            elif line[0] == "#":
                t = int(line[1:]) * scale
            elif line[0] in "bB":
                v, i = line[1:].split()
                times, vals, width = sig[ids[i]]
                times.append(t)
                vals.append(v.rjust(width, "0" if v[0] == "1" else v[0]))
    return sig


def bit_at(sig, name, n, t):
    times, vals, _ = sig[name]
    i = bisect.bisect_right(times, t) - 1
    return "x" if i < 0 else vals[i][-1 - n]


def pad_changes(sig, pad):
    # (times, levels) of one pad: uo<n> / ui<n> / uio<n> (resolved: uio_oe ? uio_out : uio_in)
    kind, n = re.match(r"(uio|uo|ui)(\d)$", pad).groups()
    n = int(n)
    names = {"uo": ["uo_out"], "ui": ["ui_in"], "uio": ["uio_oe", "uio_out", "uio_in"]}[kind]
    ts, lv = [], []
    for t in sorted(set(x for name in names for x in sig[name][0])):
        if kind == "uio":
            v = bit_at(sig, "uio_out" if bit_at(sig, "uio_oe", n, t) == "1" else "uio_in", n, t)
        else:
            v = bit_at(sig, names[0], n, t)
        if not lv or v != lv[-1]:
            ts.append(t)
            lv.append(v)
    return ts, lv


def samples(changes, t0, t1, step):
    # one byte string per channel, 1 bit per byte
    n = int((t1 - t0) // step)
    out = []
    for ts, lv in changes:
        buf = bytearray(n)
        i = bisect.bisect_right(ts, t0 + step / 2) - 1
        k = 0
        while k < n:
            nxt = ts[i + 1] if i + 1 < len(ts) else float("inf")
            e = n if nxt == float("inf") else min(n, max(k, int((nxt - t0 - step / 2) // step) + 1))
            if e > k:
                if i < 0 or lv[i] not in "01":
                    raise ValueError("pad undefined at %.0f ns" % (t0 + k * step))
                if lv[i] == "1":
                    buf[k:e] = b"\x01" * (e - k)
            k = e
            i += 1
        out.append(buf)
    return out


def hexval(line):
    return int(line.split()[-1], 16)


def p_i2c(lines):
    out, byte = [], None
    for x in lines:
        t = x.split(": ", 1)[1]
        if t.startswith("Start"):
            out.append("S")
        elif t == "Stop":
            out.append("P")
        elif t.startswith(("Address", "Data")):
            byte = hexval(t)
        elif t in ("ACK", "NACK"):
            out.append([byte, int(t == "NACK")])
        elif t not in ("Read", "Write"):
            raise ValueError("i2c annotation " + t)
    return out


def texts(lines):
    return [x.split(": ", 1)[1] for x in lines]


def p_dmx(lines):
    return [int(t.split(" /")[0]) if " / " in t else t for t in texts(lines)]


def p_lin(lines):
    out = []
    for t in texts(lines):
        if t.startswith("ID:"):
            out.append("id %02X %s" % (int(t.split()[1], 16), t.split("(")[1].rstrip(")")))
        elif t.startswith("Data:"):
            out.append(hexval(t))
        elif t.startswith("Checksum:"):
            out.append("sum %02X" % hexval(t))
        elif t != "Sync":
            out.append(t)
    return out


def p_modbus(lines):
    # slave id, function code and CRC verdict of every frame; the bytes themselves are the UART cases
    out = []
    for t in texts(lines):
        if t.startswith("Slave ID"):
            out.append("id %s" % t.split()[-1])
        elif t.startswith("Function"):
            out.append("fn %s" % t.split()[1].rstrip(":"))
        elif t.startswith("CRC"):
            out.append("crc ok" if t == "CRC correct" else "crc bad")
    return out


def p_midi(lines):
    out = []
    for t in texts(lines):
        m = re.match(r"Channel (\d+): note (on|off) \(note = (\d+).*velocity = (\d+)\)", t)
        out.append("ch%s note %s %s %s" % m.groups() if m else t)
    return out


def p_eeprom(lines):
    # "<operation> (addr=1E, 3 bytes): 11 22 33" -> "<operation> 1E: 11 22 33"
    out = []
    for t in texts(lines):
        m = re.match(r"(.+?) \((?:addr=([0-9A-F]+), )?(\d+) bytes?\): (.*)", t)
        out.append("%s %s: %s" % (m.group(1), m.group(2) or "-", m.group(4)) if m else t)
    return out


def p_flash(lines):
    # the per-operation summary lines (data included); the step-by-step ones are dropped
    skip = ("Command:", "Address:", "Data (", "Status register", "Read identification (RDID):")
    return [t for t in texts(lines) if not t.startswith(skip)]


def p_ow(lines):
    # link layer: "reset", then the bytes, LSB first
    out, bits = [], []
    for t in texts(lines):
        if t.startswith("Bit: "):
            bits.append(int(t[5:]))
            if len(bits) == 8:
                out.append(sum(b << i for i, b in enumerate(bits)))
                bits = []
        elif t.startswith("Reset"):
            out, bits = out + ["reset"], []
        elif t.startswith("Presence"):
            out.append("presence " + t.split()[-1])
    return out


def p_can(lines):
    out = []
    for t in texts(lines):
        v = re.match(r"(Identifier|Extended Identifier|Full Identifier|Data length code|Data byte \d+): (\w+)", t)
        if not v:
            out.append(t)                              # a warning
        elif v.group(1) == "Identifier":
            out.append("id %d" % int(v.group(2)))
        elif v.group(1) == "Full Identifier":
            out[-1] = "id x%d" % int(v.group(2))       # replaces the base identifier
        elif v.group(1) == "Data length code":
            n = int(v.group(2))
            out.append("len %d" % (n if n <= 8 else (12, 16, 20, 24, 32, 48, 64)[n - 9]))
        elif v.group(1).startswith("Data byte"):
            out.append(int(v.group(2), 16))
    return out


PARSE = {
    "can": p_can,
    "ow": p_ow,
    "bits": lambda lines: [int(t) for t in texts(lines)],
    "levels": lambda lines: sorted({round(float(t.rstrip("%")) * 2) / 2 for t in texts(lines)}),
    "last": lambda lines: texts(lines)[-1:],
    "flash": p_flash,
    "eeprom": p_eeprom,
    "i2cb": lambda lines: [x for x in p_i2c(lines) if isinstance(x, list)],
    "i2cd": lambda lines: [x[0] for x in p_i2c(lines) if isinstance(x, list)],
    "midi": p_midi,
    "dmx": p_dmx,
    "lin": p_lin,
    "modbus": p_modbus,
    "i2c": p_i2c,
    "hex": lambda lines: [hexval(x) for x in lines],
    "text": lambda lines: [x.split(": ", 1)[1] for x in lines],
}


def decode(case, sig, path):
    pads = []

    def chan(m):
        if m.group(1) not in pads:
            pads.append(m.group(1))
        return str(pads.index(m.group(1)))

    pd = re.sub(r"@(\w+)", chan, case["pd"])
    step = 10 * case["div"]
    cols = samples([pad_changes(sig, p) for p in pads], case["t0"], case["t1"], step)
    cols = [c + c[-1:] * int(case["tail"] // step) for c in cols]
    unit = (len(pads) + 7) // 8
    data = bytearray(len(cols[0]) * unit)
    for b in range(unit):
        acc = 0
        for k, c in enumerate(cols[8 * b:8 * b + 8]):
            acc |= int.from_bytes(c, "little") << k
        data[b::unit] = acc.to_bytes(len(cols[0]), "little")
    with open(path, "wb") as f:
        f.write(data)
    cmd = ["sigrok-cli", "-I", "binary:numchannels=%d:samplerate=%d" % (len(pads), RATE // case["div"] // case["scale"]), "-i", path,
           "-P", pd, "-A", case["ann"]]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    os.remove(path)
    if r.returncode or "Traceback" in r.stderr:
        raise RuntimeError("sigrok-cli: " + (r.stderr.strip().splitlines() or ["exit %d" % r.returncode])[-1])
    return PARSE[case["parse"]](r.stdout.splitlines())


def known(c):
    return next((k for k in KNOWN if k[0] == c["test"] and k[1] in c["label"]), None)


def report(res):
    head = subprocess.check_output(["sigrok-cli", "--version"], text=True).split("\n")[0]
    rows = {}
    for c in res:
        dec = " + ".join(x.split(":")[0] for x in c["pd"].split(","))
        rows.setdefault((c["family"], dec), []).append(c)
    out = ["# sigrok cross-check", "",
           "Generated by `make sigrok` (%s); method: [sigrok_check.md](spec/sigrok_check.md). A case is one decode of one "
           "line of one test, compared item by item with the data that test asserts." % head, "",
           "%d cases, %d pass, %d fail." % (len(res), sum(not c["err"] for c in res), sum(bool(c["err"]) for c in res)),
           "", "| family | decoder | cases | pass | fail | tests | notes |", "|---|---|---|---|---|---|---|"]
    for (fam, dec), cs in sorted(rows.items()):
        bad = [c for c in cs if c["err"]]
        causes = sorted({"%d: see F%d" % (sum(known(c) is k for c in bad), i + 1)
                         for i, k in enumerate(KNOWN) for c in bad if known(c) is k})
        out.append("| %s | %s | %d | %d | %d | %s | %s |" % (
            fam, dec, len(cs), len(cs) - len(bad), len(bad),
            ", ".join(sorted({c["test"].split(".test_")[1] for c in cs})), "; ".join(causes)))
    out += ["", "## Failures and their root causes", ""]
    for i, k in enumerate(KNOWN):
        out.append("- F%d (%s), `%s`: %s" % (i + 1, k[2], k[0], k[3]))
    if NOT_COVERED:
        out += ["", "## Not covered", "", "| family | why |", "|---|---|"] + ["| %s | %s |" % x for x in NOT_COVERED]
    with open(REPORT, "w") as f:
        f.write("\n".join(out) + "\n")


def diff(got, exp, contains=False):
    if got == exp or contains and any(got[i:i + len(exp)] == exp for i in range(len(got) - len(exp) + 1)):
        return ""
    k = next((i for i, (a, b) in enumerate(zip(got, exp)) if a != b), min(len(got), len(exp)))
    return "decoded %d items, expected %d; first difference at %d: %s vs %s" % (
        len(got), len(exp), k, got[k:k + 4], exp[k:k + 4])


def check(m):
    base = os.path.join(WORK, m)
    if not os.path.exists(base + ".jsonl"):
        return []
    cases = [json.loads(x) for x in open(base + ".jsonl")]
    sig = read_vcd(base + ".vcd")
    out = []
    for i, c in enumerate(cases):
        try:
            err = diff(decode(c, sig, "%s.%d.bin" % (base, i)), json.loads(json.dumps(c["expected"])), c["contains"])
        except Exception as e:                        # a broken case is a failed case, not a lost run
            err = "%s: %s" % (type(e).__name__, e)
        out.append(dict(c, err=err))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-j", type=int, default=8)
    ap.add_argument("--decode-only", action="store_true", help="reuse the VCDs of the last run")
    ap.add_argument("module", nargs="*")
    a = ap.parse_args()
    if not shutil.which("sigrok-cli"):
        sys.exit("sigrok-cli not found: sudo apt-get install sigrok-cli")
    mods = modules(a.module)
    os.makedirs(WORK, exist_ok=True)
    broken = []
    if not a.decode_only:
        shutil.rmtree(os.path.join(WORK, "build"), ignore_errors=True)
        if make(["sim_build/sigrok/build/sim.vvp"], log=os.path.join(WORK, "compile.log")):
            sys.exit("compile failed: test/sim_build/sigrok/compile.log")
        with ThreadPoolExecutor(min(a.j, 12)) as ex:
            broken = [m for m, ok in ex.map(simulate, mods.items()) if not ok]
    with ThreadPoolExecutor(min(a.j, 12)) as ex:
        res = [c for r in ex.map(check, mods) for c in r]
    seen = {c["test"] for c in res} | NO_CASE
    missing = [m + "." + t for m, ts in mods.items() for t in ts if m + "." + t not in seen]
    for c in res:
        if c["err"] and not known(c):
            print("FAIL %s %s %s: %s" % (c["family"], c["test"], c["label"], c["err"]))
    for m in broken:
        print("SIM FAILED %s: test/sim_build/sigrok/%s.log" % (m, m))
    for t in missing:
        print("NO CASE RECORDED %s" % t)
    bad = [c for c in res if c["err"]]
    new = sum(not known(c) for c in bad)
    print("sigrok: %d cases, %d passed, %d failed (%d unexplained), %d tests" % (
        len(res), len(res) - len(bad), len(bad), new, len({c["test"] for c in res})))
    if res and not a.module and not broken and not missing and not new:
        report(res)
    sys.exit(1 if new or broken or missing or not res else 0)


if __name__ == "__main__":
    main()
