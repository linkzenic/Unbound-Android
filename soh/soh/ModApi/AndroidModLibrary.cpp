#ifdef __ANDROID__
#include "AndroidModLibrary.h"

#include <android/dlext.h>
#include <cerrno>
#include <cstdint>
#include <dlfcn.h>
#include <fcntl.h>
#include <linux/memfd.h>
#include <string>
#include <sys/syscall.h>
#include <unistd.h>

// Load the archive's native image through the Android linker. A sealed memfd
// avoids /tmp (absent on Android) and leaves no writable library behind in app
// storage. Keep the descriptor open until the linker finishes mapping it.
void* ModLoader_LoadAndroidLibrary(const std::vector<char>& image) {
    if (image.empty()) {
        return nullptr;
    }
    int descriptor = static_cast<int>(syscall(__NR_memfd_create, "unbound-mod", MFD_CLOEXEC | MFD_ALLOW_SEALING));
    if (descriptor < 0) {
        return nullptr;
    }
    size_t offset = 0;
    uint64_t hash = 1469598103934665603ULL;
    while (offset < image.size()) {
        const size_t remaining = image.size() - offset;
        const size_t count = remaining < 1024 * 1024 ? remaining : 1024 * 1024;
        ssize_t written = write(descriptor, image.data() + offset, count);
        if (written < 0 && errno == EINTR) {
            continue;
        }
        if (written <= 0) {
            close(descriptor);
            return nullptr;
        }
        for (ssize_t i = 0; i < written; ++i) {
            hash ^= static_cast<unsigned char>(image[offset + i]);
            hash *= 1099511628211ULL;
        }
        offset += static_cast<size_t>(written);
    }
    if (fcntl(descriptor, F_ADD_SEALS, F_SEAL_WRITE | F_SEAL_GROW | F_SEAL_SHRINK | F_SEAL_SEAL) < 0) {
        close(descriptor);
        return nullptr;
    }
    android_dlextinfo info = {};
    info.flags = ANDROID_DLEXT_USE_LIBRARY_FD;
    info.library_fd = descriptor;
    const std::string name = "unbound-mod-" + std::to_string(hash) + ".so";
    void* handle = android_dlopen_ext(name.c_str(), RTLD_NOW | RTLD_LOCAL, &info);
    close(descriptor);
    return handle;
}
#endif
