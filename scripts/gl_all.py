#!/usr/bin/env python3
# Run every cocotb test of test/test*.py (or one module) as its own simulation, J in parallel: on the RTL, or on the netlist with GATES=yes.
# usage: gl_all.py <make args...> -- <res dir> <log dir> <jobs> <timeout s> [module]
import glob
import os
import re
import signal
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

# seconds on a CI runner at gate level (gds run 50288910338); a test not listed counts WEIGHT
WEIGHT = 187
WEIGHTS = {
    "test_f11.test_y17_sd": 1484, "test_can_family.test_f3_node_sjw": 1037, "test.test_random_system_vs_iss": 1021,
    "test_f11.test_y19_j1850_pwm": 876, "test_can_family.test_f4_listen_fd": 841, "test.test_load_readback": 780,
    "test_uart.test_u2_u5_formats": 743, "test_can_family.test_f1_node": 714, "test_manchester.test_m2_rx": 698,
    "test_extras.test_x16_onewire_no_presence_and_search": 623, "test_f12.test_z3_sbus": 610,
    "test_i2c.test_ic4_ctrl_stretch": 604, "test_can_family.test_f2_node_sjw_triple": 602,
    "test_f11.test_y14_updi": 584, "test_uart.test_u8_overflow": 552, "test_extras.test_x19_ir_rx_nec_rc5_rc6": 549,
    "test_usb_family.test_f1_device_all_options": 526, "test_trial_qi.test_qi_damaged_signal": 514,
    "test_can_family.test_f9_node_triple": 513, "test_uart_family.test_uart_uf5_iso7816_lin": 508,
    "test_trial_em4100.test_em4100_inverted_new_id_and_tag_removed": 496,
    "test_i2c_family.test_i2c_if10_pec_target_abandoned_and_late": 495,
    "test_i2c.test_it4_tgt_start_stop_anywhere": 481, "test_manchester.test_m3_rx_errors": 478,
    "test_f11.test_y15_swim": 477, "test_measure.test_meas_r_meter_freq": 474,
    "test_eth.test_eth_r2_link_pulses_crc32": 471, "test_uart_family.test_uart_uf6_cts_rts": 434,
    "test_usb_family.test_f5_device_power_crc16_keys": 432, "test_can_family.test_f7_node_1mbit": 429,
    "test_trial_qi.test_qi_receiver": 426, "test_trial_qi.test_qi_sender_to_receiver": 422,
    "test_can_family.test_f10_node_delay_second_ack_late_byte": 418, "test_trial_lpc.test_lpc_wait_limit": 410,
    "test_i2c_family.test_i2c_if9_late_host_keeps_events": 408, "test_extras.test_x21_servo": 397,
    "test_eth_rx.test_eth_rx_frames": 391, "test_spi.test_st1_st2_tgt_modes": 391, "test_f11.test_y18_j1850_vpw": 390,
    "test_i2c_family.test_i2c_if3_stuck_bus_and_timeout": 386, "test_can_family.test_f11_node_transceiver_pins": 384,
    "test_uart.test_c2_reload_while_streaming": 383, "test_i2c.test_it5_tgt_stretch": 379,
    "test_eth.test_eth_r1_mdio_ctrl_to_phy": 378, "test_usb_family.test_f4_host": 378,
    "test_can.test_c2_chip_rx": 374, "test_eth.test_eth_f1_feeder_tx": 371,
    "test_spi_family.test_sf9_flash_dual_read": 362, "test_i2c_family.test_i2c_if11_smbt_stuck_bus": 354,
    "test_ws2812.test_w1_stream": 352, "test_trial_em4100.test_em4100_reader": 347,
    "test_debug.test_dbg_r2_swd_host_to_dp": 344, "test_ps2.test_ps2_r1_host_to_device": 342,
    "test_i2c_family.test_i2c_if2_two_controllers": 341, "test_spi_family.test_sf9_flash_with_controller": 340,
    "test_i2c_family.test_i2c_if5_pec_controller": 336, "test_debug.test_dbg_r1_jtag_ctrl_to_tap": 330,
    "test_extras.test_x13_sent_rx": 330, "test_extras.test_x6_ir_tx_rx": 325, "test_can.test_c1_chip_tx": 315,
    "test_extras.test_x12_sent_tx": 314, "test_manchester.test_m1_tx": 314,
    "test_uart_family.test_uart_uf10_midi": 313, "test_i2c_family.test_i2c_if7_eeprom": 311,
    "test_extras.test_x2_dht22": 306, "test_usb_family.test_f6_device_crc5_only": 306,
    "test_trial_maple.test_maple_device_info": 304, "test_trial_maple.test_maple_patterns_and_late_host": 302,
    "test_usb_ls.test_u1_control_read": 302, "test_f12.test_z1_irig": 301,
}

