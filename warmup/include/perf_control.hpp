#pragma once
// Optional perf stat control. Without LAB_PERF_CONTROL/LAB_PERF_ACK this is inert.
// POSIX pipes also allow protocol smoke tests on the authoring host.
#include <cerrno>
#include <cstdlib>
#include <cstring>
#include <fcntl.h>
#include <poll.h>
#include <stdexcept>
#include <string>
#include <unistd.h>

namespace lab {
class PerfControl {
    int control_ = -1;
    int ack_ = -1;
public:
    PerfControl() {
        const char* control = std::getenv("LAB_PERF_CONTROL");
        const char* ack = std::getenv("LAB_PERF_ACK");
        if (!control && !ack) return;
        if (!control || !ack) throw std::runtime_error("both perf pipe paths are required");
        control_ = open(control, O_RDWR | O_CLOEXEC);
        ack_ = open(ack, O_RDWR | O_CLOEXEC);
        if (control_ < 0 || ack_ < 0) throw std::runtime_error("cannot open perf control pipes");
    }
    ~PerfControl() {
        if (control_ >= 0) close(control_);
        if (ack_ >= 0) close(ack_);
    }
    PerfControl(const PerfControl&) = delete;
    PerfControl& operator=(const PerfControl&) = delete;
    void command(const char* command) {
        if (control_ < 0) return;
        size_t remaining = std::strlen(command);
        while (remaining) {
            ssize_t count = write(control_, command, remaining);
            if (count < 0 && errno == EINTR) continue;
            if (count <= 0) throw std::runtime_error("perf command write failed");
            command += count;
            remaining -= size_t(count);
        }
        std::string response;
        while (response.size() < 32) {
            pollfd descriptor{ack_, POLLIN, 0};
            int ready;
            do { ready = poll(&descriptor, 1, 10000); } while (ready < 0 && errno == EINTR);
            if (ready <= 0) throw std::runtime_error("perf acknowledgement timed out or failed");
            char ch;
            ssize_t count = read(ack_, &ch, 1);
            if (count < 0 && errno == EINTR) continue;
            if (count != 1) throw std::runtime_error("perf acknowledgement read failed");
            // Some perf versions write sizeof("ack\n"), including the trailing
            // NUL. It remains after the previous newline; skip it before the
            // next acknowledgement. Also accept versions that omit the NUL.
            if (ch == '\0' && response.empty()) continue;
            if (ch == '\n') {
                if (response != "ack") throw std::runtime_error("unexpected perf acknowledgement");
                return;
            }
            response += ch;
        }
        throw std::runtime_error("invalid perf acknowledgement");
    }
};
inline PerfControl& perf_control() { static PerfControl control; return control; }
} // namespace lab
