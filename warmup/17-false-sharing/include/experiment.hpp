#pragma once
#include "../../include/runner.hpp"
#ifdef __linux__
#include <pthread.h>
#include <sched.h>
#endif

// LAB_WORKER_CPUS=2,4 pins worker 0 to CPU 2 and worker 1 to CPU 4.
// Select these IDs from the allowed topology, not from the example numbers.
inline void pin_worker(int worker) {
    const char* specification = std::getenv("LAB_WORKER_CPUS");
    if (!specification) return;
#ifdef __linux__
    std::string remaining = specification;
    for (int i = 0; i < worker; ++i) {
        auto comma = remaining.find(',');
        if (comma == std::string::npos) throw std::runtime_error("one CPU required per worker");
        remaining.erase(0, comma + 1);
    }
    int cpu = std::stoi(remaining.substr(0, remaining.find(',')));
    if (cpu < 0 || cpu >= CPU_SETSIZE) throw std::runtime_error("worker CPU out of range");
    cpu_set_t allowed, chosen;
    if (sched_getaffinity(0, sizeof(allowed), &allowed) || !CPU_ISSET(cpu, &allowed))
        throw std::runtime_error("worker CPU outside allowed affinity mask");
    CPU_ZERO(&chosen);
    CPU_SET(cpu, &chosen);
    if (pthread_setaffinity_np(pthread_self(), sizeof(chosen), &chosen))
        throw std::runtime_error("worker affinity failed");
#else
    (void)worker;
    throw std::runtime_error("explicit worker affinity requires Linux");
#endif
}