i = sys.argv.index("--")
make_args, (res, logd, jobs, tmo, *mod) = sys.argv[1:i], sys.argv[i + 1:]
pat = re.compile(r"@cocotb\.test\([^)]*\)\s*\n\s*async def (\w+)")
what = "GL" if "GATES=yes" in make_args else "RTL"
tests = []
for f in sorted(glob.glob(f"test/{mod[0] if mod else 'test*'}.py")):
    m = os.path.basename(f)[:-3]
    tests += [(m, t) for t in pat.findall(open(f).read())]
if not tests:
    sys.exit("no tests found")
tests.sort(key=lambda mt: (-WEIGHTS.get(".".join(mt), WEIGHT), mt))      # longest first: no long test alone at the end
if os.environ.get("GL_SHARD"):                                # GL_SHARD=k/n: shard k of n, each test to the lightest
    k, n = map(int, os.environ["GL_SHARD"].split("/"))
    load, shards = [0] * n, [[] for _ in range(n)]
    for mt in tests:
        j = load.index(min(load))
        load[j] += WEIGHTS.get(".".join(mt), WEIGHT)
        shards[j].append(mt)
    tests = shards[k]


def run(mt):
    m, t = mt
    env = dict(os.environ, PWD=os.path.abspath("test"), COCOTB_TEST_FILTER=rf"^{m}\.{t}$",
               COCOTB_RESULTS_FILE=os.path.abspath(f"{res}/{m}.{t}.xml"))
    if os.environ.get("JSPE_COV_DIR"):                         # make cov: one Verilator coverage file per test
        env["COCOTB_PLUSARGS"] = "+verilator+coverage+file+" + os.path.abspath(f"{os.environ['JSPE_COV_DIR']}/{m}.{t}.dat")
    t0 = time.time()
    with open(f"{logd}/{m}.{t}.log", "w") as lg:
        p = subprocess.Popen(["make", "-s", "-C", "test", *make_args, f"COCOTB_TEST_MODULES={m}"], env=env, stdout=lg,
                             stderr=subprocess.STDOUT, start_new_session=True)
        try:
            p.wait(timeout=int(tmo))
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGKILL)
            p.wait()
            lg.flush()
            lg.write(f"\nERROR: {what} timeout after {tmo} s\n")
    x = f"{res}/{m}.{t}.xml"
    if not os.path.exists(x) or os.path.getmtime(x) < t0:
        open(x, "w").write(f'<testsuites><testsuite><testcase name="{t}" classname="{m}"><failure '
                           f'error_msg="no results (timeout {tmo} s or crash), see {logd}/{m}.{t}.log"/>'
                           '</testcase></testsuite></testsuites>')
    return t, time.time() - t0


t0 = time.time()
with ThreadPoolExecutor(int(jobs)) as ex:
    times = sorted(ex.map(run, tests), key=lambda x: -x[1])
print(f"{what} {len(tests)} tests, J={jobs}: wall {time.time() - t0:.0f} s, longest "
      + ", ".join(f"{t} {s:.0f} s" for t, s in times[:3]))
