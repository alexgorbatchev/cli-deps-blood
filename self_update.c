// SPDX-License-Identifier: MIT
// Locating and replacing the running executable has no standard library binding.
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/types.h>
#if defined(__APPLE__)
#include <mach-o/dyld.h>
#elif !defined(_WIN32)
#include <unistd.h>
#endif

// Writes the canonical path of the running executable and returns its length, or -1.
long long cli_deps_executable(unsigned char *out, size_t capacity) {
#if defined(_WIN32)
    (void)out;
    (void)capacity;
    errno = ENOSYS;
    return -1;
#else
    char raw[8192];
#if defined(__APPLE__)
    uint32_t size = sizeof raw;
    if (_NSGetExecutablePath(raw, &size) != 0) {
        errno = ENAMETOOLONG;
        return -1;
    }
#else
    ssize_t read = readlink("/proc/self/exe", raw, sizeof raw - 1);
    if (read < 0) return -1;
    raw[read] = '\0';
#endif
    char *resolved = realpath(raw, NULL);
    if (resolved == NULL) return -1;
    size_t length = strlen(resolved);
    if (length > capacity) {
        free(resolved);
        errno = ENAMETOOLONG;
        return -1;
    }
    memcpy(out, resolved, length);
    free(resolved);
    return (long long)length;
#endif
}

// Gives the staged file the permissions of the target and renames it over the target.
int cli_deps_replace(const unsigned char *staged, size_t staged_len,
                     const unsigned char *target, size_t target_len) {
#if defined(_WIN32)
    (void)staged;
    (void)staged_len;
    (void)target;
    (void)target_len;
    errno = ENOSYS;
    return -1;
#else
    char from[8192];
    char to[8192];
    if (staged_len >= sizeof from || target_len >= sizeof to) {
        errno = ENAMETOOLONG;
        return -1;
    }
    memcpy(from, staged, staged_len);
    from[staged_len] = '\0';
    memcpy(to, target, target_len);
    to[target_len] = '\0';
    struct stat current;
    if (stat(to, &current) != 0) return -1;
    if (chmod(from, current.st_mode & 07777) != 0) return -1;
    return rename(from, to);
#endif
}
