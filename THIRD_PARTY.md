# Inputs and source references

Firmware is downloaded from the pinned Google OTA URL in `profile.json` and
is not included in Git. Magisk is downloaded from its official GitHub release;
its upstream license is [GPL-3.0](https://github.com/topjohnwu/Magisk/blob/master/LICENSE).
Magisk images and APKs are excluded from this repository.

`modules/onn-plex-fel-2026.12.18.1.zip` is [krishabang](https://github.com/krishabang)'s Plex module, bundled unchanged from its
[release](https://github.com/krishabang/onn-plex-fel/releases/tag/v2026.12.18.1). It is licensed GPL-2.0-or-later;
its source is in [krishabang/onn-plex-fel](https://github.com/krishabang/onn-plex-fel/tree/v2026.12.18.1).

VLC FEL, Kodi FEL and Felo are [signde](https://github.com/signde)'s builds. They are downloaded from signde's GitHub
releases when you choose to install them and are not included here. Their sources are in
[vlc-fel-android](https://github.com/signde/vlc-fel-android), [xbmc](https://github.com/signde/xbmc) and
[silo-android](https://github.com/signde/silo-android).

The native helpers use Linux's TEE userspace ioctl interface and Android's
system property interface. They implement the AVB protocol described in the
[OP-TEE AVB header](https://github.com/OP-TEE/optee_os/blob/master/ta/avb/include/ta_avb.h).
No OP-TEE implementation is bundled. Android NDK and platform-tools are external
build/runtime requirements and are not redistributed here.

`tools/extract_full_ota.py` is our small standard-library full-OTA extractor.
Its protobuf fields follow AOSP's
[update metadata schema](https://android.googlesource.com/platform/system/update_engine/+/refs/heads/android14-release/update_metadata.proto).
The local workflow, helper sources and tests were developed for this project.
No open-source license is granted for those files.

`tools/extract_dsu_ota.py` applies the same verified full-payload extraction to
the larger system/product partitions. The EROFS metadata reader follows the
[erofs-utils v1.7.1 disk structures](https://kernel.googlesource.com/pub/scm/linux/kernel/git/xiang/erofs-utils/+/refs/tags/v1.7.1/include/erofs_fs.h).
The external `mkfs.erofs`, `fsck.erofs` and `secilc` executables are host
dependencies, not redistributed binaries in this repository.

The offline DSU builder downloads the pinned AOSP Android 14
[avbtool.py](https://android.googlesource.com/platform/external/avb/+/android-14.0.0_r1/avbtool.py)
into ignored cache storage. Its upstream source includes its Apache 2.0 license.
No production signing key is included or claimed. The DSU image uses an unsigned
AVB hash-tree footer on the unlocked, measured firmware.

The single-use DSU review follows the shipping first-stage init and AOSP
[DSU architecture](https://source.android.com/docs/core/ota/dynamic-system-updates).
The update-preference command uses Android's
[OTA_DISABLE_AUTOMATIC_UPDATE setting](https://android.googlesource.com/platform/frameworks/base/+/android-14.0.0_r1/core/java/android/provider/Settings.java).
