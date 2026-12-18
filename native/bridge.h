#ifndef AK_NATIVE_BRIDGE_H
#define AK_NATIVE_BRIDGE_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef uint64_t u64;
enum { AK_MEMORY_SIZE = 4096 };
typedef struct {
    u64 x[32]; /* index 31 is SP; xzr semantics belong to the translator */
    u64 tpidr;
    unsigned char memory[AK_MEMORY_SIZE];
    bool fault;
} ak_guest;
typedef bool (*ak_host_gate)(ak_guest *guest, u64 address, void *context);

u64 ak_load64(ak_guest *guest, u64 addr);
void ak_store64(ak_guest *guest, u64 addr, u64 value);
bool ak_run(ak_guest *guest, u64 entry, ak_host_gate gate, void *context);
#endif
