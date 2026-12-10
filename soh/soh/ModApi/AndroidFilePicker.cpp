#ifdef __ANDROID__
#include "AndroidFilePicker.h"
#include <SDL2/SDL.h>
#include <jni.h>
#include <condition_variable>
#include <mutex>

namespace {
std::mutex sMutex;
std::condition_variable sReady;
bool sPending = false;
std::string sPath;
}

extern "C" JNIEXPORT void JNICALL Java_com_dishii_soh_MainActivity_nativeModFileSelected(
    JNIEnv* env, jobject, jstring path) {
    std::lock_guard<std::mutex> lock(sMutex);
    sPath.clear();
    if (path != nullptr) {
        const char* utf = env->GetStringUTFChars(path, nullptr);
        if (utf != nullptr) {
            sPath = utf;
            env->ReleaseStringUTFChars(path, utf);
        }
    }
    sPending = false;
    sReady.notify_one();
}

std::string Android_PickModFile(const std::string& title) {
    auto* env = static_cast<JNIEnv*>(SDL_AndroidGetJNIEnv());
    auto activity = static_cast<jobject>(SDL_AndroidGetActivity());
    if (env == nullptr || activity == nullptr) {
        return {};
    }
    jclass cls = env->GetObjectClass(activity);
    jmethodID picker = env->GetMethodID(cls, "openModFilePicker", "(Ljava/lang/String;)V");
    {
        std::lock_guard<std::mutex> lock(sMutex);
        // File services are synchronous; do not replace an outstanding request.
        if (sPending) {
            env->DeleteLocalRef(cls);
            env->DeleteLocalRef(activity);
            return {};
        }
        sPending = true;
        sPath.clear();
    }
    jstring heading = env->NewStringUTF(title.c_str());
    if (picker != nullptr && heading != nullptr && !env->ExceptionCheck()) {
        env->CallVoidMethod(activity, picker, heading);
    }
    bool failed = picker == nullptr || heading == nullptr || env->ExceptionCheck();
    if (env->ExceptionCheck()) {
        env->ExceptionClear();
    }
    if (heading != nullptr) {
        env->DeleteLocalRef(heading);
    }
    env->DeleteLocalRef(cls);
    env->DeleteLocalRef(activity);
    std::unique_lock<std::mutex> lock(sMutex);
    if (failed) {
        sPending = false;
        return {};
    }
    sReady.wait(lock, [] { return !sPending; });
    return sPath;
}
#endif
