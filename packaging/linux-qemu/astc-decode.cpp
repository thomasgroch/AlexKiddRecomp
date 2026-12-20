// Linux fallback for GPUs and Vulkan drivers without native ASTC support.
#define ASTCENC_DYNAMIC_LIBRARY
#include <astcenc.h>
#include <cstdio>
#include <cstring>
#include <mutex>
#include <vector>

extern "C" bool linux_decode_astc(unsigned bw, unsigned bh, bool srgb,
                                  const uint8_t *src, size_t pitch,
                                  uint32_t w, uint32_t h, uint32_t slices, uint8_t *dst) {
    static std::mutex mutex;
    static astcenc_context *contexts[13][13][2]{};
    if (bw < 4 || bw > 12 || bh < 4 || bh > 12 || !w || !h || !slices) return false;
    const size_t row = ((size_t(w) + bw - 1) / bw) * 16;
    const size_t rows = (size_t(h) + bh - 1) / bh;
    if (pitch < row) return false;

    std::lock_guard<std::mutex> lock(mutex);
    auto &context = contexts[bw][bh][srgb];
    if (!context) {
        astcenc_config config{};
        auto status = astcenc_config_init(srgb ? ASTCENC_PRF_LDR_SRGB : ASTCENC_PRF_LDR,
                                          bw, bh, 1, ASTCENC_PRE_FASTEST, ASTCENC_FLG_DECOMPRESS_ONLY, &config);
        if (status != ASTCENC_SUCCESS || astcenc_context_alloc(&config, 1, &context) != ASTCENC_SUCCESS)
            return false;
        std::fprintf(stderr, "[dm] [vk] ASTC %ux%u %s decoded in software\n", bw, bh, srgb ? "sRGB" : "linear");
    }
    astcenc_swizzle swizzle{ASTCENC_SWZ_R, ASTCENC_SWZ_G, ASTCENC_SWZ_B, ASTCENC_SWZ_A};
    std::vector<uint8_t> packed(pitch == row ? 0 : row * rows);
    for (uint32_t z = 0; z < slices; ++z) {
        const uint8_t *blocks = src + z * pitch * rows;
        if (!packed.empty()) {
            for (size_t y = 0; y < rows; ++y)
                std::memcpy(packed.data() + y * row, blocks + y * pitch, row);
            blocks = packed.data();
        }
        void *plane = dst + size_t(z) * w * h * 4;
        astcenc_image image{w, h, 1, ASTCENC_TYPE_U8, &plane};
        const auto status = astcenc_decompress_image(context, blocks, row * rows, &image, &swizzle, 0);
        astcenc_decompress_reset(context);
        if (status != ASTCENC_SUCCESS) return false;
    }
    return true;
}
