# SPDX-License-Identifier: Apache-2.0
# The simulation runs what the board runs: the same player ROMs (every text, count and wait of every demo) and the same host
# parameters. A shorter text in the simulation once hid a full queue that stopped D3 on the board.
# usage: test_same.py
import os
import re
import shlex
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run                                                       # noqa: E402

F = os.path.join(run.R, "fpga")
# what may differ, and in which module: nothing of it reaches the ROM programs
MAY = {"cleo_fpga_clkin": {"RST_CYC"}, "cleo_fpga_panel": {"SIM", "UART_DIV", "HOLD_CYC"}}


def read(*p):
    return open(os.path.join(F, *p)).read()


def roms(d):
    return {n: open(os.path.join(d, n)).read() for n in ("rom_a.mem", "rom_b.mem", "font.mem")}


def board_roms(d):
    # the command of the Vivado project, as it stands there
    m = re.search(r"\$cleo_root/fpga/tools/gen_rom\.py (.*?)\]$", read("vivado", "create_project.tcl"), re.M)
    args = [d if x == "$cleo_src/mem" else x for x in shlex.split(m[1])]
    r = run.sh([sys.executable, os.path.join(F, "tools", "gen_rom.py")] + args)
    assert r.returncode == 0, r.stderr
    return roms(d)


def params(text):
    # instance -> module, parameters
    return {m[3]: (m[1], dict(re.findall(r"\.(\w+)\(([^)]*)\)", m[2] or "")))
            for m in re.finditer(r"^  (\w+) (?:#\((.*)\) )?(\w+)\n       \(", text, re.M)}


def differences(board, sim):
    bad = []
    for n, (mod, p) in params(board).items():
        q = params(sim)[n][1]
        bad += ["%s: %s is %s on the board, %s in the simulation" % (n, k, p.get(k), q.get(k))
                for k in sorted(set(p) | set(q)) if p.get(k) != q.get(k) and k not in MAY.get(mod, ())]
    return bad


def main():
    bad = []
    with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
        board = board_roms(a)
        r = run.rom(b)
        assert r.returncode == 0, r.stderr
        bad += ["%s differs" % n for n, x in roms(b).items() if x != board[n]]
        # a shorter text must be found
        run.demos.LAST_WORDS -= 1
        import gen_rom
        gen_rom.main(b)
        if roms(b)["rom_a.mem"] == board["rom_a.mem"]:
            bad.append("a planted shorter text was not found")
    net = read("sim", "bd_netlist.v")
    bad += differences(net, run.netlist("sim"))
    if not differences(net, run.netlist("sim").replace(".MS_US(1000)", ".MS_US(50)", 1)):
        bad.append("a planted shorter millisecond was not found")
    bad += ["%s asks whether it is a simulation" % n for n in ("player", "host", "rec", "parts", "queues", "hostlink", "peer")
            if re.search(r"\bSIM\b", read("rtl", "cleo_fpga_%s.v" % n))]
    if re.search(r"^\s*(defparam|force [^;]*(u_play|host_[ab]\.[a-z]))", read("sim", "tb_board.v"), re.M):
        bad.append("tb_board.v changes the hosts")
    for x in bad:
        print("FAIL " + x)
    if not bad:
        print("PASS the simulation has the texts, lengths and host parameters of the board")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
