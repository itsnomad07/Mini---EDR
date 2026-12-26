from threading import Thread

from .file_monitor import monitor_files
from .network_monitor import monitor_network
from .process_monitor import monitor_processes


def main():
    print("MiniEDR Phase 2 Agent started.")

    monitors = [
        ("process", monitor_processes),
        ("network", monitor_network),
        ("file", monitor_files),
    ]

    threads = []

    for name, target in monitors:
        thread = Thread(target=target, name=f"{name}-monitor", daemon=True)
        thread.start()
        threads.append(thread)

    for thread in threads:
        thread.join()


if __name__ == "__main__":
    main()
