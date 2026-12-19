#include "controller-bridge.h"

#include <SDL.h>
#include <errno.h>
#include <stdio.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <unistd.h>

int main(int argc, char **argv) {
    struct sockaddr_un address = {.sun_family = AF_UNIX};
    if (argc != 2 || strlen(argv[1]) >= sizeof address.sun_path) {
        fprintf(stderr, "Expected a Linux gamepad socket path\n");
        return 2;
    }
    strcpy(address.sun_path, argv[1]);
    int fd = socket(AF_UNIX, SOCK_DGRAM | SOCK_CLOEXEC, 0);
    if (fd < 0) {
        perror("Gamepad socket");
        return 1;
    }
    SDL_SetHint(SDL_HINT_NO_SIGNAL_HANDLERS, "1");
    SDL_SetHint(SDL_HINT_JOYSTICK_ALLOW_BACKGROUND_EVENTS, "1");
    if (SDL_Init(SDL_INIT_GAMECONTROLLER) < 0) {
        fprintf(stderr, "Host SDL gamepad: %s\n", SDL_GetError());
        return 1;
    }

    SDL_GameController *pad = NULL;
    for (;;) {
        SDL_PumpEvents();
        SDL_FlushEvents(SDL_FIRSTEVENT, SDL_LASTEVENT);
        if (pad && !SDL_GameControllerGetAttached(pad)) {
            SDL_GameControllerClose(pad);
            pad = NULL;
        }
        for (int i = 0; !pad && i < SDL_NumJoysticks(); ++i) {
            if (!SDL_IsGameController(i)) continue;
            pad = SDL_GameControllerOpen(i);
            if (pad) fprintf(stderr, "Host gamepad connected: %s\n", SDL_GameControllerName(pad));
        }

        struct controller_packet packet = {.connected = pad != NULL};
        if (pad) {
            for (int i = 0; i <= SDL_CONTROLLER_BUTTON_DPAD_RIGHT; ++i)
                packet.buttons |= (uint32_t)SDL_GameControllerGetButton(pad, i) << i;
            for (int i = 0; i < SDL_CONTROLLER_AXIS_MAX; ++i)
                packet.axes[i] = SDL_GameControllerGetAxis(pad, i);
        }
        if (sendto(fd, &packet, sizeof packet, MSG_DONTWAIT,
                   (struct sockaddr *)&address, sizeof address) < 0 &&
            errno != ENOENT && errno != ECONNREFUSED && errno != EAGAIN &&
            errno != EINTR && errno != ENOBUFS) {
            perror("Send gamepad state");
            return 1;
        }
        SDL_Delay(8);
    }
}
