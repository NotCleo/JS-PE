# The built page in Chrome and Firefox, used with the keyboard. usage: pages.py [chrome] [firefox], default: those installed; needs requirements.txt beside this file
import glob, os, re, shutil, sys, threading, time, traceback
from concurrent.futures import ThreadPoolExecutor

from selenium import webdriver
from selenium.webdriver import ActionChains
from selenium.common.exceptions import StaleElementReferenceException, TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import Select, WebDriverWait

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import serve

SHOTS = os.path.join(serve.WWW, "..", "shots")
DOWN = os.path.abspath(os.path.join(serve.WWW, "..", "down"))


def browser(name):
    if name == "chrome":
        o = webdriver.ChromeOptions()
        o.add_argument("--headless=new")
        o.add_argument("--window-size=1400,1000")
        o.add_experimental_option("prefs", {"download.default_directory": os.path.join(DOWN, "chrome")})
        return webdriver.Chrome(options=o)
    o = webdriver.FirefoxOptions()
    o.add_argument("-headless")
    for k, v in {"browser.download.folderList": 2, "browser.download.dir": os.path.join(DOWN, "firefox"), "browser.download.useDownloadDir": True,
                 "browser.helperApps.neverAsk.saveToDisk": "text/plain", "browser.download.always_ask_before_handling_new_types": False,
                 "browser.download.alwaysOpenPanel": False}.items():
        o.set_preference(k, v)
    snap = "/snap/firefox/current/usr/lib/firefox/firefox"  # Ubuntu: /usr/bin/firefox is only a script
    if os.path.exists(snap):
        o.binary_location = snap
    d = webdriver.Firefox(options=o)
    d.set_window_size(1400, 1000)
    return d


class Page:
    def __init__(self, driver, url):
        self.d = driver
        driver.get(url)

    def get(self, i):
        return self.d.find_element(By.ID, i)

    def text(self, i):
        return self.get(i).text

    def until(self, what, seconds=30):
        try:
            return WebDriverWait(self.d, seconds, 0.05, [StaleElementReferenceException]).until(lambda _: what())
        except TimeoutException:
            raise AssertionError("not after %d s; the page says:\n%s" % (seconds, self.d.find_element(By.ID, "main").text)) from None

    def key(self, *keys):  # to the window, as a keyboard does
        for k in keys:
            ActionChains(self.d).send_keys(k).perform()

    def tab_to(self, i, back=False, most=60):  # only with Tab, or Shift and Tab; not past the end: headless Firefox then ignores the space bar
        for _ in range(most):
            if self.d.switch_to.active_element.get_attribute("id") == i:
                return
            if back:
                ActionChains(self.d).key_down(Keys.SHIFT).send_keys(Keys.TAB).key_up(Keys.SHIFT).perform()
            else:
                self.key(Keys.TAB)
        raise AssertionError("Tab does not reach " + i)


def test_check_page(d, url):
    p = Page(d, url.replace("index.html", "check.html"))
    p.until(lambda: p.text("clock").startswith("0 of"))
    names = [o.text for o in Select(p.get("rec")).options]
    assert len(names) >= 3, names
    p.tab_to("run")
    p.key(Keys.ENTER)
    p.until(lambda: "every pad equal" in p.text("result"))
    assert p.text("bad") == "none" and "real time" in p.text("speed") and p.text("time").endswith("ms"), p.text("app")
    said = p.text("result")
    p.tab_to("restart"); p.key(Keys.ENTER)
    p.until(lambda: p.text("clock").startswith("0 of"))
    p.d.execute_script("document.getElementById('step').focus()")
    p.key(Keys.ENTER); p.until(lambda: p.text("clock").startswith("1 of"))
    p.tab_to("step100"); p.key(Keys.SPACE); p.until(lambda: p.text("clock").startswith("101 of"))
    for name, value in [(n, "bit") for n in names] + [("Ethernet frames, sampled on both clock edges", "edge")]:
        Select(p.get("rec")).select_by_visible_text(name)
        Select(p.get("plant")).select_by_value(value)
        p.until(lambda: p.text("clock").startswith("0 of"))
        p.get("run").click()
        p.until(lambda: "with other pads" in p.text("result"))
        assert "edges, from clock" in p.text("bad")
    return said


