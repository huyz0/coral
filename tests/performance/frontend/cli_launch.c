// Linux fresh-process measurement. Child stdout and stderr go directly to
// the caller. The launcher opens its own report only after reaping the child.
#define _GNU_SOURCE
#include <errno.h>
#include <spawn.h>
#include <stdio.h>
#include <sys/resource.h>
#include <sys/wait.h>
#include <time.h>
extern char **environ;

static long long nanos(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t)) return -1;
    return t.tv_sec * 1000000000LL + t.tv_nsec;
}

static long micros(struct timeval t) {
    return t.tv_sec * 1000000L + t.tv_usec;
}

int main(int argc, char **argv) {
    if (argc != 4) return 2;
    struct rusage r;
    int status;
    pid_t pid, reaped;
    long long start = nanos();
    if (start < 0 || posix_spawn(&pid, argv[2], NULL, NULL, argv + 2, environ)) return 3;
    do {
        reaped = wait4(pid, &status, 0, &r);
    } while (reaped < 0 && errno == EINTR);
    long long stop = nanos();
    if (reaped != pid || !WIFEXITED(status) || stop <= start || r.ru_maxrss <= 0) return 4;
    FILE *out = fopen(argv[1], "wx");
    if (!out) return 5;
    int count = fprintf(out, "%lld %lld %ld %ld %ld %ld %ld %ld %ld %d\n",
                        start, stop, micros(r.ru_utime), micros(r.ru_stime), r.ru_maxrss,
                        r.ru_minflt, r.ru_majflt, r.ru_nvcsw, r.ru_nivcsw, WEXITSTATUS(status));
    return fclose(out) || count < 0 ? 6 : 0;
}
