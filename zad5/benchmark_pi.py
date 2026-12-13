import re
import subprocess
import sys
from pathlib import Path

import matplotlib.pyplot as plt


STEP_COUNTS = [100_000_000, 1_000_000_000, 3_000_000_000]
THREAD_COUNTS = list(range(1, 51))
TIME_PATTERN = re.compile(r"Czas obliczen:\s*([0-9]+(?:\.[0-9]+)?)\s*s")


def find_executable(script_dir: Path) -> Path | None:
    """Szuka zbudowanego pliku .exe projektu w typowych folderach Visual Studio."""
    candidates = [
        script_dir / "x64" / "Release" / "zad5.exe",
        script_dir.parent / "x64" / "Release" / "zad5.exe",
        script_dir / "Release" / "zad5.exe",
        script_dir.parent / "Release" / "zad5.exe",
        script_dir / "x64" / "Debug" / "zad5.exe",
        script_dir.parent / "x64" / "Debug" / "zad5.exe",
        script_dir / "Debug" / "zad5.exe",
        script_dir.parent / "Debug" / "zad5.exe",
    ]
    for path in candidates:
        if path.is_file():
            return path

    search_roots = [script_dir, script_dir.parent]
    for root in search_roots:
        if root.exists():
            matches = list(root.rglob("zad5.exe"))
            if matches:
                matches.sort(key=lambda p: p.stat().st_mtime, reverse=True)
                return matches[0]

    return None


def run_benchmark(executable: Path, steps: int, threads: int) -> float:
    """Uruchamia program C++ i zwraca czas obliczeń w sekundach."""
    user_input = f"{steps}\n{threads}\n"
    completed = subprocess.run(
        [str(executable)],
        input=user_input,
        text=True,
        capture_output=True,
        check=True,
    )

    match = TIME_PATTERN.search(completed.stdout)
    if not match:
        raise RuntimeError(
            f"Nie udało się odczytać czasu dla steps={steps}, threads={threads}.\n"
            f"Wyjście programu:\n{completed.stdout}"
        )

    return float(match.group(1))


def main() -> None:
    script_dir = Path(__file__).resolve().parent
    exe_path = find_executable(script_dir)

    if exe_path is None:
        print(
            "Błąd: nie znaleziono pliku zad5.exe.\n"
            "Najpierw zbuduj projekt w Visual Studio (np. w trybie Release: Ctrl + Shift + B).",
            file=sys.stderr,
        )
        sys.exit(1)

    print(f"Używam pliku wykonywalnego: {exe_path}")

    results: dict[int, list[float]] = {steps: [] for steps in STEP_COUNTS}
    total_runs = len(STEP_COUNTS) * len(THREAD_COUNTS)
    current_run = 0

    for steps in STEP_COUNTS:
        for threads in THREAD_COUNTS:
            current_run += 1
            elapsed = run_benchmark(exe_path, steps, threads)
            results[steps].append(elapsed)
            print(
                f"[{current_run}/{total_runs}] "
                f"podziały={steps:,}, wątki={threads:2d} -> {elapsed:.6f} s"
            )

    plt.figure(figsize=(10, 6))

    for steps in STEP_COUNTS:
        plt.plot(
            THREAD_COUNTS,
            results[steps],
            marker="o",
            markersize=3.5,
            linewidth=1.5,
            label=f"N = {steps:,}".replace(",", " "),
        )

    plt.title("Czas obliczeń liczby PI w zależności od liczby wątków")
    plt.xlabel("Liczba wątków")
    plt.ylabel("Czas obliczeń [s]")
    plt.xticks(range(1, 51, 2))
    plt.xlim(1, 50)
    plt.ylim(bottom=0)
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.legend(title="Liczba podziałów")
    plt.tight_layout()

    output_plot = script_dir / "czas_obliczen_pi.png"
    plt.savefig(output_plot, dpi=300)
    print(f"\nWykres zapisano w: {output_plot}")
    plt.show()


if __name__ == "__main__":
    main()