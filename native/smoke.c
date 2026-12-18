#include "bridge.h"
#include <assert.h>
#include <pthread.h>
#include <stdio.h>

typedef struct { u64 tls, slot, input, expected; unsigned calls; } trial;

static bool gate(ak_guest *g, u64 address, void *context) {
    trial *t = context;
    assert(address == 0x1100 && g->tpidr == t->slot);
    ++t->calls;
    g->x[0] *= 2;
    return true;
}

static void *run_trial(void *context) {
    trial *t = context;
    ak_guest g = {0};
    g.tpidr = t->slot;
    g.x[0] = t->input;
    g.x[31] = AK_MEMORY_SIZE;
    ak_store64(&g, g.tpidr, t->tls);
    assert(ak_run(&g, 0x1000, gate, t));
    assert(g.x[0] == t->expected && g.x[31] == AK_MEMORY_SIZE);
    assert(t->calls == (t->input ? 1u : 0u));
    return NULL;
}

int main(void) {
    trial first = {20, 0x40, 1, 42, 0}, second = {35, 0x80, 5, 80, 0};
    trial taken = {17, 0x40, 0, 17, 0};
    pthread_t t[2];
    assert(!pthread_create(&t[0], NULL, run_trial, &first));
    assert(!pthread_create(&t[1], NULL, run_trial, &second));
    assert(!pthread_join(t[0], NULL));
    assert(!pthread_join(t[1], NULL));
    run_trial(&taken);

    ak_guest invalid = {0};
    invalid.x[31] = AK_MEMORY_SIZE;
    invalid.tpidr = AK_MEMORY_SIZE;
    invalid.x[0] = 1;
    assert(!ak_run(&invalid, 0x1000, gate, &first) && invalid.fault);
    assert(first.calls == 1);
    puts("PASS: native x86-64 guest call/return, branch, TLS separation, bounds");
    return 0;
}
