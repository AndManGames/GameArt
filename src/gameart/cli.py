import argparse
from pathlib import Path

from gameart.api import draw_mouse_tracks, record_mouse, start_gui
from gameart.draw.art import STYLES, render
from gameart.printing import FORMATS, Print, save_png
from gameart.session import demo_session


def main(argv: list[str] | None = None):
    parser = argparse.ArgumentParser(prog="gameart", description="Turn mouse movement into prints.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("start_gui", aliases=["studio"], help="open the desktop studio")
    record = commands.add_parser("record", help="record mouse positions until Ctrl+C")
    record.add_argument("-o", "--output", type=Path, help="new .csv file")
    record.add_argument("--fps", type=int, default=60, help="samples per second (default: 60)")
    record.add_argument("--seconds", type=float, help="stop after this many seconds")
    record.add_argument(
        "--raw", action="store_true", help="relative input for locked cursors (Windows)"
    )
    draw = commands.add_parser("draw", help="render a CSV to a print-ready PNG")
    draw.add_argument("source", nargs="?", type=Path, help="path to a GameArt CSV")
    draw.add_argument(
        "--csv-file", "--csv_file", "--csv_file_path", type=Path, help=argparse.SUPPRESS
    )
    draw.add_argument(
        "--trim",
        type=float,
        nargs=2,
        default=(0, 0),
        metavar=("START", "END"),
        help="seconds to discard from the start and end, e.g. --trim 5 3",
    )
    demo = commands.add_parser("demo", help="render a synthetic session without recording")
    for sub in (draw, demo):
        sub.add_argument(
            "-o", "--output", type=Path, help="destination .png (replaces existing file)"
        )
        sub.add_argument("--style", choices=STYLES, default="aurora")
        sub.add_argument("--edition", type=int, default=1, help="reproducible variation, 1–99")
        size = sub.add_mutually_exclusive_group()
        size.add_argument("--size", choices=FORMATS, default="60x40", help="paper size or cm")
        size.add_argument("--mm", nargs=2, type=float, metavar=("WIDTH", "HEIGHT"))
        sub.add_argument("--portrait", action="store_true", help="put the longer edge vertically")
        sub.add_argument("--dpi", type=int, default=300)
        sub.add_argument(
            "--wrap-mm", type=float, default=0, help="extra mirrored edge on all sides"
        )
    args = parser.parse_args(argv)
    try:
        if args.command in ("studio", "start_gui"):
            return start_gui()
        if args.command == "record":
            print("Recording mouse movement. Press Ctrl+C to stop.", flush=True)
            print(record_mouse(args.output, fps=args.fps, seconds=args.seconds, raw=args.raw))
            return
        w, h = args.mm or FORMATS[args.size]
        if args.portrait and w > h:
            w, h = h, w
        spec = Print(w, h, args.dpi, args.wrap_mm)
        if args.command == "demo":
            name = f"gameart_demo_{args.style}_{args.edition}.png"
            image = render(demo_session(), args.style, spec, edition=args.edition)
            path = save_png(image, args.output or Path(name), spec.dpi)
        else:
            if bool(args.source) == bool(args.csv_file):
                draw.error("Provide one CSV recording.")
            path = draw_mouse_tracks(
                args.source or args.csv_file,
                output=args.output,
                style=args.style,
                spec=spec,
                edition=args.edition,
                trim=args.trim,
            )
        print(f"{path}  |  {spec.size[0]} x {spec.size[1]} px  |  {spec.dpi} dpi  |  sRGB")
    except (OSError, ValueError, RuntimeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
