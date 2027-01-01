# scripts/fit.py (which programs fit together) and scripts/budgets.py (the tables of docs/12_budgets.md)
import csv
import os
import shutil
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import budgets  # noqa: E402
import fit  # noqa: E402

BUS = ["uio%d" % i for i in range(8)] + ["ui0"]


def go(names, defs=None, **kw):
    return fit.fit([fit.find(n) for n in names.split()], defs, **kw)


def kinds(bad):
    return {k for k, _ in bad}


@pytest.mark.parametrize("names,defs,kw", [
    ("uart_tx uart_rx", {}, {}),
    ("uart_tx uart_rx spi_ctrl i2c_ctrl", {}, {}),
    ("can uart_tx uart_rx", {}, {}),
    ("can2b uart_tx uart_rx", {"can2b.s:SLOTS": "0"}, {}),
    ("i2c_ctrl i2c_mon", {}, {"wired": BUS}),                       # a monitor on purpose
    ("spi_ctrl spi_tgt spi_mon", {}, {"wired": BUS}),
    ("spi_hd qspi_smp", {}, {}),                                    # written for each other: same flags and pads
    ("usb_sniff uart_tx", {}, {}),                                  # 48 MHz and two slots each
    ("i2s", {"DUPLEX": "1"}, {"slots": 0x44}),
    ("i2c_regs spi_mwt", {}, {}),                                   # both data regions start at the same end
    ("uart_tx uart_rx", {}, {"clk": 40000000}),
])
def test_fits(names, defs, kw):
    us, bad = go(names, defs, **kw)
    assert not bad
    img = fit.whole(us)
    used = [e for u in us for e in u.engines]
    assert len(used) == len(set(used)) and set(img.engines) == set(used)
    assert len(img.words) == sum(len(u.words) for u in us)
    assert all(d["bound"] <= d["n"] for d in img.deadlines)
    assert img.slots() == us[0].map


@pytest.mark.parametrize("names,defs,kw,kind,text", [
    ("uart_tx uart_rx spi_ctrl i2c_ctrl nec", {}, {}, "engines", "5 engines needed"),
    ("spi_ctrl sd_spi", {}, {}, "pads", "uio0, uio1, uio3: spi_ctrl.s and sd_spi.s both drive"),
    ("i2c_ctrl i2c_mon", {}, {}, "wiring", "--wired uio5,uio6"),
    ("i2c_eeprom spi_flash", {}, {}, "words", "699 words needed"),
    ("eth_tx uart_tx", {}, {}, "words", "FBUF_N"),
    ("usb_ls uart_tx", {}, {}, "slots", "no memory slot in the map 0,1,0,1 that usb_ls.s sets"),
    ("can2b nec", {}, {}, "slots", "Option: -D can2b.s:SLOTS=0"),
    ("uart_tx uart_rx nec", {}, {"slots": 0x44}, "slots", "no memory slot in the map 0,1,0,1"),
    ("usb_ls", {"SLOTS": "0"}, {}, "slots", "written for the slot map 0,1,0,1"),       # it still needs its map
    ("mii_tx", {}, {"slots": 0xE4}, "deadline", ".deadline"),
    ("usb_ls can", {}, {}, "clock", "48 MHz"),
    ("uart_tx", {}, {"clk": 1000000}, "clock", "uart_tx.s at 1 MHz"),
    ("crc32 i2c_pec", {}, {}, "CRC unit", "one CRC unit"),
    ("irda_rx j1850_pwm", {}, {}, "flags", "signal flag 7"),
    ("eth_tx spw_tx", {"FBUF_N": "100"}, {}, "feeder", "memory feeder"),
    ("uart_tx irda_tx", {}, {"fixed": True}, "engines", "E0"),
])
def test_does_not_fit(names, defs, kw, kind, text):
    us, bad = go(names, defs, **kw)
    assert us is None
    assert any(k == kind and text in t for k, t in bad), bad


def test_own_program(tmp_path):
    # a path instead of a name; one more instruction than the deadline allows
    src = ".engine 2\n.pad uo1, p0\n.entry a\n.code\n.org 300\na: @tick : p0 <- 1\n.deadline 9\n%s@tick : p0 <- 0\njmp a\n"
    good, late = tmp_path / "good.s", tmp_path / "late.s"
    good.write_text(src % "nop\n")
    late.write_text(src % ("nop\n" * 6))
    assert not go("%s uart_tx" % good)[1]
    assert "deadline" in kinds(go("%s uart_tx" % late)[1])


