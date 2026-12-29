"""App A: host the launch workflow until stopped. Launches are started from outside."""

import time

from launch_workflow import runtime


def main() -> None:
    runtime.start()
    print("Station ready. Ctrl+C to stop.", flush=True)
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        runtime.shutdown()


if __name__ == "__main__":
    main()
