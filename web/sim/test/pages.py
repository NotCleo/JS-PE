# The built page in Chrome and Firefox, used with the keyboard. usage: pages.py [chrome] [firefox], default: those installed; needs requirements.txt beside this file
import os, shutil, sys, threading, time, traceback
from concurrent.futures import ThreadPoolExecutor

from selenium import webdriver
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import Select, WebDriverWait

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import serve

SHOTS = os.path.join(serve.WWW, "..", "shots")


def browser(name):
    if name == "chrome":
        o = webdriver.ChromeOptions()
        o.add_argument("--headless=new")
        o.add_argument("--window-size=1400,1000")
        return webdriver.Chrome(options=o)
    o = webdriver.FirefoxOptions()
    o.add_argument("-headless")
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
            return WebDriverWait(self.d, seconds, 0.05).until(lambda _: what())
        except TimeoutException:
            raise AssertionError("not after %d s; the page says:\n%s" % (seconds, self.d.find_element(By.ID, "main").text)) from None

    def key(self, *keys):  # to the element that has the focus
        for k in keys:
            self.d.switch_to.active_element.send_keys(k)

    def tab_to(self, i, most=60):  # only with the Tab key
        for _ in range(most):
            if self.d.switch_to.active_element.get_attribute("id") == i:
                return
            self.key(Keys.TAB)
        raise AssertionError("Tab does not reach " + i)


def test_check_page(d, url):
    p = Page(d, url)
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


def test_old_browser(d, url):  # no workers: a plain sentence, no empty page
    p = Page(d, url.replace("index.html", "old.html"))
    assert p.get("old").is_displayed() and "cannot run the simulator" in p.text("old") and not p.get("app").is_displayed()


TESTS = [test_check_page, test_old_browser]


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
    os.makedirs(SHOTS, exist_ok=True)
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
