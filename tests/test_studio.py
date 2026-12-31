import time

from PIL import Image


def test_studio_preview_record_stop_and_export(tmp_path, monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from gameart import gui

    app = gui.QApplication.instance() or gui.QApplication([])
    window = gui.MainWindow()
    window.show()

    def ready():
        deadline = time.monotonic() + 20
        while window.job is not None or window.refresh.isActive():
            assert time.monotonic() < deadline, window.status.text()
            app.processEvents()
            time.sleep(0.01)

    recording = tmp_path / "synthetic.csv"
    export = tmp_path / "print.png"
    names = iter([recording, export])
    monkeypatch.setattr(gui.QFileDialog, "getSaveFileName", lambda *a: (str(next(names)), ""))

    def fake_record(path, stop, raw):
        assert stop.wait(5)
        path.write_text("x-position,y-position\n1,2\n7,3\n2,9\n")
        return path

    monkeypatch.setattr(gui, "record", fake_record)
    ready()
    assert window.export.isEnabled() and not window.pixmap.isNull()
    window.capture.click()
    assert window.capture.isEnabled() and not window.export.isEnabled()
    window.capture.click()
    ready()
    assert window.source == recording
    window.style_box.setCurrentText("Atlas")
    window.paper.setCurrentIndex(0)
    window.dpi.setCurrentText("150")
    window.portrait.setChecked(True)
    ready()
    window.export.click()
    ready()
    with Image.open(export) as image:
        assert image.size == (1240, 1754)
    window.close()