def test_tested_images_fit():
    # images with several programs that the scenarios have run: the checker must not refuse them, as written and after moving
    n = 0
    for r in csv.DictReader(open(os.path.join(ROOT, "docs", "scenarios", "scenarios.csv"))):
        files = r["program"].split()
        if len(files) < 2 or len(set(files)) < len(files) or "pads:" in r["options"]:
            continue
        defs = fit.scn_load.options(r)
        for fixed in (True, False):
            us, bad = go(r["program"], defs, wired=fit_pads(), fixed=fixed)
            assert not bad, (r["id"], bad)
            fit.whole(us)
        n += 1
    assert n >= 20


def fit_pads():
    return ["ui%d" % i for i in range(8)] + ["uio%d" % i for i in range(8)]


def test_pads_and_flags_of_known_programs():
    u = {n: fit.use(fit.find(n), {}) for n in ("spi_ctrl", "i2c_tgt", "freq", "spi_tgt", "uart_mon", "irda_rx", "swd_dp")}
    assert (set(u["spi_ctrl"].out), u["spi_ctrl"].inp - set(u["spi_ctrl"].out)) == ({"uio0", "uio1", "uio3"}, {"uio2"})
    assert u["i2c_tgt"].out == {"uio5": True, "uio6": True}
    assert (u["freq"].out, u["freq"].inp) == ({}, {"ui0"})
    assert u["spi_tgt"].inp - set(u["spi_tgt"].out) == {"uio0", "uio1", "uio3"}
    assert u["uart_mon"].inp == {"ui6", "ui7"}
    assert u["irda_rx"].sets == {7}
    assert u["swd_dp"].inp - set(u["swd_dp"].out) == {"uio3"}


def test_command_line():
    def cmd(*a):
        r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "fit.py"), *a], capture_output=True, text=True)
        return r.returncode, r.stdout
    assert cmd("uart_tx", "uart_rx.s")[0] == 0
    rc, out = cmd("spi_ctrl", "sd_spi")
    assert rc == 1 and out.startswith("DOES NOT FIT")
    for bad in ([], ["nosuch"], ["uart_tx", "--slots", "0,1"], ["uart_tx", "uart_tx"], ["uart_tx", "-D", "NOSUCH=1"], ["uart_tx", "--clk"]):
        assert cmd(*bad)[0] == 2


def test_stale_table_is_found(tmp_path, monkeypatch, capsys):
    # the pairs come from the committed file here: working them out again is the job of `budgets.py --check` in CI
    its = budgets.items()
    letter = {v: k for k, v in fit.KINDS.items()}
    rows = list(csv.reader(open(os.path.join(ROOT, budgets.CSV))))
    assert rows[0][1:] == [budgets.name(x) for x in its]
    ps = {(i, j): "same" if its[i][0] == its[j][0] else letter.get(rows[i + 1][j + 1])
          for i in range(len(its)) for j in range(len(its)) if i != j}
    for (i, j), k in ps.items():
        assert ps[j, i] == k
    monkeypatch.setattr(budgets, "pairs", lambda jobs: ps)
    assert budgets.main(["--check"]) == 0
    doc = tmp_path / "12_budgets.md"
    shutil.copy(os.path.join(ROOT, budgets.DOC), doc)
    monkeypatch.setattr(budgets, "DOC", str(doc))
    t = doc.read_text(encoding="utf-8")
    assert "| `uart_tx` | 1 | uo0 | 8 |" in t
    doc.write_text(t.replace("| `uart_tx` | 1 | uo0 | 8 |", "| `uart_tx` | 1 | uo0 | 9 |"), encoding="utf-8")
    assert budgets.main(["--check"]) == 1
    assert "stale" in capsys.readouterr().out


def test_pairs_agree_with_the_file():
    # a few pairs of every letter, worked out again
    rows = list(csv.reader(open(os.path.join(ROOT, budgets.CSV))))
    its = budgets.items()
    seen = {}
    for i in range(len(its)):
        for j in range(i + 1, len(its)):
            seen.setdefault(rows[i + 1][j + 1], []).append((i, j))
    assert {".", "e", "s", "c", "m", "l", "f", "g", "p", "w"} <= set(seen)
    for c, ps in seen.items():
        for i, j in ps[:: max(1, len(ps) // 4)][:4]:
            k = budgets.kind(its[i], its[j])
            assert ("-" if k == "same" else fit.KINDS[k] if k else ".") == c, (its[i], its[j], k, c)
