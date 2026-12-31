from io import BytesIO

import numpy as np
import pytest
from PIL import Image, ImageCms

from gameart.cli import main
from gameart.draw.art import STYLES, render
from gameart.draw.geometry import compose
from gameart.printing import Print, mirror_edges, save_png
from gameart.session import Session, demo_session, load_session


def test_300_dpi_poster_and_canvas_dimensions():
    poster = Print()
    assert poster.size == (7087, 4724)
    canvas = Print(wrap_mm=30)
    assert canvas.face == poster.face
    assert canvas.size == (7795, 5432)
    assert Print(210, 297).size == (2480, 3508)
    with pytest.raises(ValueError, match="megapixels"):
        Print(841, 594, 600)
    with pytest.raises(ValueError, match="wrap"):
        Print(wrap_mm=-5)


def test_wrap_matches_symmetric_padding_including_corners():
    pixels = np.arange(60, dtype=np.uint8).reshape((4, 5, 3))
    result = mirror_edges(Image.fromarray(pixels), 2)
    expected = np.pad(pixels, ((2, 2), (2, 2), (0, 0)), mode="symmetric")
    np.testing.assert_array_equal(result, expected)


@pytest.mark.parametrize("style", STYLES)
def test_render_is_deterministic_with_visible_detail(style):
    session = demo_session()
    first = render(session, style, preview=480)
    second = render(session, style, preview=480)
    assert first.size == (480, 320)
    assert first.mode == "RGB"
    assert first.tobytes() == second.tobytes()
    assert np.asarray(first.convert("L")).std() > 15
    assert first.tobytes() != render(session, style, preview=480, edition=2).tobytes()


def test_long_session_uses_all_visits_but_bounded_detail():
    clock = np.arange(432_000) / 60
    points = np.column_stack([np.cos(clock), np.sin(2 * clock)])
    scene = compose(Session(points, clock, clock), (600, 400))
    assert len(scene.points) == len(clock)
    assert 1 < len(scene.strokes) <= 12
    assert sum(map(len, scene.strokes)) < 10_000
    assert np.isfinite(np.asarray(scene.field)).all()


def test_one_hz_sampling_draws_sweeps_but_skips_long_gaps():
    clock = np.array([0, 1, 2, 60, 61], dtype=float)
    points = np.column_stack((np.arange(len(clock)), np.zeros_like(clock)))
    scene = compose(Session(points, clock, clock), (600, 400))
    assert len(scene.strokes) == 2
    assert scene.strokes[0][-1, 0] < scene.strokes[1][0, 0]


def test_stationary_session_has_actionable_error(tmp_path):
    path = tmp_path / "still.csv"
    path.write_text("x-position,y-position\n1,2\n1,2\n")
    with pytest.raises(ValueError, match="No movement"):
        render(load_session(path))


def test_cli_legacy_path_print_metadata_and_no_source_leak(tmp_path):
    source = tmp_path / "private.csv"
    source.write_text("x-position,y-position\n1,2\n7,3\n")
    target = tmp_path / "prints" / "test.png"
    main(
        [
            "draw",
            "--csv_file_path",
            str(source),
            "--mm",
            "80",
            "60",
            "--portrait",
            "--dpi",
            "150",
            "--wrap-mm",
            "3",
            "-o",
            str(target),
        ]
    )
    with Image.open(target) as image:
        assert image.size == Print(60, 80, 150, 3).size
        assert image.info["dpi"] == pytest.approx((150, 150), abs=0.02)
        profile = ImageCms.ImageCmsProfile(BytesIO(image.info["icc_profile"]))
        assert "srgb" in ImageCms.getProfileDescription(profile).lower()
        assert not image.text


def test_failed_export_preserves_original(monkeypatch, tmp_path):
    target = tmp_path / "print.png"
    target.write_bytes(b"original")

    def fail(*args, **kwargs):
        raise OSError("out of space")

    monkeypatch.setattr(Image.Image, "save", fail)
    with pytest.raises(OSError):
        save_png(Image.new("RGB", (10, 10)), target, 300)
    assert target.read_bytes() == b"original"
    assert list(tmp_path.iterdir()) == [target]
