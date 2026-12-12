#!/usr/bin/env -S PYTHONPATH=../../../tools/extract-utils python3
#
# SPDX-FileCopyrightText: The LineageOS Project
# SPDX-License-Identifier: Apache-2.0
#

import os

from extract_utils.fixups_blob import (
    blob_fixup,
    blob_fixups_user_type,
)
from extract_utils.utils import run_cmd
from extract_utils.main import (
    ExtractUtils,
    ExtractUtilsModule,
)

namespace_imports = [
    'device/samsung/universal2100-common',
    'hardware/samsung',
    'hardware/samsung_slsi-linaro/exynos',
    'hardware/samsung_slsi-linaro/graphics',
    'vendor/samsung/universal2100-common',
]

def set_soname(soname: str):
    # hardware/samsung (lineage-24.0) installs its own
    # libsamsungSoundbooster_plus.so, so the blob is shipped as *_sec.so
    # (see audio_effects.xml) and its DT_SONAME must match that file name.
    def impl(ctx, file, file_path, *args, **kwargs):
        patchelf = os.path.join(
            os.path.dirname(os.path.realpath(__file__)),
            '../../../prebuilts/extract-tools/linux-x86/bin/patchelf-0_18',
        )
        run_cmd([patchelf, '--set-soname', soname, file_path])

    return impl


blob_fixups: blob_fixups_user_type = {
    (
        'vendor/lib/soundfx/libsamsungSoundbooster_plus.so',
        'vendor/lib64/soundfx/libsamsungSoundbooster_plus.so',
    ): blob_fixup()
        .call(set_soname('libsamsungSoundbooster_plus_sec.so'), need_tmp_dir=False),
    'vendor/lib64/libexynoscamera3.so': blob_fixup()
        # NOP SecCameraIPCtoRIL::enable m_sendRequest()
        .sig_replace('14 00 00 94 0A 00 00 14', '1F 20 03 D5 0A 00 00 14')
        # NOP SecCameraIPCtoRIL::disable m_sendRequest()
        .sig_replace('A8 FF FF 97 0A 00 00 14', '1F 20 03 D5 0A 00 00 14')
        # Force RAW available on all cameras
        .sig_replace(
            '28 45 97 52 00 68 68 38 C0 03 5F D6',
            '20 00 80 52 1F 20 03 D5 C0 03 5F D6'
        )
        .add_needed('libshim_camera.so'),
    'vendor/lib64/libvdis_core.so': blob_fixup()
        .add_needed('libsensorndkbridge_shim.so')
        .add_needed('libutils-v32.so'),
    (
        'vendor/lib/sensors.sensorhub.so',
        'vendor/lib64/sensors.sensorhub.so',
    ): blob_fixup()
        .add_needed('libutils-v32.so')
        .remove_needed('libhidltransport.so')
        .binary_regex_replace(b'_ZN7android6Thread3runEPKcim', b'_ZN7utils326Thread3runEPKcim'),
   (
       'vendor/lib/libaudioproxy2.so',
       'vendor/lib64/libaudioproxy2.so',
   ): blob_fixup()
        .remove_needed('libhwbinder.so')
        .replace_needed('libaudioroute.so', 'libaudioroute_exynos2100.so')
        .replace_needed('libtinyalsa.so', 'libtinyalsa_exynos2100.so'),
    'vendor/lib/hw/audio.primary.exynos2100.so': blob_fixup()
        .replace_needed('libaudioroute.so', 'libaudioroute_exynos2100.so'),
} # fmt: skip

module = ExtractUtilsModule(
    'o1s',
    'samsung',
    namespace_imports=namespace_imports,
    blob_fixups=blob_fixups,
)

if __name__ == '__main__':
    utils = ExtractUtils.device_with_common(
        module, 'universal2100-common', module.vendor
    )
    utils.run()
