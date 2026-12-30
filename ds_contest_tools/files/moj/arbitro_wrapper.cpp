#include <cerrno>
#include <csignal>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fcntl.h>
#include <string>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>

namespace dsct_moj_wrapper {

inline std::string trim_copy(const std::string& s) {
    size_t start = 0;
    while (start < s.size() && (s[start] == ' ' || s[start] == '\t' || s[start] == '\r' || s[start] == '\n')) {
        ++start;
    }
    size_t end = s.size();
    while (end > start && (s[end - 1] == ' ' || s[end - 1] == '\t' || s[end - 1] == '\r' || s[end - 1] == '\n')) {
        --end;
    }
    return s.substr(start, end - start);
}

inline std::string first_nonempty_line(const std::string& text) {
    size_t pos = 0;
    while (pos < text.size()) {
        size_t nl = text.find('\n', pos);
        std::string line = (nl == std::string::npos) ? text.substr(pos) : text.substr(pos, nl - pos);
        std::string trimmed = trim_copy(line);
        if (!trimmed.empty()) {
            return trimmed;
        }
        if (nl == std::string::npos) {
            break;
        }
        pos = nl + 1;
    }
    return "";
}

inline bool write_all(int fd, const char* data, size_t len) {
    size_t written = 0;
    while (written < len) {
        ssize_t n = write(fd, data + written, len - written);
        if (n < 0) {
            if (errno == EINTR) {
                continue;
            }
            return false;
        }
        written += static_cast<size_t>(n);
    }
    return true;
}

inline bool copy_file_to_moj_out(const char* src_path, const char* dst_path) {
    int src_fd = open(src_path, O_RDONLY);
    if (src_fd < 0) {
        return false;
    }
    int dst_fd = open(dst_path, O_WRONLY | O_CREAT | O_TRUNC, 0600);
    if (dst_fd < 0) {
        close(src_fd);
        return false;
    }
    char buf[8192];
    bool ok = true;
    for (;;) {
        ssize_t n = read(src_fd, buf, sizeof(buf));
        if (n < 0) {
            if (errno == EINTR) {
                continue;
            }
            ok = false;
            break;
        }
        if (n == 0) {
            break;
        }
        if (!write_all(dst_fd, buf, static_cast<size_t>(n))) {
            ok = false;
            break;
        }
    }
    close(src_fd);
    close(dst_fd);
    return ok;
}

inline bool file_has_content(const char* path) {
    struct stat st;
    if (stat(path, &st) != 0) {
        return false;
    }
    return st.st_size > 0;
}

}  // namespace dsct_moj_wrapper

int main(int argc, char** argv) {
    std::signal(SIGPIPE, SIG_IGN);

    if (argc < 2) {
        std::fprintf(stderr, "FAIL missing input file argument\n");
        return 1;
    }

    char tout_path[] = "/tmp/dsct_tout_XXXXXX";
    int tout_fd = mkstemp(tout_path);
    if (tout_fd < 0) {
        std::fprintf(stderr, "FAIL unable to create temporary tout file\n");
        return 1;
    }
    close(tout_fd);

    int err_pipe[2];
    if (pipe(err_pipe) != 0) {
        unlink(tout_path);
        std::fprintf(stderr, "FAIL unable to create stderr pipe\n");
        return 1;
    }

    pid_t pid = fork();
    if (pid < 0) {
        close(err_pipe[0]);
        close(err_pipe[1]);
        unlink(tout_path);
        std::fprintf(stderr, "FAIL fork failed\n");
        return 1;
    }

    if (pid == 0) {
        close(err_pipe[0]);
        if (dup2(err_pipe[1], STDERR_FILENO) < 0) {
            _exit(127);
        }
        close(err_pipe[1]);

        char* child_argv[4];
        child_argv[0] = argv[0];
        child_argv[1] = argv[1];
        child_argv[2] = tout_path;
        child_argv[3] = nullptr;

        return __dsct_interactor_main(3, child_argv);
    }

    close(err_pipe[1]);
    std::string child_err;
    char buf[4096];
    for (;;) {
        ssize_t n = read(err_pipe[0], buf, sizeof(buf));
        if (n < 0) {
            if (errno == EINTR) {
                continue;
            }
            break;
        }
        if (n == 0) {
            break;
        }
        child_err.append(buf, static_cast<size_t>(n));
    }
    close(err_pipe[0]);

    int status = 0;
    while (waitpid(pid, &status, 0) < 0) {
        if (errno != EINTR) {
            unlink(tout_path);
            std::fprintf(stderr, "FAIL waitpid failed\n");
            return 1;
        }
    }

    if (!child_err.empty()) {
        std::fwrite(child_err.data(), 1, child_err.size(), stderr);
        if (child_err.back() != '\n') {
            std::fputc('\n', stderr);
        }
    }

    auto finish_parent = [&](int code) -> int {
        unlink(tout_path);
        std::fflush(stderr);
        std::fflush(stdout);
        _exit(code);
    };

    if (!WIFEXITED(status)) {
        int sig = WIFSIGNALED(status) ? WTERMSIG(status) : -1;
        std::fprintf(stderr, "FAIL interactor terminated by signal %d\n", sig);
        return finish_parent(1);
    }

    int rc = WEXITSTATUS(status);
    if (rc != 0) {
        std::string first_line = dsct_moj_wrapper::first_nonempty_line(child_err);
        if (first_line.rfind("FAIL", 0) == 0) {
            return finish_parent(1);
        }
        if (first_line.empty()) {
            first_line = "wrong answer";
        }
        std::fprintf(stderr, "WRONG %s\n", first_line.c_str());
        return finish_parent(0);
    }

    const bool has_tout = dsct_moj_wrapper::file_has_content(tout_path);
    if (has_tout) {
        const char* moj_out = std::getenv("DSCT_MOJ_OUT");
        if (!moj_out || !moj_out[0]) {
            moj_out = "/tmp/out";
        }
        if (!dsct_moj_wrapper::copy_file_to_moj_out(tout_path, moj_out)) {
            std::fprintf(stderr, "FAIL unable to copy tout to %s\n", moj_out);
            return finish_parent(1);
        }
    } else {
        std::fprintf(stderr, "__DSCT_INTERACTOR_OK__\n");
    }

    return finish_parent(0);
}