def test_bench_uart(d, url):  # the echo example with the keyboard alone: type, pause, step, reset, load again
    p = Page(d, url)
    p.until(lambda: "Hello from Cleo" in p.text("term"), 25)
    p.tab_to("line")
    p.key("abc 123", Keys.ENTER)
    p.until(lambda: "abc 123" in p.text("term"), 25)
    p.until(lambda: "real time" in p.text("speed"))
    said = p.text("speed")
    d.execute_script("document.getElementById('run').focus()")
    p.key(Keys.ENTER)
    p.until(lambda: p.text("speed") == "paused")
    clock = lambda: int(p.text("clock").split(" at ")[0].replace(",", ""))
    at = clock()
    p.tab_to("step"); p.key(Keys.ENTER); p.until(lambda: clock() == at + 1)
    p.tab_to("step1000"); p.key(Keys.SPACE); p.until(lambda: clock() == at + 1001)
    p.tab_to("tick"); p.key(Keys.ENTER); p.until(lambda: clock() == at + 1002)
    p.tab_to("reset"); p.key(Keys.ENTER)
    p.until(lambda: "uart_tx" not in p.text("engines") and "the chip has lost its programs" in p.text("warn"))
    p.until(lambda: d.execute_script("return document.querySelector('.led[data-pin=uo0]').style.getPropertyValue('--d')") == "0")
    p.tab_to("load"); p.key(Keys.ENTER)
    p.until(lambda: "Hello from Cleo" in p.text("term") and not p.get("warn").is_displayed(), 25)
    return said


def test_bench_sensor(d, url):
    p = Page(d, url + "?sensor#thermometer")
    p.until(lambda: "25.500" in p.text("term"), 25)
    d.execute_script("document.getElementById('baud').focus()")
    p.tab_to("lm75-temp"); p.key(Keys.ARROW_RIGHT)
    p.until(lambda: "26.000" in p.text("term"), 25)
    p.tab_to("lm75-on", back=True); p.key(Keys.SPACE)
    p.until(lambda: "no answer" in p.text("term"), 25)


def test_bench_switch(d, url):  # a switch and the lights, in real time; a clock the program was not made for is said
    p = Page(d, url + "?switch#blink")
    p.until(lambda: p.text("speed") == "real time")
    sw = lambda: d.find_element(By.CSS_SELECTOR, "[role=switch][data-pin=ui0]")
    lit = lambda: float(d.execute_script("return document.querySelector('.led[data-pin=uo0]').style.getPropertyValue('--d')") or 0) > .5
    p.until(lambda: sw().get_attribute("aria-checked") == "true")
    p.until(lit); p.until(lambda: not lit())
    d.execute_script("arguments[0].focus()", sw())
    p.key(Keys.SPACE); p.until(lambda: sw().get_attribute("aria-checked") == "false")
    time.sleep(.3)
    was = lit()
    for _ in range(15):
        time.sleep(.05)
        assert lit() == was
    Select(p.get("hz")).select_by_visible_text("10 kHz")
    p.until(lambda: "assembled for 100 kHz" in p.text("warn"))


