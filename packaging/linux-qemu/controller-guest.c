#include "controller-bridge.h"

#include <SDL.h>
#include <stdio.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <unistd.h>

static int socket_fd = -1;
static SDL_Joystick *joystick;
static Uint64 last_packet;

void controller_bridge_start(void) {
    const char *path = SDL_getenv("ALEX_KIDD_CONTROLLER_SOCKET");
    if (!path) return;
    struct sockaddr_un address = {.sun_family = AF_UNIX};
    if (strlen(path) >= sizeof address.sun_path) {
        fprintf(stderr, "Gamepad socket path too long\n");
        return;
    }
    strcpy(address.sun_path, path);
    socket_fd = socket(AF_UNIX, SOCK_DGRAM | SOCK_CLOEXEC | SOCK_NONBLOCK, 0);
    if (socket_fd < 0 || bind(socket_fd, (struct sockaddr *)&address, sizeof address) < 0) {
        perror("Bind gamepad socket");
        if (socket_fd >= 0) close(socket_fd);
        socket_fd = -1;
    }
}

void controller_bridge_update(void) {
    if (socket_fd < 0) return;
    struct controller_packet packet = {0}, incoming;
    int received = 0;
    // Bound the drain so a fast producer cannot delay the game's event loop.
    for (int i = 0; i < 32; ++i) {
        ssize_t size = recv(socket_fd, &incoming, sizeof incoming, MSG_TRUNC);
        if (size < 0) break;
        if (size != sizeof incoming) continue;
        packet = incoming;
        received = 1;
    }
    Uint64 now = SDL_GetTicks64();
    if (received) last_packet = now;
    if (!received && now - last_packet < 1000) return;
    if (!packet.connected) {
        if (joystick) {
            // Device indices can move when other SDL devices disconnect.
            SDL_JoystickID id = SDL_JoystickInstanceID(joystick);
            for (int i = 0; i < SDL_NumJoysticks(); ++i) {
                if (SDL_JoystickGetDeviceInstanceID(i) == id) {
                    SDL_JoystickDetachVirtual(i);
                    break;
                }
            }
            SDL_JoystickClose(joystick);
            joystick = NULL;
        }
        return;
    }
    if (!joystick) {
        SDL_VirtualJoystickDesc desc = {
            .version = SDL_VIRTUAL_JOYSTICK_DESC_VERSION,
            .type = SDL_JOYSTICK_TYPE_GAMECONTROLLER,
            .naxes = SDL_CONTROLLER_AXIS_MAX,
            .nbuttons = SDL_CONTROLLER_BUTTON_DPAD_RIGHT + 1,
            .name = "Linux host gamepad",
        };
        int virtual_index = SDL_JoystickAttachVirtualEx(&desc);
        if (virtual_index < 0) return;
        joystick = SDL_JoystickOpen(virtual_index);
        if (!joystick) {
            SDL_JoystickDetachVirtual(virtual_index);
            return;
        }
    }

    for (int i = 0; i <= SDL_CONTROLLER_BUTTON_DPAD_RIGHT; ++i)
        SDL_JoystickSetVirtualButton(joystick, i, (packet.buttons >> i) & 1);
    for (int i = 0; i < SDL_CONTROLLER_AXIS_MAX; ++i) {
        int value = packet.axes[i];
        if (i >= SDL_CONTROLLER_AXIS_TRIGGERLEFT) value = 2 * value - 32768;
        SDL_JoystickSetVirtualAxis(joystick, i, value);
    }
}
