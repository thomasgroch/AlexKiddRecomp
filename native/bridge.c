#include "bridge.h"

u64 ak_load64(ak_guest *g, u64 addr) {
    if (addr > sizeof(g->memory) - sizeof(u64)) {
        g->fault = true;
        return 0;
    }
    u64 result = 0;
    for (size_t i = 0; i < sizeof(result); ++i)
        result |= (u64)g->memory[addr + i] << (i * 8);
    return result;
}

void ak_store64(ak_guest *g, u64 addr, u64 value) {
    if (addr > sizeof(g->memory) - sizeof(u64)) {
        g->fault = true;
        return;
    }
    for (size_t i = 0; i < sizeof(value); ++i)
        g->memory[addr + i] = (unsigned char)(value >> (i * 8));
}
