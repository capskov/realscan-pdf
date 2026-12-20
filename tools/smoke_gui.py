"""Exercise the actual Tk widgets; needs an interactive display."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from realscan_gui import App, make_root
import pymupdf


def wait(root, app, seconds=60):
    end=time.monotonic()+seconds
    while app.pending and time.monotonic()<end:
        root.update()
        time.sleep(.02)
    assert not app.pending, "Timed out rendering GUI"
    root.update()


root,drop=make_root()
app=App(root,drop)
try:
    with TemporaryDirectory() as work:
        input_pdf=Path(work)/"测试样本.pdf"
        with pymupdf.open() as doc:
            p=doc.new_page(width=300,height=215)
            p.insert_text((50,80),"GUI smoke 2026",fontsize=24)
            doc.new_page(width=330,height=225).insert_text((50,80),"Page two",fontsize=24)
            doc.save(input_pdf)
        assert app.quality.get()=="quick" and "200 DPI" in app.quality_note.cget("text")
        app.load(input_pdf)
        wait(root,app)
        assert app.data is not None, app.status.cget("text")
        assert len(app.page_view.find_all())==2
        assert all(len(w.find_all())==1 for w in app.detail_widgets)
        assert app.point is not None  # no click needed for default crop
        old=app.point
        x,y,_,_=app.page_view.preview_bounds
        app.pick(SimpleNamespace(x=x,y=y),app.page_view)
        assert app.point==(0.,0.) and app.point!=old
        app.show_popup()
        deadline=time.monotonic()+4
        while time.monotonic()<deadline:
            root.update()
            if all(len(w.find_all())==1 and w.winfo_width()>1 for w in app.popup_detail):
                break
            time.sleep(.02)
        assert app.popup.winfo_exists()
        assert all(len(w.find_all())==1 for w in app.popup_detail)
        root.update_idletasks()
        assert app.zoom.get()=="1200%"
        app.change_zoom(-1)
        assert app.zoom.get()=="1000%"
        app.reset_zoom()
        assert app.zoom.get()=="1200%"
        # Check main detail columns consume more width than the page navigator.
        assert sum(w.winfo_width() for w in app.detail_widgets) > app.page_view.winfo_width()*2
        assert sum(w.winfo_width() for w in app.popup_detail) > app.popup_views[0].winfo_width()*2
        app.quality_buttons[1].invoke()
        wait(root,app)
        assert app.quality.get()=="fine" and "300 DPI" in app.quality_note.cget("text")
        app.quality_buttons[0].invoke()
        wait(root,app)
        assert app.quality.get()=="quick"
        app.style.current(1)
        app.refresh()
        wait(root,app)
        assert app.data is not None, app.status.cget("text")
        dst=Path(work)/"GUI结果.pdf"
        assert "预计" in app.progress_text.cget("text")
        assert app.data.export_seconds > 0
        app.start_export(dst)
        assert "0/2" in app.progress_text.cget("text")
        wait(root,app)
        assert dst.is_file()
        assert float(app.progress["value"])==2
        assert "Done" in app.progress_text.cget("text")
        with pymupdf.open(dst) as output:
            assert len(output)==2
            assert all(p.get_images(full=True)[0][-2]=="DCTDecode" for p in output)
        print(f"Desktop smoke test passed, drag/drop {'enabled' if drop else 'unavailable'}")
finally:
    root.destroy()
