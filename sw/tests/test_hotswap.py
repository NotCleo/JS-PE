# Hot-swap demo on the simulator (docs/11_demo_hotswap.md). The sequence and the partners are in hotswap.py; the same on the
# RTL: test/test_hotswap.py.
import multiprocessing

import pytest

import hotswap as H
from jspe_asm import AsmError


@pytest.fixture(scope="module")
def files(tmp_path_factory):
    return H.write_images(str(tmp_path_factory.mktemp("hotswap")))


@pytest.mark.parametrize("names", H.TOGETHER, ids="-".join)
def test_programs_that_run_together_fit(names):
    # the assembler refuses an engine, a pad or a word that two programs want
    both = H.image(*names)
    assert both.slotmap is None and len(both.engines) == 3
    assert both.words == {a: w for n in names for a, w in H.image(n).words.items()}
    assert max(both.words) < H.REGS_AT


def test_programs_that_replace_each_other_do_not_fit():
    with pytest.raises(AsmError, match="already used"):
        H.assemble(*[[H.os.path.join(H.PROG, "%s.s" % H.PROGS[n][0]) for n in ("spi", "joybus")],
                     {"%s.s:ORG" % H.PROGS[n][0]: "8" for n in ("spi", "joybus")} | {"joybus_dev.s:ENG": "1"}])


def test_stop_start_remove_reload(files):
    # the other engine sees none of it: same pads as with the first one left alone
    def run(rig, step, touch):
        k = H.link(rig, step)
        c = rig.c
        k.load(files["uart"], run=False)
        step(8)
        assert not c.eng[0].run and c.uo & 1                              # loaded, idle level on its pad, not running
        rig.coming[1] = "joybus"
        k.load(files["joybus"], keep=True)
        k.sent()
        end = rig.c.cycle + 90000
        if touch:
            k.start(0)
            k.send(0, b"ab")
            k.sent()
            step(3 * H.CHAR // 2)                                         # in the middle of the second character
            k.stop(0)
            k.sent()
            step(8)
            lv, pc = c.uo & 1, c.eng[0].PC
            step(5000)
            assert (c.uo & 1, c.eng[0].PC, c.eng[0].run) == (lv, pc, 0)   # everything stands still
            k.start(0)
            step(2 * H.CHAR)
            k.remove(0)
            k.sent()
            step(8)
            assert c.uo & 1 and not c.eng[0].run and k.loaded == 2        # gone, its line still idle
            rig.coming[0], rig.text = "uart", bytearray(b"again")
            k.load(files["uart"], keep=True)
            k.send(0, b"again")
            step(6 * H.CHAR)
            assert rig.on["uart"].tally() == (5, 0)
        step(end - c.cycle)
        rig.close("joybus")
        assert k.notes == [] and rig.on["joybus"].tally()[0] >= 6 and rig.on["joybus"].tally()[1] == 0
        return rig
    H.REPORTS, saved = [[0, 0, 0, 0]], H.REPORTS                           # no report sent: the pad answers zeros
    try:
        assert H.differ("joybus", H.iss(run, True), H.iss(run, False)) is None
    finally:
        H.REPORTS = saved


def test_slot_map_is_refused_while_an_engine_runs(files, tmp_path):
    # an image with .slots, loaded next to a running engine: the chip keeps the old map and says so (link error notice)
    own = tmp_path / "slots.bin"
    own.write_bytes(H.assemble([H.os.path.join(H.PROG, "spdif_tx.s")], {"spdif_tx.s:ENG": "1", "spdif_tx.s:ORG": "200"}).bin_bytes())

    def run(rig, step):
        k = H.link(rig, step)
        k.load(files["uart"])
        k.load(str(own), keep=True)
        step(200)
        k.poll()
        assert rig.c.slotmap == 0xE4 and k.notes == [0x8C]
        k.load(str(own))                                                  # keep=False stops all engines first
        step(200)
        k.poll()
        assert rig.c.slotmap != 0xE4 and k.notes == [0x8C] and not rig.c.eng[0].run
    H.iss(run)


@pytest.mark.slow
def test_every_engine_as_alone(files):
    seen = H.iss(H.hot, files)
    H.good(seen)
    print("\n".join(H.table(seen)))
    one = Alone(files, seen)
    with multiprocessing.get_context("fork").Pool(4) as p:
        for n, clocks, first in p.imap(one, H.PROGS):
            print("%s: %d clocks, first other pads: %s" % (n, clocks, first))
            assert first is None, (n, first)


class Alone:
    # in a process of its own; the assertions of same_bytes and tally reach the test as exceptions
    def __init__(self, files, seen):
        Alone.files, Alone.seen = files, seen

    def __call__(self, n):
        seen = Alone.seen
        one = H.iss(H.alone, Alone.files, n, seen)
        H.same_bytes(n, seen, one)
        assert one.on[n].tally() == seen.on[n].tally()
        return n, one.length[n], H.differ(n, seen, one)


@pytest.mark.slow
@pytest.mark.parametrize("fault", H.FAULTS)
def test_planted_fault_is_found(files, fault):
    seen = H.iss(H.hot, files, plant=H.FAULTS[fault])
    first = {n: H.differ(n, seen, H.iss(H.alone, files, n, seen)) for n in ("i2c", "joybus")}
    print(fault, "planted at", seen.planted - seen.t0["i2c"], "first other pads", first)
    assert first["joybus"] is None and first["i2c"] is not None and first["i2c"] > seen.planted - seen.t0["i2c"]
    assert seen.on["i2c"].tally()[1] > 0 and seen.on["uart"].tally()[1] == 0
