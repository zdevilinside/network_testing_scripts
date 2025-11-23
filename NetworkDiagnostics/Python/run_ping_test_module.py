import subprocess
import time
import statistics
import platform
from pathlib import Path
from colorama import Fore, Style, init as colorama_init

# Initialize colorama (Windows needs this)
colorama_init(autoreset=True)

# --- Logging Utility ---
def write_log_entry(message: str, log_path: Path, color: str = "White"):
    color_map = {
        "Red": Fore.RED,
        "Green": Fore.GREEN,
        "Yellow": Fore.YELLOW,
        "Cyan": Fore.CYAN,
        "Gray": Fore.LIGHTBLACK_EX,
        "White": Fore.WHITE
    }
    color_code = color_map.get(color, Fore.WHITE)
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    entry = f"{timestamp} | {message}"
    print(f"{color_code}{entry}{Style.RESET_ALL}")
    with log_path.open("a", encoding="utf-8") as f:
        f.write(entry + "\n")

# --- Platform-Aware Ping Command ---
def get_ping_command(target: str, timeout_ms: int):
    system = platform.system()
    if system == "Windows":
        return ["ping", target, "-n", "1", "-w", str(timeout_ms)]
    else:
        timeout_sec = str(round(timeout_ms / 1000, 2))
        return ["ping", "-c", "1", "-W", timeout_sec, target]

# --- Main Diagnostic Function ---
def run_ping_test(target: str,
                  count: int = 4,
                  delay_ms: int = 1000,
                  log_path: Path = Path("ping_log.txt")):

    write_log_entry("--- Ping Test ---", log_path, color="Cyan")
    write_log_entry(f"Pinging {target} with 32 bytes of data:", log_path, color="Gray")

    latencies = []
    success_count = 0

    for i in range(count):
        cmd = get_ping_command(target, delay_ms)
        try:
            result = subprocess.run(cmd,
                                    capture_output=True,
                                    text=True,
                                    shell=False)
            output = result.stdout

            if "Reply from" in output or "bytes from" in output:
                # parse latency
                latency_part = next(
                    (p for p in output.split() if p.startswith("time=") or p.startswith("time<")),
                    "time=0ms"
                )
                latency = float(latency_part.replace("time=", "").replace("time<", "").replace("ms", ""))
                latencies.append(latency)
                success_count += 1

                # parse TTL
                ttl_part = next(
                    (p for p in output.split() if p.upper().startswith("TTL=")),
                    "TTL=?"
                )
                ttl = ttl_part.split("=")[1]

                msg = f"Reply from {target}: bytes=32 time={latency}ms TTL={ttl}"
                write_log_entry(msg, log_path, color="Green")
            else:
                write_log_entry("Request timed out.", log_path, color="Red")

        except Exception as e:
            write_log_entry(f"Ping failed with exception: {e}", log_path, color="Red")

        time.sleep(delay_ms / 1000)

    # Summarize
    loss = count - success_count
    loss_pct = round((loss / count) * 100, 2) if count else 0
    avg = round(statistics.mean(latencies), 2) if latencies else "N/A"
    jitter = (
        round(statistics.mean(abs(latencies[i] - latencies[i - 1])
              for i in range(1, len(latencies))), 2)
        if len(latencies) > 1 else "N/A"
    )
    min_lat = round(min(latencies), 2) if latencies else "N/A"
    max_lat = round(max(latencies), 2) if latencies else "N/A"

    write_log_entry(f"\nPing statistics for {target}:", log_path, color="Cyan")
    write_log_entry(f"    Packets: Sent={count}, Received={success_count}, Lost={loss} ({loss_pct}% loss)",
                    log_path, color="Gray")
    write_log_entry(f"    Min={min_lat}ms, Max={max_lat}ms, Avg={avg}ms, Jitter={jitter}ms",
                    log_path, color="Yellow")

    return {
        "Target": target,
        "Sent": count,
        "Received": success_count,
        "Lost": loss,
        "LossPercent": loss_pct,
        "MinLatency": min_lat,
        "MaxLatency": max_lat,
        "AverageLatency": avg,
        "Jitter": jitter,
        "Latencies": latencies
    }

# --- ENTRY POINT ---
if __name__ == "__main__":
    log_file = Path(__file__).with_suffix(".log")
    try:
        results = run_ping_test("8.8.8.8", count=5, delay_ms=500, log_path=log_file)
        # you can inspect results dict here or extend with more logic
    except Exception as exc:
        write_log_entry(f"Fatal error in ping test: {exc}", log_file, color="Red")
    finally:
        # Pause when double-clicking
        input("\nPress Enter to exit...")
