# Minimal QNX channel lifecycle example

This deliberately small program creates and destroys one QNX Neutrino channel. It demonstrates a native API that BuildLens can cite; it is not a message-passing service and does not receive client messages.

The example is intended for QNX SDP 8.0 using qcc and the gcc_ntoaarch64le variant:

    make QNX_VARIANT=gcc_ntoaarch64le
    ./qnx-channel-demo

It requires QNX headers, compiler tools, and a suitable QNX target. The example has not yet been built or run with QNX SDP 8.0, so these instructions are unverified.