def test_editor(d, url):  # with the keyboard: add a program beside two that run, mend a mistake, stop, swap and remove
    p = Page(d, url + "?editor#swap")
    state = lambda e: p.get("engines").find_elements(By.CSS_SELECTOR, "tbody tr")[e].text
    p.until(lambda: "line 2" in p.text("term"), 30)
    assert "uart_tx" in state(0) and "pwm" in state(1) and "empty" in state(2)
    d.execute_script("document.getElementById('reset').focus()")
    p.tab_to("add"); p.key(Keys.ENTER)
    p.until(lambda: p.text("fit").startswith("Fits beside uart_tx, pwm"), 60)
    p.tab_to("source"); p.key("x ")                                # at the start or the end of the text
    p.until(lambda: "Does not fit" in p.text("fit") and not p.get("start").is_enabled())
    d.find_element(By.CSS_SELECTOR, "#fit li button").click()
    assert "x " in d.execute_script("const t=document.getElementById('source'); return t.value.slice(t.selectionStart, t.selectionEnd)")
    # the file of the first choice arrives after that of the second
    d.execute_script("const f=window.fetch; window.fetch=(u,...a)=>String(u).includes('pwm.s')?new Promise(r=>setTimeout(()=>r(f(u,...a)),1500)):f(u,...a)")
    Select(p.get("prog")).select_by_value("pwm")
    Select(p.get("prog")).select_by_value("meter")
    time.sleep(2)
    assert "meter" in p.get("source").get_attribute("value")[:200]
    p.until(lambda: p.text("fit").startswith("Fits beside uart_tx, pwm"))
    p.tab_to("options"); p.key("MPIN=1")
    p.until(lambda: "ui1 in" in p.text("fit") and p.get("start").is_enabled())
    p.tab_to("start"); p.key(Keys.ENTER)
    p.until(lambda: "meter" in state(2) and ("waits" in state(2) or "runs" in state(2)))
    for _ in range(4):  # the meter reports the time between two changes of ui1
        p.d.find_element(By.CSS_SELECTOR, "[data-pin=ui1][role=switch]").send_keys(Keys.SPACE)
        time.sleep(.1)
    p.until(lambda: p.text("heard").startswith("E2: "))
    d.execute_script("document.getElementById('load').focus()")
    p.tab_to("go1"); p.key(Keys.ENTER); p.until(lambda: "stopped" in state(1))
    assert d.switch_to.active_element.get_attribute("id") == "go1"
    p.tab_to("off1"); p.key(Keys.ENTER); p.until(lambda: "empty" in state(1))
    Select(p.get("prog")).select_by_value("")
    p.until(lambda: "Does not fit" in p.text("fit") and "uo0" in p.text("fit"))      # the template wants the pin of uart_tx
    Select(p.get("where")).select_by_value("0")
    p.until(lambda: p.text("fit").startswith("Fits beside meter"))
    lines = [x for x in p.text("term").split("\n")[:-1] if x.startswith("line ")]        # the last one may not be complete
    assert len(lines) > 5 and [int(x.split()[1]) for x in lines] == list(range(int(lines[0].split()[1]), int(lines[0].split()[1]) + len(lines))), lines
    p.get("start").click()
    p.until(lambda: "mine" in state(0) and "ended" in p.text("said"))
    d.execute_script("document.getElementById('reset').scrollIntoView({ block: 'center' })"); p.get("reset").click()
    p.until(lambda: all("empty" in state(e) for e in range(4)))


def test_parts(d, url):  # flash, keyboard, two chips, and a part added by hand
    p = Page(d, url + "?parts#flash")
    p.until(lambda: "flash ID ef 30 10" in p.text("term"))
    p.get("line").send_keys("Page one", Keys.ENTER)
    p.until(lambda: "0000: Page one" in p.text("term"), 60)
    assert "Page one" in p.text("flash-mem") and "pages written: 1" in p.text("flash-says")
    p = Page(d, url + "?parts#keyboard")
    p.until(lambda: "Type on the keyboard." in p.text("term"))
    p.tab_to("keys")
    p.key("h", "i")
    p.until(lambda: "hi" in p.text("term"))
    d.find_element(By.CSS_SELECTOR, "#keys [data-key=CapsLock]").click()
    p.until(lambda: "lit" in p.get("caps").get_attribute("class"))
    d.find_element(By.CSS_SELECTOR, "#keys [data-key=KeyK]").click()
    p.until(lambda: p.text("term").endswith("hiK"))
    p.tab_to("keyboard-on", back=True)          # the focus is not caught in the keyboard
    Select(p.get("more")).select_by_value("flash")
    p.until(lambda: "ready" in p.text("flash-says"))
    p = Page(d, url + "?parts#pair")
    p.until(lambda: "25.500" in p.text("term"), 60)
    p.until(lambda: "waits" in p.text("cleo2-says") or "runs" in p.text("cleo2-says"))
    time.sleep(1.2)
    both = p.text("speed")
    p.get("cleo2-temp").send_keys(Keys.ARROW_RIGHT)
    p.until(lambda: "26.000" in p.text("term"), 60)
    return "two chips " + both


