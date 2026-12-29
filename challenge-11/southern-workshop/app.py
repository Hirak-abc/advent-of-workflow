"""App B: host the workshop activities until stopped."""

import time

from workshop_activities import runtime


def main() -> None:
    runtime.start()
    print("Southern workshop open. Ctrl+C to stop.", flush=True)
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        runtime.shutdown()


if __name__ == "__main__":
    main()
