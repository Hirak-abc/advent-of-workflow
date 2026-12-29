"""App B: host fuel-sleigh until stopped."""

import time

from hangar_activities import runtime


def main() -> None:
    runtime.start()
    print("Hangar open. Ctrl+C to stop.", flush=True)
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        runtime.shutdown()


if __name__ == "__main__":
    main()