def test_waves(d, url):  # with the keyboard: cursors on two edges of a bit, zoom, a decoder more, VCD, the faster mode
    for f in glob.glob(os.path.join(DOWN, d.capabilities["browserName"], "cleo*.vcd")):
        os.remove(f)
    p = Page(d, url + "?waves#echo")
    p.until(lambda: "Type a line" in p.text("term"))
    d.execute_script("document.getElementById('run').focus()"); p.key(Keys.ENTER)
    p.until(lambda: p.text("speed") == "paused")
    d.execute_script("document.getElementById('live').focus()")
    p.tab_to("waves")
    p.key(Keys.ARROW_DOWN)                     # the line uo0
    for _ in range(3):
        p.key("-")
    p.until(lambda: "8.000" in p.text("cursors"))
    p.key("a", "p")                            # A on the last change before the middle
    p.until(lambda: "A " in p.text("cursors"))
    number = lambda n: float(re.search(r"%s (\S+)\s" % n, p.text("cursors"))[1])
    time.sleep(.3); first = number("A")
    p.key("b"); p.key("p"); p.until(lambda: number("A") < first)
    p.until(lambda: "B − A" in p.text("cursors"))
    dark = "const c=document.getElementById('waves'),a=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let n=0;for(let i=3;i<a.length;i+=4)n+=a[i]>0;return n"
    assert d.execute_script(dark) > 3000
    was = d.find_element(By.ID, "waves").size["height"]
    d.find_element(By.CSS_SELECTOR, "#wavebox summary").click()
    Select(p.get("kind")).select_by_value("spi")
    d.find_element(By.CSS_SELECTOR, "#decode button").click()
    p.until(lambda: d.find_element(By.ID, "waves").size["height"] == was + 60)          # MOSI and MISO
    p.get("vcd").click()
    p.until(lambda: glob.glob(os.path.join(DOWN, d.capabilities["browserName"], "cleo*.vcd")))
    d.execute_script("document.getElementById('run').focus()"); p.key(Keys.ENTER)
    p.until(lambda: "real time" in p.text("speed")); time.sleep(1.2)
    slow = p.text("speed")
    p.get("fast").click()
    assert not p.get("waves").is_displayed()
    time.sleep(1.5)
    return "%s with waveforms, %s without" % (slow, p.text("speed"))


def test_switch_example(d, url):  # from one example to another while the first still writes: nothing of it is left in the terminal
    p = Page(d, url + "?swap#swap")
    for to, first in (("flash", "flash ID"), ("echo", "Hello from Cleo")):
        Select(p.get("example")).select_by_value("swap")
        p.until(lambda: "line " in p.text("term"), 60)
        Select(p.get("example")).select_by_value(to)
        p.until(lambda: first in p.text("term"), 60)
        assert p.text("term").startswith(first), repr(p.text("term")[:60])


def test_old_browser(d, url):  # no workers: a plain sentence, no empty page
    p = Page(d, url.replace("index.html", "old.html"))
    assert p.get("old").is_displayed() and "cannot run the simulator" in p.text("old") and not p.get("app").is_displayed()


TESTS = [test_check_page, test_bench_uart, test_bench_sensor, test_bench_switch, test_editor, test_waves, test_parts, test_switch_example, test_old_browser]


def run(name, url):  # every test in one browser -> its lines, number of failures
    d, fail = browser(name), 0
    out = ["%s %s" % (name, d.capabilities["browserVersion"])]
    try:
        for t in TESTS:
            t0 = time.time()
            try:
                out += ["  ok    %s, %.1f s%s" % (t.__name__, time.time() - t0, "" if not note else ": " + note) for note in [t(d, url)]]
            except Exception:
                fail += 1
                out.append("  FAIL  %s\n%s" % (t.__name__, traceback.format_exc()))
            d.save_screenshot(os.path.join(SHOTS, "%s_%s.png" % (name, t.__name__)))
    finally:
        d.quit()
    return out, fail


def main():
    www = os.path.abspath(serve.WWW)
    page = open(os.path.join(www, "index.html")).read()
    open(os.path.join(www, "old.html"), "w").write(page.replace("<head>", "<head><script>delete window.Worker</script>", 1))
    s = serve.server()
    threading.Thread(target=s.serve_forever, daemon=True).start()
    url, fail = "http://127.0.0.1:%d/index.html" % s.server_port, 0
    for x in (SHOTS, os.path.join(DOWN, "chrome"), os.path.join(DOWN, "firefox")):
        os.makedirs(x, exist_ok=True)
    names = sys.argv[1:] or [n for n, c in (("chrome", "google-chrome"), ("firefox", "firefox")) if shutil.which(c)]
    with ThreadPoolExecutor() as pool:
        for lines, bad in pool.map(lambda n: run(n, url), names):
            print("\n".join(lines), flush=True)
            fail += bad
    os.remove(os.path.join(www, "old.html"))
    print("%d failed" % fail if fail else "PASS")
    sys.exit(bool(fail))


if __name__ == "__main__":
    main()
