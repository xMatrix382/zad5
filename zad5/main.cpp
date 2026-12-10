#include <chrono>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <thread>
#include <vector>

int main() {
    std::uint64_t num_steps = 0;
    std::size_t num_threads = 0;

    std::cout << "Podaj liczbe podzialow (np. 3000000000): ";
    if (!(std::cin >> num_steps) || num_steps == 0) {
        std::cerr << "Blad: liczba podzialow musi byc dodatnia.\n";
        return 1;
    }

    std::cout << "Podaj liczbe watkow: ";
    if (!(std::cin >> num_threads) || num_threads == 0) {
        std::cerr << "Blad: liczba watkow musi byc dodatnia.\n";
        return 1;
    }

    // Nie twórz więcej wątków niż liczba podziałów
    if (num_threads > num_steps) {
        num_threads = static_cast<std::size_t>(num_steps);
    }

    std::vector<std::thread> threads;
    threads.reserve(num_threads);

    // Wynik każdego wątku zapisujemy w osobnym elemencie wektora.
    // Ponieważ każdy wątek pisze wyłącznie do swojego indeksu i dopiero po join()
    // sumujemy je w wątku głównym, unikamy zarówno wyścigów danych, jak i false sharing.
    std::vector<double> partial_sums(num_threads, 0.0);

    const double h = 1.0 / static_cast<double>(num_steps);
    const std::uint64_t base_chunk = num_steps / num_threads;
    const std::uint64_t remainder = num_steps % num_threads;

    // --- Pomiar czasu samych obliczeń ---
    const auto start_time = std::chrono::steady_clock::now();

    std::uint64_t current_start = 0;
    for (std::size_t t = 0; t < num_threads; ++t) {
        const std::uint64_t chunk_size = base_chunk + (t < remainder ? 1 : 0);
        const std::uint64_t start_idx = current_start;
        const std::uint64_t end_idx = start_idx + chunk_size;
        current_start = end_idx;

        threads.emplace_back([&, t, start_idx, end_idx]() {
            // Lokalna zmienna w rejestrze / na stosie wątku — brak zapisów do wspólnej pamięci w pętli
            double local_sum = 0.0;
            for (std::uint64_t i = start_idx; i < end_idx; ++i) {
                const double x = (static_cast<double>(i) + 0.5) * h;
                local_sum += 4.0 / (1.0 + x * x);
            }
            partial_sums[t] = local_sum;
            });
    }

    for (auto& th : threads) {
        th.join();
    }

    double total_sum = 0.0;
    for (double s : partial_sums) {
        total_sum += s;
    }
    const double pi_approx = total_sum * h;

    const auto end_time = std::chrono::steady_clock::now();
    // --- Koniec pomiaru czasu ---

    const std::chrono::duration<double> elapsed_seconds = end_time - start_time;

    std::cout << std::fixed << std::setprecision(15)
        << "Przyblizona wartosc PI: " << pi_approx << "\n";
    std::cout << std::setprecision(6)
        << "Czas obliczen: " << elapsed_seconds.count() << " s\n";

    return 0;
}