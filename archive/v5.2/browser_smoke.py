#!/usr/bin/env python3
"""Local browser smoke tests for portable 5.2 and preserved 4.3.3."""
import functools, http.server, json, pathlib, shutil, tempfile, threading
from playwright.sync_api import sync_playwright, expect
ROOT=pathlib.Path(__file__).resolve().parents[2]
DIST=ROOT/"dist-v52"
PREFIX="japan-enciclopedia-musicologica"
def main():
    with tempfile.TemporaryDirectory() as d:
        root=pathlib.Path(d); (root/PREFIX).symlink_to(DIST,target_is_directory=True)
        handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=d)
        server=http.server.ThreadingHTTPServer(("127.0.0.1",0),handler)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        base=f"http://127.0.0.1:{server.server_port}/{PREFIX}/"
        with sync_playwright() as p:
            browser=p.chromium.launch()
            page=browser.new_page(accept_downloads=True,viewport={"width":1440,"height":900})
            errors=[]; page.on("pageerror",lambda e:errors.append(str(e)))
            assert page.goto(base).status==200
            expect(page.locator("#count")).to_have_text("4.212 entidades",timeout=30000)
            page.locator("#query").fill("David Sylvian")
            expect(page.locator("#results a").first).to_be_visible()
            page.locator("#type").select_option("person")
            expect(page.locator("#count")).to_have_text("1 entidades")
            expect(page.locator("#results a").first).to_contain_text("David Sylvian")
            with page.expect_download() as dl: page.locator("#csv").click()
            assert dl.value.suggested_filename=="japan-selecao.csv"
            assert "David Sylvian" in pathlib.Path(dl.value.path()).read_text(encoding="utf-8-sig")
            page.locator("#results a").first.click()
            expect(page.locator("h1")).to_have_text("David Sylvian")
            expect(page.locator("main")).to_contain_text("719db6b1-0d91-458c-8d18-875ec44105bf")
            assert page.request.get(base+"graph.json").status==200
            assert page.request.get(base+"index.json").status==200
            assert page.request.get(base+"audit.json").status==200
            page.goto(base+"?types=recording")
            expect(page.locator("#count")).to_have_text("82 entidades")
            page.locator("#reset").click()
            expect(page.locator("#count")).to_have_text("4.212 entidades")
            page.set_viewport_size({"width":390,"height":844})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert page.goto(base+"legacy.html").status==200
            expect(page.locator("#q")).to_be_visible()
            page.locator("#q").fill("Japan")
            assert page.locator("#q").input_value()=="Japan"
            assert not errors,errors
            browser.close()
        server.shutdown()
        print(json.dumps({"status":"PASS","browser":"Chromium","scope":"home, search, filters, CSV, entity route, JSON, mobile, legacy smoke"}))
if __name__=="__main__": main()
