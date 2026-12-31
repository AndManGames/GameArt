"""Desktop print studio. Qt widgets stay on the main thread; work runs serially."""

import sys
from pathlib import Path
from threading import Event

from PIL.ImageQt import ImageQt
from PySide6.QtCore import QElapsedTimer, Qt, QThread, QTimer
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from gameart.api import recording_name
from gameart.draw.art import STYLES, render
from gameart.inputs.mousetracker import record
from gameart.printing import FORMATS, Print, save_png
from gameart.session import demo_session, load_session

THEME = """
QWidget { background: #15181f; color: #e7e9ef; font: 14px 'Segoe UI'; }
QScrollArea { border: none; }
QScrollBar:vertical { width: 7px; background: #15181f; }
QScrollBar::handle:vertical { background: #383f50; border-radius: 3px; min-height: 36px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QLabel#brand { font-size: 24px; font-weight: 700; }
QLabel#section { font-size: 11px; font-weight: 700; letter-spacing: 2px; color: #86e4ce; }
QLabel#note { color: #a6afc0; font-size: 13px; }
QLabel#art { background: #0c0e13; border-radius: 10px; }
QPushButton, QComboBox, QSpinBox { background: #242936; border: 1px solid #383f50;
    border-radius: 6px; padding: 8px; }
QSpinBox::up-button, QSpinBox::down-button { width: 24px; }
QSpinBox::up-arrow, QSpinBox::down-arrow { width: 10px; height: 10px; }
QPushButton { font-weight: 600; }
QPushButton:hover, QComboBox:hover { background: #32394a; }
QPushButton#primary { background: #89edd6; color: #102122; border: 0; padding: 12px; }
QPushButton#primary:hover { background: #adffef; }
QPushButton:disabled, QPushButton#primary:disabled { background: #232835; color: #7d8799; }
QToolTip { color: white; background: #232835; }
"""


class Job(QThread):
    def __init__(self, work):
        super().__init__()
        self.work = work
        self.error = None

    def run(self):
        try:
            self.result = self.work()
        except Exception as error:
            self.error = str(error) or type(error).__name__


