# Android NEI-Store checks

Run against the matching current Android build, using the existing SDK, NDK,
JDK and native dependency cache:

```sh
python3 tests/android_store/run.py --apk /path/to/preview.apk \
  --scratch /path/to/work/android-store-check --serial DEVICE_SERIAL
```

The runner uses a dedicated `/data/local/tmp` folder and removes it afterwards.
It does not install the APK, call a mod's initialization entry point, or change
the running game's files. Network requests read the public signed catalog and
one small published package using the real Android HTTPS implementation.

Checks include transport limits/redirects/TLS errors/timeouts/cancellation,
signed catalog verification and tamper rejection, streamed package hashes,
ARM64 and portable archive acceptance, desktop/malformed package rejection,
and the production download/staging function with deterministic transport
failures. The pipeline fixture substitutes transport and records mutation
calls; production verification and staging logic are extracted from source.

After installation, also check Network → NEI-Store: catalog loading, cards,
readable error messages, refresh, and bundled Missing Link shown as included
without update/disable/remove controls. Installing a desktop-only sample must
leave no pending or partial package. Preserve the player's save and preferences.
