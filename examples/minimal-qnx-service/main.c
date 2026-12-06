#include <stdio.h>
#include <stdlib.h>
#include <sys/neutrino.h>
#include <sys/dispatch.h>

int main(void) {
    int chid = ChannelCreate(0);
    if (chid == -1) {
        perror("ChannelCreate");
        return EXIT_FAILURE;
    }
    printf("QNX channel created: %d\\n", chid);
    ChannelDestroy(chid);
    return EXIT_SUCCESS;
}