def label(text, kind="note"):
    widget = QLabel(text)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    widget.setObjectName(kind)
    widget.setWordWrap(True)
    return widget


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("GameArt  /  Print studio")
        self.setStyleSheet(THEME)
        self.resize(1240, 800)
        self.session = demo_session()
        self.source = None
        self.job = None
        self.stopping = None
        self.closing = False
        self.pixmap = None
        self.clock = QElapsedTimer()
        self.timer = QTimer(self, interval=500)
        self.timer.timeout.connect(self._elapsed)

        root = QWidget()
        self.setCentralWidget(root)
        layout = QHBoxLayout(root)
        layout.setContentsMargins(26, 22, 26, 22)
        layout.setSpacing(26)
        sidebar = QWidget()
        sidebar.setFixedWidth(282)
        scroll = QScrollArea()
        scroll.setFixedWidth(304)
        scroll.setWidget(sidebar)
        scroll.setWidgetResizable(True)
        layout.addWidget(scroll)
        controls = QVBoxLayout(sidebar)
        controls.setContentsMargins(0, 0, 0, 0)
        controls.setSpacing(9)
        controls.addWidget(label("GameArt", "brand"))
        controls.addSpacing(6)
        controls.addWidget(label("01   /   SESSION", "section"))
        row = QHBoxLayout()
        self.open = QPushButton("Open CSV")
        self.open.clicked.connect(self._open)
        row.addWidget(self.open)
        self.capture = QPushButton("Record")
        self.capture.clicked.connect(self._record)
        row.addWidget(self.capture)
        controls.addLayout(row)
        self.raw = QCheckBox("Raw input for locked cursors")
        self.raw.setVisible(sys.platform == "win32")
        controls.addWidget(self.raw)
        controls.addWidget(label("Records mouse motion across apps until you stop. Saved locally."))
        trims = QFormLayout()
        self.trim_start, self.trim_end = QSpinBox(), QSpinBox()
        for name, box in (("Trim start", self.trim_start), ("Trim end", self.trim_end)):
            box.setRange(0, 86400)
            box.setSuffix(" s")
            box.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.PlusMinus)
            box.setToolTip("Skip this many seconds without editing the recording.")
            box.setKeyboardTracking(False)
            trims.addRow(name, box)
        controls.addLayout(trims)
        controls.addSpacing(8)
        controls.addWidget(label("02   /   ART DIRECTION", "section"))
        self.style_box = QComboBox()
        self.style_box.addItems([s.capitalize() for s in STYLES])
        self.edition = QSpinBox()
        self.edition.setRange(1, 99)
        self.edition.setKeyboardTracking(False)
        self.edition.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.PlusMinus)
        self.edition.setToolTip("Try another selection of lines from the same recording.")
        form = QFormLayout()
        form.addRow("Style", self.style_box)
        form.addRow("Edition", self.edition)
        controls.addLayout(form)
        controls.addSpacing(8)
        controls.addWidget(label("03   /   PRINT", "section"))
        self.paper = QComboBox()
        for name, (w, h) in FORMATS.items():
            self.paper.addItem(
                f"{name}  ·  {w} × {h} mm"
                if name.startswith("A")
                else f"{w / 10:g} × {h / 10:g} cm",
                name,
            )
        self.paper.setCurrentIndex(self.paper.findData("60x40"))
        self.dpi = QComboBox()
        self.dpi.addItems(["300", "240", "200", "150"])
        self.wrap = QSpinBox()
        self.wrap.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.PlusMinus)
        self.wrap.setRange(0, 100)
        self.wrap.setKeyboardTracking(False)
        self.wrap.setSuffix(" mm")
        self.wrap.setToolTip("Add mirrored edges outside the visible face for canvas stretching.")
        self.portrait = QCheckBox("Portrait")
        form = QFormLayout()
        form.addRow("Size", self.paper)
        form.addRow("DPI", self.dpi)
        form.addRow("Mirror wrap", self.wrap)
        form.addRow("", self.portrait)
        controls.addLayout(form)
        controls.addStretch()
        self.measure = label("")
        controls.addWidget(self.measure)
        self.export = QPushButton("Export PNG")
        self.export.setObjectName("primary")
        self.export.clicked.connect(self._save)
        controls.addWidget(self.export)

        gallery = QVBoxLayout()
        layout.addLayout(gallery, 1)
        self.caption = label("", "section")
        gallery.addWidget(self.caption)
        self.canvas = QLabel()
        self.canvas.setObjectName("art")
        self.canvas.setMinimumSize(320, 240)
        self.canvas.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.canvas.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        gallery.addWidget(self.canvas, 1)
        self.status = label("")
        self.status.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        gallery.addWidget(self.status)
        self.settings = [
            self.open,
            self.raw,
            self.trim_start,
            self.trim_end,
            self.paper,
            self.portrait,
            self.style_box,
            self.dpi,
            self.wrap,
            self.edition,
        ]
        self.refresh = QTimer(self, interval=180, singleShot=True)
        self.refresh.timeout.connect(self._preview)
        for box in (self.style_box, self.paper, self.dpi):
            box.currentIndexChanged.connect(self._changed)
        self.portrait.toggled.connect(self._changed)
        for spin in (self.wrap, self.edition, self.trim_start, self.trim_end):
            spin.valueChanged.connect(self._changed)
        self._preview()

    def _spec(self):
        w, h = FORMATS[self.paper.currentData()]
        if self.portrait.isChecked():
            w, h = h, w
        return Print(w, h, int(self.dpi.currentText()), self.wrap.value())

    def _changed(self):
        self.export.setEnabled(False)
        self.open.setEnabled(False)
        self.capture.setEnabled(False)
        self.refresh.start()

    def _run(self, message, work, done):
        self.refresh.stop()
        self.status.setText(message)
        for widget in self.settings:
            widget.setEnabled(False)
        self.export.setEnabled(False)
        self.capture.setEnabled(self.stopping is not None)
        self.job = Job(work)
        self.on_done = done
        self.job.finished.connect(self._finish)
        self.job.start()

    def _finish(self):
        job, self.job = self.job, None
        self.timer.stop()
        self.stopping = None
        self.capture.setText("Record")
        self.capture.setEnabled(True)
        for widget in self.settings:
            widget.setEnabled(True)
        self.export.setEnabled(self.pixmap is not None)
        if job.error:
            if self.pixmap is None:
                self.canvas.clear()
            self.closing = False
            self.status.setText(f"Could not complete: {job.error}")
        elif self.closing:
            self.close()
        else:
            self.on_done(job.result)

    def _preview(self):
        self.pixmap = None
        self.export.setEnabled(False)
        try:
            spec = self._spec()
            self.selection = self.session.trimmed(self.trim_start.value(), self.trim_end.value())
        except ValueError as error:
            self.canvas.clear()
            self.open.setEnabled(True)
            self.capture.setEnabled(True)
            self.measure.setText(str(error))
            return
        self.measure.setText(f"{spec.size[0]:,} × {spec.size[1]:,} px   ·   sRGB")
        style, edition = self.style_box.currentText().lower(), self.edition.value()
        name = self.source.name if self.source else "SYNTHETIC DEMO"
        self.caption.setToolTip(name)
        self.caption.setText(f"{name[:48]}    /    {style.upper()}   {edition:02}")
        self._run(
            "Developing preview…",
            lambda: render(self.selection, style, spec, preview=1600, edition=edition),
            self._show,
        )

    def _show(self, image):
        self.pixmap = QPixmap.fromImage(ImageQt(image))
        self._fit()
        self.status.setText(
            f"{self.selection.duration:,.1f} seconds   ·   {len(self.selection.points):,} positions"
            + ("   ·   Preview includes wrap" if self.wrap.value() else "")
        )
        self.export.setEnabled(True)

    def _fit(self):
        if self.pixmap:
            self.canvas.setPixmap(
                self.pixmap.scaled(
                    self.canvas.size() * 0.94,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._fit()

    def _open(self):
        name, _ = QFileDialog.getOpenFileName(self, "Open recording", "", "Mouse tracks (*.csv)")
        if name:
            self._load(Path(name))

    def _load(self, path):
        def loaded(session):
            self.session, self.source = session, path
            self.trim_start.setValue(0)
            self.trim_end.setValue(0)
            self.refresh.stop()
            self._preview()

        self._run("Reading recording…", lambda: load_session(path), loaded)

    def _record(self):
        if self.stopping is not None:
            self.stopping.set()
            self.capture.setEnabled(False)
            return
        name, _ = QFileDialog.getSaveFileName(
            self, "New recording", recording_name(), "CSV (*.csv)"
        )
        if not name:
            return
        path = Path(name)
        if path.exists():
            self.status.setText("Choose a new filename. Existing recordings are never replaced.")
            return
        self.stopping = stop = Event()
        raw = self.raw.isChecked()
        self.capture.setText("Stop recording")
        self.clock.start()
        self.timer.start()
        self._run("Recording…", lambda: record(path, stop, raw=raw), self._load)

    def _elapsed(self):
        minutes, seconds = divmod(self.clock.elapsed() // 1000, 60)
        self.status.setText(
            f"●  Recording mouse movement   {minutes:02}:{seconds:02}   ·   Return here to stop"
        )

    def _save(self):
        style, edition, spec = (
            self.style_box.currentText().lower(),
            self.edition.value(),
            self._spec(),
        )
        stem = self.source.stem if self.source else "demo"
        name, _ = QFileDialog.getSaveFileName(
            self, "Export print", f"{stem}_{style}_{edition}.png", "PNG (*.png)"
        )
        if name:

            def export():
                image = render(self.selection, style, spec, edition=edition)
                return save_png(image, Path(name), spec.dpi)

            self._run(
                "Rendering print…", export, lambda path: self.status.setText(f"Saved  /  {path}")
            )

    def closeEvent(self, event):
        if self.job is not None:
            if self.stopping is not None:
                self.stopping.set()
            self.closing = True
            self.status.setText("Finishing work before closing…")
            event.ignore()
        else:
            event.accept()


def start():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    app.exec()


if __name__ == "__main__":
    start()
