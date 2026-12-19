#ifndef CONTROLLER_BRIDGE_H
#define CONTROLLER_BRIDGE_H

#include <stdint.h>

struct controller_packet {
    uint32_t buttons;
    int16_t axes[6];
    uint8_t connected;
    uint8_t reserved[3];
};

#endif
