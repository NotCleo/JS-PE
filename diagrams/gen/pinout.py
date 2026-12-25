import os
import dg

# pad nets of J14, J15, J16 in Tiny Tapeout's tt-demo-pcb layout; pin 1 is at the right seen from above
PIN = {1: 0, 2: 1, 3: 2, 4: 3, 7: 4, 8: 5, 9: 6, 10: 7}
HEADERS = [("INPUT", "ui_in[7:0], to the chip", {3: "H_RX"}),
           ("BIDIR", "uio[7:0], both ways", {}),
           ("OUTPUT", "uo_out[7:0], from the chip", {4: "H_TX", 5: "H_RDY"})]


def pmod_pins(out):
    d = dg.D(960, "Demo-board Pmod headers: which bit is on which pin",
             "INPUT, BIDIR and OUTPUT headers of the Tiny Tapeout demo board, 12 pins each, with the bus bit on every pin")
    C, G = 45, 25  # cell, margin
    for k, (name, bus, link) in enumerate(HEADERS):
        x0 = 24 + k * 310
        d.container(x0, 20, 292, 178, name, role="chip", dashed=False, sub=bus)
        for pin in range(1, 13):
            col, low = (pin - 1) % 6, pin > 6
            x, y = x0 + 11 + (5 - col) * C, 74 + low * C
            bit = PIN.get(pin)
            t, role = ("GND" if col == 4 else "VCC", "host") if bit is None else ("[%d]" % bit, "mem" if bit in link else "cleo")
            subs = [link[bit]] if bit in link else []
            d.box(x + 1, y + 1, C - 2, C - 2, t, subs, role=role, rx=4, tsize=12 if bit is None or subs else 14, ssize=8.3)
            d.text(x + C / 2, 64 if not low else 178, str(pin), 11, anchor="middle", color="muted")
    d.legend(222, [("role:cleo", "Bus bit, free for programs"), ("role:mem", "Host link, fixed"), ("role:host", "Power, VCC = 3.3 V")], x=26, gap=26)
    d.text(936, 222, "Numbers outside: Pmod pins. Seen from above, board edge toward you", 12, anchor="end")
    os.makedirs(os.path.join(out, "09_layout"), exist_ok=True)
    for th in ("light", "dark"):
        with open(os.path.join(out, "09_layout", "pmod_pins.%s.svg" % th), "w") as f:
            f.write(d.render(th, pad=16))
